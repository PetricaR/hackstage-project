"""Instagram radar on a simulated Business Discovery API: no token, no network. The pair of test_youtube.py."""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone

import pytest

from services import instagram_backtest
from services import instagram_leads as leads
from services import instagram_radar as ir
from services.instagram_discovery import POSTS_READ, InstagramClient, InstagramError, MissingToken, RateLimited
from services.youtube_radar import Cancelled, GraphIndex, disclosure_check, snapshot_history
from wbt_agent import prospects
from wbt_agent.kg import get_kg

NOW = datetime(2026, 12, 13, 12, tzinfo=timezone.utc)
WBT, COMP = "_andreeapetcu_", "mira"  # Ada Petcu, WBT; Mira, another agency
NEW, FOREIGN, FAKE, FEED, SHOP, PRIVATE = "gusturi.noi", "cookingusa", "retete.rapide", "poze.cu.gust", "oale.bune", "cont.personal"
ALL = (NEW, WBT, COMP, FOREIGN, FAKE, FEED, SHOP, PRIVATE)
RO = "Rețetă de casă pentru cină, gătită în familie. Ingrediente simple și multă poftă"


def _posts(prefix, n, recent, before, *, reels=True, likes=0.05, text=RO, extra=None):
    out = []
    for i in range(n):
        v = recent if i < 10 else before
        p = {"id": f"{prefix}{i}", "caption": f"{text} {i}", "permalink": f"https://www.instagram.com/p/{prefix}{i}/", "media_type": "VIDEO" if reels else "IMAGE",
             "media_product_type": "REELS" if reels else "FEED", "timestamp": (NOW - timedelta(days=8 + i * 2)).strftime("%Y-%m-%dT%H:%M:%S+0000"),
             "like_count": int(v * likes), "comments_count": int(v * 0.005)}
        if reels:
            p["view_count"] = v
        out.append(p | (extra or {}).get(i, {}))
    return [{k: v for k, v in p.items() if v is not None} for p in out]


def _account(h, name, followers, posts, bio="Rețete și gătit în fiecare zi. România"):
    return {"username": h, "id": h, "name": name, "biography": bio, "followers_count": followers, "media_count": 300,
            "profile_picture_url": f"https://cdn.example/{h}.jpg", "media": {"data": posts}}


class World:
    """Canned Business Discovery answers by username; counts every request. `left` = calls until Meta's limit."""

    def __init__(self):
        self.calls, self.left, self.percent = [], None, 10
        self.accounts = {
            NEW: _account(NEW, "Gusturi Noi", 12_000, _posts("n", POSTS_READ, 6000, 3000, extra={
                0: {"caption": "Azi gătim rețeta preferată cu pepsi_romania. Cod reducere GUST10"},  # unmarked, competitor of Coca-Cola
                1: {"caption": "#publicitate Produs oferit de Lidl, ingrediente pentru rețeta de azi"},
            }), bio="Rețete și gătit. Colaborări: colaborari@gusturinoi.ro București"),
            WBT: _account(WBT, "Ada Petcu", 15_000, _posts("w", POSTS_READ, 6000, 3000)),
            COMP: _account(COMP, "Mira", 18_000, _posts("c", POSTS_READ, 6000, 3000)),
            FOREIGN: _account(FOREIGN, "Cooking USA", 15_000, _posts("f", POSTS_READ, 6000, 3000, text="American recipes every week for the whole family"), bio="Texas"),
            FAKE: _account(FAKE, "Rețete Rapide", 19_000, _posts("k", POSTS_READ, 5000, 5000, likes=0.0003)),
            FEED: _account(FEED, "Poze cu Gust", 10_000, _posts("p", POSTS_READ, 8000, 4000, reels=False)),
            SHOP: _account(SHOP, "Oale Bune", 9_000, _posts("s", POSTS_READ, 3000, 3000), bio="Magazin online de oale. Livrare rapidă în România"),
        }

    def get(self, url, params=None, headers=None, timeout=None):
        h = re.search(r"username\(([^)]+)\)", params["fields"]).group(1)
        self.calls.append(h)
        if self.left is not None and len(self.calls) > self.left:
            return _Resp({"error": {"code": 4, "message": "Application request limit reached"}}, 403, self.percent)
        if h not in self.accounts:
            return _Resp({"error": {"code": 110, "error_subcode": 2207013, "message": "Invalid user id"}}, 400, self.percent)
        return _Resp({"business_discovery": self.accounts[h]}, 200, self.percent)


