"""Instagram Business Discovery client: public profile and post numbers of professional accounts, by username.

Official Meta API, no scraping. It reads Business and Creator accounts only, and it cannot search: the usernames
come from us. Every answer is cached on disk for 7 days, including "this account cannot be read".

.env: INSTAGRAM_TOKEN (Facebook user token with instagram_basic, instagram_manage_insights, pages_show_list,
pages_read_engagement), IG_USER_ID (optional, found from the linked Page), META_APP_ID + META_APP_SECRET
(only for --extend-token).

  PYTHONPATH=src python -m services.instagram_discovery --check           # is the token good enough?
  PYTHONPATH=src python -m services.instagram_discovery --extend-token    # swap it for a ~60-day one, in .env
  PYTHONPATH=src python -m services.instagram_discovery selly mariofresh  # read profiles
"""
from __future__ import annotations

import argparse
import json
import os
import re
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

import requests

from services.paths import ROOT, VAR

API = "https://graph.facebook.com/v27.0"
CACHE_DAYS = 7
NEEDED = ("instagram_basic", "instagram_manage_insights", "pages_show_list", "pages_read_engagement")
PROFILE_FIELDS = "username,name,biography,website,followers_count,follows_count,media_count"
MEDIA_FIELDS = "id,caption,permalink,timestamp,media_type,media_product_type,like_count,comments_count,view_count"
HANDLE_RE = re.compile(r"[a-z0-9._]{1,30}")
RATE_CODES = {4, 17, 32, 613}


class InstagramError(RuntimeError):
    """A clear, user-facing reason an Instagram call did not run."""


class MissingToken(InstagramError):
    pass


class TokenExpired(InstagramError):
    pass


class PermissionMissing(InstagramError):
    pass


class RateLimited(InstagramError):
    pass


class AccountUnavailable(InstagramError):
    """No such username, or the account is not professional / is age-gated."""


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def clean_handle(handle: str) -> str:
    h = handle.strip().lstrip("@").lower()
    if not HANDLE_RE.fullmatch(h):  # it goes inside a field expression, so nothing else may pass
        raise ValueError(f"Handle Instagram invalid: {handle!r}")
    return h


