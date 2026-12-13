"""Instagram Business Discovery client on canned answers: no token, no network."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
import requests

from services import instagram_discovery as ig

NOW = datetime(2026, 12, 13, 12, tzinfo=timezone.utc)
PROFILE = {"business_discovery": {
    "username": "selly", "id": "1", "followers_count": 1000, "media_count": 50,
    "media": {"data": [{"id": "m1", "media_type": "VIDEO", "media_product_type": "REELS", "like_count": 10, "comments_count": 0, "view_count": 500},
                       {"id": "m2", "media_type": "IMAGE", "comments_count": 3}]}}}


class Answer:
    def __init__(self, data, status=200):
        self.data, self.status_code, self.ok = data, status, status < 400

    def json(self):
        return self.data


def error(code, **extra):
    return Answer({"error": {"code": code, "message": "nope", **extra}}, 400)


class Session:
    def __init__(self, *answers):
        self.answers, self.sent = list(answers), []

    def get(self, url, params, headers, timeout):
        self.sent.append((url, params, headers))
        a = self.answers.pop(0)
        if isinstance(a, Exception):
            raise a
        return a


def client(tmp_path, *answers, **kw):
    kw.setdefault("ig_user_id", "99")
    return ig.InstagramClient(token="SECRET", cache_dir=tmp_path, session=Session(*answers), clock=lambda: NOW, **kw)


def test_profile_keeps_missing_numbers_missing(tmp_path):
    c = client(tmp_path, Answer(PROFILE))
    p = c.profile("@Selly")
    assert p["followers"] == 1000 and p["posts"][0]["views"] == 500 and p["posts"][0]["comments"] == 0
    assert p["posts"][1]["likes"] is None and p["posts"][1]["views"] is None
    url, params, headers = c.session.sent[0]
    assert "username(selly)" in params["fields"] and headers["Authorization"] == "Bearer SECRET"
    assert "SECRET" not in url + str(params)


def test_cache_lasts_seven_days(tmp_path):
    c = client(tmp_path, Answer(PROFILE), Answer(PROFILE))
    c.profile("selly")
    c.clock = lambda: NOW + timedelta(days=6)
    c.profile("selly")
    assert c.calls == 1
    c.clock = lambda: NOW + timedelta(days=8)
    c.profile("selly")
    assert c.calls == 2


def test_unreadable_account_is_none_and_cached(tmp_path):
    c = client(tmp_path, error(110, error_subcode=2207013))
    assert c.profile("personal") is None and c.profile("personal") is None
    assert c.calls == 1


@pytest.mark.parametrize("code, exc", [(190, ig.TokenExpired), (10, ig.PermissionMissing), (200, ig.PermissionMissing),
                                       (4, ig.RateLimited), (100, ig.InstagramError)])
def test_failures_are_raised_and_not_cached(tmp_path, code, exc):
    c = client(tmp_path, error(code), Answer(PROFILE))
    with pytest.raises(exc):
        c.profile("selly")
    assert c.profile("selly")["followers"] == 1000


def test_network_error_does_not_leak_the_request(tmp_path):
    c = client(tmp_path, requests.ConnectionError("https://x/?fb_exchange_token=SECRET"))
    with pytest.raises(ig.InstagramError) as e:
        c.long_lived_token("app", "APPSECRET")
    assert "SECRET" not in str(e.value)


@pytest.mark.parametrize("bad", ["", "a){id}", "a b", "x" * 31])
def test_bad_handles_never_reach_the_api(tmp_path, bad):
    c = client(tmp_path)
    with pytest.raises(ValueError):
        c.profile(bad)
    assert c.calls == 0


def test_account_id_comes_from_the_linked_page(tmp_path):
    c = client(tmp_path, Answer({"data": [{"id": "p0"}, {"id": "p1", "instagram_business_account": {"id": "77"}}]}), ig_user_id="")
    assert c.ig_user_id() == "77"
    with pytest.raises(ig.InstagramError):
        client(tmp_path, Answer({"data": []}), ig_user_id="").ig_user_id()


def test_missing_permissions(tmp_path):
    rows = [{"permission": p, "status": "granted"} for p in ig.NEEDED if p != "instagram_manage_insights"]
    assert client(tmp_path, Answer({"data": rows})).missing_permissions() == ["instagram_manage_insights"]


def test_pasted_token_is_trimmed(tmp_path, monkeypatch):
    monkeypatch.setenv("INSTAGRAM_TOKEN", "SECRET ")
    c = ig.InstagramClient(cache_dir=tmp_path, session=Session(Answer({"access_token": "LONG", "expires_in": 5184000})))
    assert c.long_lived_token("app", "s") == ("LONG", 5184000)
    assert c.session.sent[0][1]["fb_exchange_token"] == "SECRET"


def test_save_env_changes_one_value(tmp_path):
    env = tmp_path / ".env"
    env.write_text("# keep\nA=1\nINSTAGRAM_TOKEN=old\nB='x=y'\n")
    env.chmod(0o600)
    ig.save_env(env, "INSTAGRAM_TOKEN", "new")
    assert env.read_text() == "# keep\nA=1\nINSTAGRAM_TOKEN=new\nB='x=y'\n"
    assert env.stat().st_mode & 0o777 == 0o600
    assert list(tmp_path.iterdir()) == [env]