class _Resp:
    def __init__(self, data, status, percent):
        self._d, self.status_code, self.ok = data, status, status < 400
        self.headers = {"x-app-usage": json.dumps({"call_count": 1, "total_time": percent, "total_cputime": 2})}

    def json(self):
        return self._d


@pytest.fixture
def world():
    return World()


def _client(world, now=NOW, **kw):
    return InstagramClient(token="test", ig_user_id="99", session=world, clock=lambda: now, **kw)


def _found(_prompt):
    return " ".join(f"https://www.instagram.com/{h}/" for h in ALL)


def _run(world, **kw):
    return ir.radar(get_kg(), kw.pop("client", None) or _client(world), **{"source": "search", "safety_fn": None, "search_fn": _found, "kinds_fn": None, **kw})


def _by_id(res):
    return {c["channel_id"]: c for c in res["candidates"]}


def test_wbt_excluded_competitor_marked_foreign_and_shops_dropped(world):
    res = _run(world, category="Food & drink", tier="emergent")
    got = _by_id(res)
    assert WBT not in got and res["excluded"]["wbt"] >= 1 and WBT not in world.calls  # known from the graph: no call spent
    assert FOREIGN not in got and res["excluded"]["language"] >= 1
    assert SHOP not in got and res["excluded"]["business"] >= 1
    assert PRIVATE not in got and res["excluded"]["unreadable"] == 1
    assert got[COMP]["checks"]["agency"]["status"] == "competitor" and got[COMP]["recommendation"]["decision"] == "Nu încă"
    assert got[NEW]["checks"]["agency"]["status"] == "unknown" and got[NEW]["platform"] == "instagram"
    assert res["disclaimer"].startswith("Scoruri și verificări calculate de WBT") and "Instagram" in res["disclaimer"]
    assert res["partial"] is False


def test_disclosure_reads_handles_as_brands_and_never_goes_red(world):
    c = _by_id(_run(world, category="Food & drink"))[NEW]
    d = c["checks"]["disclosure"]
    assert d["commercial"] == 2 and d["unmarked"] == 1 and d["status"] == "yellow"
    assert {b["name"] for b in c["brands"]} == {"Pepsi", "Lidl"}  # pepsi_romania is Pepsi
    assert c["contacts"]["email"] == "colaborari@gusturinoi.ro"
    for i in range(6):
        world.accounts[NEW]["media"]["data"][i]["caption"] = "Cod reducere GUST10 la Pepsi, rețeta de azi"
    d = _by_id(_run(world, client=_client(world, NOW + timedelta(days=8)), category="Food & drink"))[NEW]["checks"]["disclosure"]
    assert d["unmarked"] == 6 and d["status"] == "yellow"  # the paid-partnership label cannot be read: look, do not reject


def test_conflict_with_brief_brand_competitor(world):
    c = _by_id(_run(world, mode="casting", brand="Coca-Cola", category="Food & drink"))[NEW]
    assert [x["brand"] for x in c["conflict"]] == ["Pepsi"] and c["recommendation"]["decision"] == "Refuză"


def test_growth_and_authenticity_without_comments(world):
    got = _by_id(_run(world, category="Food & drink"))
    g = got[NEW]["growth"]
    assert g["ratio"] == 2.0 and g["consistent"] == 1.0 and g["viral"] is None
    auth = got[FAKE]["checks"]["authenticity"]
    assert auth["status"] in ("yellow", "red") and not any("generice" in e for e in auth["evidence"])
    assert "fără comentarii" in auth["label"]