class InstagramClient:
    def __init__(
        self,
        token: str | None = None,
        ig_user_id: str | None = None,
        cache_dir: Path | None = None,
        session: requests.Session | None = None,
        clock: Callable[[], datetime] = now_utc,
    ):
        # A pasted token often carries a trailing space: reads still work, the --extend-token exchange does not.
        self.token = (token if token is not None else os.environ.get("INSTAGRAM_TOKEN", "")).strip()
        self._ig_user_id = ig_user_id if ig_user_id is not None else os.environ.get("IG_USER_ID", "")
        self.cache_dir = Path(cache_dir or VAR / "instagram_cache")
        self.session = session or requests.Session()
        self.clock = clock
        self.calls = 0

    def _get(self, path: str, params: dict[str, Any], auth: bool = True) -> dict[str, Any]:
        if auth and not self.token:
            raise MissingToken("Lipsește INSTAGRAM_TOKEN în .env.")
        # The token travels in a header, so it never reaches a URL, a log line or an error message.
        headers = {"Authorization": f"Bearer {self.token}"} if auth else {}
        for attempt in range(3):
            self.calls += 1
            try:
                r = self.session.get(f"{API}/{path}", params=params, headers=headers, timeout=30)
            except requests.RequestException as e:
                raise InstagramError(f"Instagram API: eroare de rețea ({type(e).__name__}).") from None
            if r.status_code in (500, 502, 503) and attempt < 2:
                time.sleep(1.5 * (attempt + 1))
                continue
            break
        try:
            data = r.json()
        except ValueError:
            data = {}
        if r.ok and "error" not in data:
            return data
        err = data.get("error") or {}
        code, msg = err.get("code"), err.get("message", f"HTTP {r.status_code}")
        if code == 190:
            raise TokenExpired("INSTAGRAM_TOKEN a expirat sau nu mai e valid: generează altul în Graph API Explorer.")
        if code in RATE_CODES:
            raise RateLimited("Limita Instagram API e atinsă. Încearcă din nou peste o oră.")
        if code == 110 or err.get("error_subcode") == 2207013:
            raise AccountUnavailable("Contul nu există sau nu e cont profesional (Business / Creator).")
        if code == 10 or (isinstance(code, int) and 200 <= code <= 299):
            raise PermissionMissing(f"Instagram API a refuzat cererea, lipsește o permisiune: {msg}")
        raise InstagramError(f"Instagram API: {code or r.status_code} {msg}")

    def missing_permissions(self) -> list[str]:
        rows = self._get("me/permissions", {}).get("data", [])
        granted = {p["permission"] for p in rows if p.get("status") == "granted"}
        return [p for p in NEEDED if p not in granted]

    def ig_user_id(self) -> str:
        if not self._ig_user_id:
            pages = self._get("me/accounts", {"fields": "name,instagram_business_account"}).get("data", [])
            ids = [p["instagram_business_account"]["id"] for p in pages if p.get("instagram_business_account")]
            if not ids:
                raise InstagramError("Nicio pagină Facebook cu un cont Instagram profesional legat de ea.")
            self._ig_user_id = ids[0]
        return self._ig_user_id

    def profile(self, handle: str, posts: int = 25) -> dict[str, Any] | None:
        """Profile numbers plus the latest posts. None when the API cannot read the account.

        A missing number stays None (hidden likes, no view count on photos): it is never turned into 0.
        `view_count` includes paid views.
        """
        h = clean_handle(handle)
        path = self.cache_dir / f"{h}.{posts}.json"
        if path.exists():
            hit = json.loads(path.read_text(encoding="utf-8"))
            if self.clock() - datetime.fromisoformat(hit["fetched_at"]) < timedelta(days=CACHE_DAYS):
                return hit["profile"]
        fields = f"business_discovery.username({h}){{{PROFILE_FIELDS},media.limit({posts}){{{MEDIA_FIELDS}}}}}"
        fetched_at = self.clock().isoformat()
        try:
            raw = self._get(self.ig_user_id(), {"fields": fields})["business_discovery"]
            out: dict[str, Any] | None = {
                "handle": raw.get("username", h), "ig_id": raw.get("id"), "name": raw.get("name"),
                "biography": raw.get("biography"), "website": raw.get("website"),
                "followers": raw.get("followers_count"), "following": raw.get("follows_count"),
                "posts_total": raw.get("media_count"), "fetched_at": fetched_at,
                "posts": [{
                    "id": m["id"], "url": m.get("permalink"), "published": m.get("timestamp"), "caption": m.get("caption", ""),
                    "type": m.get("media_product_type") or m.get("media_type"), "likes": m.get("like_count"),
                    "comments": m.get("comments_count"), "views": m.get("view_count"),
                } for m in (raw.get("media") or {}).get("data", [])],
            }
        except AccountUnavailable:
            out = None
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"fetched_at": fetched_at, "profile": out}, ensure_ascii=False), encoding="utf-8")
        return out

    def long_lived_token(self, app_id: str, app_secret: str) -> tuple[str, int | None]:
        if not (self.token and app_id and app_secret):
            raise MissingToken("Pentru prelungire sunt necesare INSTAGRAM_TOKEN, META_APP_ID și META_APP_SECRET în .env.")
        d = self._get("oauth/access_token", {"grant_type": "fb_exchange_token", "client_id": app_id, "client_secret": app_secret,
                                             "fb_exchange_token": self.token}, auth=False)
        return d["access_token"], d.get("expires_in")


def save_env(path: Path, key: str, value: str) -> None:
    """Replace one value in .env and leave every other line as it was. The file is swapped in one step."""
    lines = path.read_text(encoding="utf-8").splitlines()
    pat = re.compile(rf"\s*(?:export\s+)?{re.escape(key)}\s*=")
    at = [i for i, line in enumerate(lines) if pat.match(line)]
    if at:
        lines[at[-1]] = f"{key}={value}"
        for i in reversed(at[:-1]):
            del lines[i]
    else:
        lines.append(f"{key}={value}")
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".env.")  # created readable by the owner only
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        os.chmod(tmp, path.stat().st_mode & 0o777)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def main() -> None:  # pragma: no cover
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("handles", nargs="*")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--extend-token", action="store_true")
    ap.add_argument("--posts", type=int, default=25)
    a = ap.parse_args()
    if not (a.handles or a.check or a.extend_token):
        ap.error("dă cel puțin un handle, --check sau --extend-token")
    client = InstagramClient()
    try:
        if a.extend_token:
            token, seconds = client.long_lived_token(os.environ.get("META_APP_ID", ""), os.environ.get("META_APP_SECRET", ""))
            save_env(ROOT / ".env", "INSTAGRAM_TOKEN", token)
            client.token = token
            print(f"Token nou salvat în .env, valabil {seconds // 86400} zile." if seconds else "Token nou salvat în .env.")
        if a.check:
            missing = client.missing_permissions()
            print("Cont Instagram:", client.ig_user_id())
            print("Permisiuni lipsă:", ", ".join(missing) or "niciuna")
        for h in a.handles:
            p = client.profile(h, a.posts)
            print(f"@{clean_handle(h)}:", f"{p['followers']} urmăritori, {len(p['posts'])} postări citite" if p else "nu poate fi citit")
    except (InstagramError, ValueError) as e:
        raise SystemExit(str(e)) from None


if __name__ == "__main__":  # pragma: no cover
    main()