def test_viral_reel_does_not_count_as_growth(world):
    world.accounts[NEW]["media"]["data"] = _posts("v", POSTS_READ, 1000, 1000, extra={0: {"view_count": 90_000}})
    g = _by_id(_run(world, category="food"))[NEW]["growth"]
    assert g["viral"]["views"] == 90_000 and g["ratio"] == 1.0


def test_feed_account_is_judged_on_interactions(world):
    c = _by_id(_run(world, category="food"))[FEED]
    p = c["performance"]
    assert c["format"] == "Feed" and p["basis"] == "interactions" and p["views_median"] is None and p["interactions_median"] > 0
    assert c["growth"]["ratio"] == 2.0 and c["growth"]["metric"] == "interactions"


def test_hidden_likes_stay_unknown(world):
    for post in world.accounts[FEED]["media"]["data"]:
        post.pop("like_count")
    c = _by_id(_run(world, category="food"))[FEED]
    assert c["performance"]["engagement"] is None and c["performance"]["interactions_median"] is None
    assert c["growth"]["ratio"] is None  # not "no likes"


def test_cadence_is_a_minimum_when_every_post_read_is_recent(world):
    for i, post in enumerate(world.accounts[NEW]["media"]["data"]):
        post["timestamp"] = (NOW - timedelta(days=1 + i * 0.5)).strftime("%Y-%m-%dT%H:%M:%S+0000")
    st = _by_id(_run(world, category="food"))[NEW]["stats"]
    assert st["uploads_30d"] == POSTS_READ and st["uploads_30d_capped"] is True


def test_weights_renormalize_when_data_missing(world):
    world.accounts[NEW]["media"]["data"] = world.accounts[NEW]["media"]["data"][:6]
    c = _by_id(_run(world, category="Food & drink"))[NEW]
    parts = {p["key"]: p for p in c["score_parts"]}
    assert parts["growth"]["value"] is None and parts["growth"]["weight"] == 0
    assert abs(sum(p["weight"] for p in c["score_parts"]) - 1) < 0.02


def test_prefilter_takes_out_what_is_not_a_creator(world):
    def ask(prompt):
        assert "conturi Instagram" in prompt
        return [{"page": int(m.group(1)), "kind": "emisiune" if f"@{NEW})" in m.group(0) else "creator", "on_theme": True, "reason": "show TV"}
                for m in re.finditer(r"^\[(\d+)\] .*$", prompt, re.M)]

    before, res = _run(world, category="food"), _run(world, category="food", prefilter_fn=ask)
    assert set(_by_id(before)) - set(_by_id(res)) == {NEW} and [x["channel_id"] for x in res["prefilter"]["removed"]] == [NEW]


def test_safety_drops_invented_quotes(world):
    fake = lambda _t: [{"quote": "pariuri online", "source": 0, "severity": "high", "risk": "jocuri de noroc"}]  # noqa: E731
    s = _by_id(_run(world, category="food", safety_fn=fake))[NEW]["checks"]["safety"]
    assert s["dropped_quotes"] == 1 and s["status"] == "green"


def test_second_search_reads_the_disk(world):
    _run(world, category="food")
    n = len(world.calls)
    res = _run(world, client=_client(world, NOW + timedelta(days=2)), category="food")
    assert len(world.calls) == n and res["units_spent"] == 0
    assert _by_id(res)[NEW]["read_at"] == NOW.isoformat()  # when Meta was read, not when the search ran


def test_partial_result_at_the_hourly_limit(world):
    world.left = 3
    res = _run(world, category="food")
    assert res["partial"] is True and "Limita" in res["partial_reason"] and res["candidates"]
    nothing = World()
    nothing.left = 0
    with pytest.raises(RateLimited):
        _run(nothing, client=_client(nothing, NOW + timedelta(days=30)), category="food")


def test_stops_before_the_limit(world):
    world.percent = 97
    with pytest.raises(RateLimited, match="peste o oră"):
        _run(world, category="food")
    assert len(world.calls) == 1


def test_purge_after_30_days(world, monkeypatch):
    c = _client(world)
    c.profile(NEW)
    assert _client(world, NOW + timedelta(days=29)).purge() == 0
    monkeypatch.setattr("wbt_agent.config.CACHE_PURGE", False)  # the bucket deletes old files itself
    assert _client(world, NOW + timedelta(days=31)).purge() == 0
    monkeypatch.setattr("wbt_agent.config.CACHE_PURGE", True)
    assert _client(world, NOW + timedelta(days=31)).purge() == 1 and not list(c.cache_dir.glob(f"{NEW}*"))


def test_snapshots_stay_apart_from_youtube(world):
    _run(world, category="food")
    root = _client(world).cache_dir
    assert snapshot_history(NEW, NOW, root) and not snapshot_history(NEW, NOW)


def test_lookalike_excludes_model_and_wbt(world):
    res = _run(world, like="Ada Petcu")
    ids = set(_by_id(res))
    assert WBT not in ids and NEW in ids and res["like"]["name"] == "Ada Petcu"


def test_triage_drops_companies_before_they_cost_a_call(world):
    res = _run(world, category="food", kinds_fn=lambda hs, _c: {h: "firma" if h == SHOP else "creator" for h in hs})
    assert SHOP not in world.calls and res["excluded"]["business"] >= 1


def test_leads_skip_paths_and_companies():
    got = leads.Leads()
    for h in ("@Gusturi.Noi", "explore", "reel", "123456", "a b"):
        got.add(h, "x")
    assert set(got.found) == {"gusturi.noi"}
    names = leads.company_names(get_kg())
    assert leads.is_company("lidlromania", names) and leads.is_company("omv_romania", names) and not leads.is_company(NEW, names)


def test_brand_in_a_handle():
    post = ir.post_record({"id": "1", "caption": "Colaborare cu pepsi_romania la drum", "type": "FEED"})
    kg = get_kg()
    d = disclosure_check([post], GraphIndex(kg), kg.ref_year, text_of=ir.brand_text)
    assert d["commercial"] == 1 and "Pepsi" in d["evidence"][0]


@pytest.mark.parametrize("ref", [NEW, "@Gusturi.Noi", f"https://www.instagram.com/{NEW}/", f"instagram.com/{NEW}?igsh=x"])
def test_resolve_account(world, ref):
    assert ir.resolve_account(_client(world), ref)["handle"] == NEW


@pytest.mark.parametrize("ref", ["rețete de post", "https://www.instagram.com/reel/abc/", f"@{PRIVATE}"])
def test_resolve_account_refuses_what_it_cannot_read(world, ref):
    with pytest.raises(InstagramError):
        ir.resolve_account(_client(world), ref)


def test_analyze_account_detail(world):
    res = ir.analyze_account(get_kg(), NEW, _client(world), safety_fn=None)
    c, d = res["candidate"], res["detail"]
    assert c["sources"] == ["Analizat direct"] and c["checks"]["safety"]["status"] == "unknown"
    assert len(d["uploads"]) == POSTS_READ and all(u["url"].startswith("https://www.instagram.com/p/") for u in d["uploads"] + d["collabs"])
    assert [(f["label"], f["n"]) for f in d["formats"]] == [("Reels", POSTS_READ)]
    assert {tuple(x["brands"]): x["marked"] for x in d["collabs"]} == {("Pepsi",): False, ("Lidl",): True}
    own = ir.analyze_account(get_kg(), WBT, _client(world), safety_fn=None)["candidate"]
    assert own["recommendation"]["decision"] == "În roster"


def test_weekly_records_changes(world):
    kg = get_kg()
    prospects.upsert(NEW, status="de urmărit", platform="instagram")
    ir.weekly(kg, _client(world))
    world.accounts[NEW]["followers_count"] = 15_000
    res = ir.weekly(kg, _client(world, NOW + timedelta(days=8)))
    assert any(c["kind"] == "creștere" for c in res["changes"])
    assert prospects.changes("instagram") and not prospects.changes()


def test_roster_audit_lists_only_wbt_and_says_how_far_it_got(world):
    _client(world).profile(WBT)
    res = ir.roster_audit(get_kg(), _client(world), max_new=2)
    assert {r["channel_id"] for r in res["talents"]} == {WBT}
    assert res["partial"] is True and res["unreadable"] == 2 and res["n_total"] > 100 and "Posibil nemarcat" in res["note"]


def test_prospects_do_not_mix_platforms():
    p = prospects.upsert(NEW, status="contactat", snapshot={"name": "Gusturi Noi"}, platform="instagram")
    assert p["url"] == f"https://www.instagram.com/{NEW}/"
    assert prospects.list_all() == [] and len(prospects.list_all("instagram")) == 1
    assert "Gusturi Noi" in prospects.export_csv("instagram") and "Gusturi Noi" not in prospects.export_csv()
    with pytest.raises(ValueError):
        prospects.get("../etc/passwd", "instagram")


def test_warm_waits_at_the_limit(world, monkeypatch):
    found = leads.Leads()
    for h in (NEW, FAKE, FEED):
        found.add(h, "x")
    monkeypatch.setattr(ir, "graph_leads", lambda *a, **k: found)
    world.left, naps = 1, []

    def sleep(s):
        naps.append(s)
        world.left = None

    res = ir.warm(get_kg(), _client(world), n=10, sleep=sleep, kinds_fn=None)
    assert res == {"read": 3, "unreadable": 0, "left": 0} and len(naps) == 1


def test_backtest_uses_only_what_is_on_disk(world):
    c = _client(world)
    for h in (WBT, NEW, FAKE):
        c.profile(h)
    n = len(world.calls)
    r = instagram_backtest.run(get_kg(), c, others=[NEW, FAKE, FEED])
    assert len(world.calls) == n and r["wbt_channels"] == 1 and r["others"] == 2 and 0 <= r["auc_within_tier"] <= 1
    assert "AUC pe același nivel" in instagram_backtest.to_markdown(r)


def test_search_stops_when_nobody_waits(world):
    def progress(stage, done, total):
        if stage == "read":
            raise Cancelled
    with pytest.raises(Cancelled):
        _run(world, category="food", progress=progress)
    assert not world.calls


@pytest.fixture
def offline(world, monkeypatch):
    """The agent tool and the routes build their own client: point it at the simulated API, without Gemini."""
    monkeypatch.setattr("services.instagram_radar.InstagramClient", lambda *a, **k: _client(world))
    monkeypatch.setattr("services.instagram_radar.gemini_safety", lambda texts: [])
    monkeypatch.setattr("services.instagram_leads.gemini_search", _found)
    monkeypatch.setattr("services.instagram_leads.kinds", lambda hs, _c: {})
    monkeypatch.setattr("services.instagram_radar.graph_leads", lambda *a, **k: leads.Leads())
    return world


def test_agent_tool_shortlist_and_export(offline, ctx):
    from wbt_agent import config
    from wbt_agent.tools import discovery_tools as dt
    from wbt_agent.tools.graph_tools import set_shortlist
    from wbt_agent.tools.plan_tools import export_deliverable

    res = dt.instagram_radar(mode="recruit", category="Food & drink", tool_context=ctx)
    assert res["status"] == "success" and res["_ui"]["instagram_candidates"]["candidates"] and res["partial"] is False
    ids = {c["id"] for c in res["candidates"]}
    assert f"instagram:{NEW}" in ids and f"instagram:{WBT}" not in ids
    sl = set_shortlist([f"instagram:{NEW}", "Ada Petcu", "instagram:nimeni.aici"], tool_context=ctx)
    assert sl["shortlist"][0] == {"id": f"instagram:{NEW}", "name": "Gusturi Noi", "external": True}
    assert sl["not_found"] == ["instagram:nimeni.aici"]
    up = dt.prospect_update(f"instagram:{NEW}", "de urmărit", "bun pentru Lidl", tool_context=ctx)
    assert up["prospect"]["status"] == "de urmărit" and up["prospect"]["name"] == "Gusturi Noi"
    assert prospects.get(NEW, "instagram")["notes"]
    assert export_deliverable(tool_context=ctx)["status"] == "success"
    md = next(config.EXPORTS_DIR.glob("*.md")).read_text()
    assert "Gusturi Noi (Instagram, din afara rosterului, de contactat)" in md
    assert "Talent Scouting Instagram" in md and "Talent Scouting YouTube" not in md


def test_agent_tool_reports_missing_token(monkeypatch, ctx):
    from wbt_agent.tools import discovery_tools as dt

    monkeypatch.setattr("services.instagram_radar.InstagramClient", lambda *a, **k: InstagramClient(token="", ig_user_id="99"))
    monkeypatch.setattr("services.instagram_radar.graph_leads", lambda *a, **k: leads.Leads())
    monkeypatch.setattr("services.instagram_leads.gemini_search", _found)
    monkeypatch.setattr("services.instagram_leads.kinds", lambda hs, _c: {})
    res = dt.instagram_radar(category="food", tool_context=ctx)
    assert res["status"] == "error" and "INSTAGRAM_TOKEN" in res["error_message"]
    with pytest.raises(MissingToken):
        InstagramClient(token="", ig_user_id="99").profile(NEW)


@pytest.fixture
def api(offline, monkeypatch):
    from fastapi.testclient import TestClient

    from wbt_agent import radar_routes
    from wbt_agent.app import app

    monkeypatch.setattr(radar_routes, "_ig_client", lambda: _client(offline))
    return TestClient(app)


def _events(text):
    return [json.loads(line[6:]) for line in text.splitlines() if line.startswith("data: ")]


def test_stream_reports_progress_then_result(api):
    evs = _events(api.get("/api/radar/instagram/stream", params={"category": "food", "source": "search", "k": 200}).text)
    assert {e["stage"] for e in evs[:-1]} == {"find", "read", "filter", "check"} and all(e["done"] <= e["total"] for e in evs[:-1])
    assert evs[-1]["type"] == "result" and NEW in {c["channel_id"] for c in evs[-1]["result"]["candidates"]}
    evs = _events(api.get("/api/radar/instagram/stream", params={"like": "Nimeni Cunoscut Xyz"}).text)
    assert evs[-1]["type"] == "error" and "Nu găsesc talentul" in evs[-1]["message"]


def test_routes_by_platform(api, offline):
    ig = {"platform": "instagram"}
    body = {"status": "de urmărit", "snapshot": {"name": "Gusturi Noi", "read_at": NOW.isoformat()}, "last_read": {"subs": 12000, "interactions_median": 40}}
    assert api.put(f"/api/prospects/{NEW}", params=ig, json=body).json()["last_read"]["interactions_median"] == 40
    assert [p["channel_id"] for p in api.get("/api/prospects", params=ig).json()["prospects"]] == [NEW]
    assert api.get("/api/prospects").json()["prospects"] == []
    res = api.get("/api/radar/channel", params={"ref": f"@{NEW}", **ig}).json()
    assert res["candidate"]["pipeline"]["status"] == "de urmărit" and res["prospect"]["notes"] == []
    assert api.get("/api/radar/channel", params={"ref": f"@{PRIVATE}", **ig}).status_code == 400
    meta = api.get("/api/radar/meta", params=ig).json()
    assert "Ada Petcu" in meta["like_talents"] and meta["key_configured"] is True and meta["units_budget"] == 100
    assert "Gusturi Noi" in api.get("/api/prospects/export.csv", params=ig).text
    offline.left = 0
    assert api.get("/api/radar/channel", params={"ref": "@alt.cont", **ig}).status_code == 429
    assert api.get("/api/radar/meta", params={"platform": "tiktok"}).status_code == 422
