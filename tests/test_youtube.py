"""YouTube radar on a simulated YouTube Data API: no key, no network."""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

import pytest

from services import youtube_radar as yr
from services.youtube_discovery import MissingKey, QuotaExceeded, YouTubeClient
from wbt_agent import prospects
from wbt_agent.kg import get_kg

NOW = datetime(2026, 12, 13, 12, tzinfo=timezone.utc)
WBT_CH = "UCF0fYQ5EwuTHcVYm9uyj-Ag"  # Ada Petcu, WBT
COMP_CH = "UC6HwF_auG9uFJ8lJfiBtxKg"  # Balkandreea, Upset Agency
NEW_CH = "UCaaaaaaaaaaaaaaaaaaaaaa"  # a Romanian food channel the graph does not know
FOREIGN_CH = "UCbbbbbbbbbbbbbbbbbbbbbb"
FAKE_CH = "UCcccccccccccccccccccccc"


def _iso(days_ago: float) -> str:
    return (NOW - timedelta(days=days_ago)).isoformat().replace("+00:00", "Z")


def _videos(prefix, n, views_recent, views_prev, *, short=False, likes=0.05, extra=None):
    out = []
    for i in range(n):
        v = views_recent if i < 10 else views_prev
        out.append({
            "id": f"{prefix}{i:08d}"[:11], "snippet": {"title": f"Rețetă de casă pentru cină {i}", "description": "Ingrediente simple, gătit acasă.",
                                                       "publishedAt": _iso(8 + i * 4)},
            "statistics": {"viewCount": str(v), "likeCount": str(int(v * likes)), "commentCount": str(int(v * 0.005))},
            "contentDetails": {"duration": "PT45S" if short else "PT9M10S"},
        })
    for i, patch in (extra or {}).items():
        for k, val in patch.items():
            if k in ("title", "description"):
                out[i]["snippet"][k] = val
            else:
                out[i][k] = val
    return out


def _channel(cid, title, subs, views, country="RO", desc="Canal de gătit din România. Rețete în fiecare săptămână."):
    return {"id": cid, "snippet": {"title": title, "description": desc, "customUrl": f"@{title.lower().replace(' ', '')}", "country": country,
                                   "thumbnails": {"default": {"url": "https://yt3.example/a.jpg"}}},
            "statistics": {"subscriberCount": str(subs), "viewCount": str(views), "videoCount": "120"},
            "topicDetails": {"topicCategories": ["https://en.wikipedia.org/wiki/Food"]}, "brandingSettings": {"channel": {"keywords": "rețete gătit"}},
            "contentDetails": {"relatedPlaylists": {"uploads": "UU" + cid[2:]}}}


class World:
    """Canned API answers by endpoint; counts every request."""

    def __init__(self):
        self.calls = []
        self.channels = {
            NEW_CH: _channel(NEW_CH, "Gusturi Noi", 12_000, 900_000, desc="Rețete. Contact: colaborari@gusturinoi.ro instagram.com/gusturinoi"),
            WBT_CH: _channel(WBT_CH, "Ada Petcu", 15_000, 1_000_000),
            COMP_CH: _channel(COMP_CH, "Balkandreea", 18_000, 1_000_000),
            FOREIGN_CH: _channel(FOREIGN_CH, "Cooking USA", 15_000, 1_000_000, country="US", desc="American recipes every week"),
            FAKE_CH: _channel(FAKE_CH, "Rețete Rapide", 19_000, 1_000_000),
        }
        self.videos = {
            NEW_CH: _videos("n", 25, 3000, 1500, extra={
                0: {"description": "Azi gătim cu produse de la Pepsi. Cod reducere GUST10"},  # unmarked, competitor of Coca-Cola
                1: {"description": "#publicitate Produs oferit de Lidl", "paidProductPlacementDetails": {"hasPaidProductPlacement": True}},
                2: {"description": "Am făcut cumpărăturile la Kaufland #kaufland"},
            }),
            WBT_CH: _videos("w", 25, 3000, 1500),
            COMP_CH: _videos("c", 25, 3000, 1500),
            FOREIGN_CH: _videos("f", 25, 3000, 1500),
            FAKE_CH: _videos("k", 25, 2500, 2500, likes=0.0005),
        }
        self.comments = {NEW_CH: [f"Am încercat rețeta {i} cu fasole și mi-a ieșit foarte bine, mulțumesc" for i in range(60)],
                         FAKE_CH: ["super", "🔥🔥", "wow", "nice", "bravo"] * 6}

    def get(self, url, params=None, timeout=None):
        ep = urlparse(url).path.rsplit("/", 1)[-1]
        self.calls.append((ep, params))
        p = params or {}
        if ep == "search":
            items = [{"id": {"videoId": f"s{c[-6:]}xxxx"[:11]}, "snippet": {"channelId": c, "channelTitle": self.channels[c]["snippet"]["title"],
                                                                              "title": "Ciorbă de casă", "publishedAt": _iso(3)}}
                     for c in (NEW_CH, WBT_CH, COMP_CH, FOREIGN_CH, FAKE_CH)]
            return _Resp({"items": items})
        if ep == "channels":
            if "forHandle" in p:
                return _Resp({"items": []})
            return _Resp({"items": [self.channels[i] for i in p["id"].split(",") if i in self.channels]})
        if ep == "playlistItems":
            cid = "UC" + p["playlistId"][2:]
            return _Resp({"items": [{"contentDetails": {"videoId": v["id"]}} for v in self.videos.get(cid, [])][: p["maxResults"]]})
        if ep == "videos":
            ids = set(p["id"].split(","))
            return _Resp({"items": [v for vs in self.videos.values() for v in vs if v["id"] in ids]})
        if ep == "commentThreads":
            vid = p["videoId"]
            cid = next((c for c, vs in self.videos.items() if any(v["id"] == vid for v in vs)), None)
            texts = self.comments.get(cid, [])
            off = 20 * next(i for i, v in enumerate(self.videos[cid]) if v["id"] == vid) if cid else 0
            page = texts[off:off + 20] or texts[:20]  # each video its own comments, as on YouTube
            return _Resp({"items": [{"snippet": {"topLevelComment": {"snippet": {"textOriginal": t}}}} for t in page]})
        if ep == "channelSections":
            return _Resp({"items": []})
        raise AssertionError(ep)


class _Resp:
    def __init__(self, data, status=200):
        self._d, self.status_code, self.ok, self.headers = data, status, status < 400, {"content-type": "application/json"}
        self.text = json.dumps(data)

    def json(self):
        return self._d


@pytest.fixture
def world():
    return World()


def _client(world, **kw):
    return YouTubeClient(key="test", session=world, clock=lambda: NOW, **kw)


def _run(world, **kw):
    return yr.radar(get_kg(), _client(world), source="search", safety_fn=None, **kw)


def _by_id(res):
    return {c["channel_id"]: c for c in res["candidates"]}


def test_wbt_excluded_competitor_marked_foreign_dropped(world):
    res = _run(world, category="Food & drink", tier="emergent")
    got = _by_id(res)
    assert WBT_CH not in got and res["excluded"]["wbt"] >= 1
    assert FOREIGN_CH not in got
    assert got[COMP_CH]["checks"]["agency"]["status"] == "competitor"
    assert got[COMP_CH]["recommendation"]["decision"] == "Nu încă"  # at another agency: watch, do not poach
    assert got[NEW_CH]["checks"]["agency"]["status"] == "unknown"
    assert res["disclaimer"].startswith("Scoruri și verificări calculate de WBT")


def test_disclosure_unmarked_and_unknown_paid_flag(world):
    c = _by_id(_run(world, category="Food & drink"))[NEW_CH]
    d = c["checks"]["disclosure"]
    assert d["commercial"] == 2 and d["unmarked"] == 1 and d["status"] == "yellow"
    assert "Pepsi" in d["evidence"][0]
    # Only one video sets hasPaidProductPlacement: the rest are "unknown", never "no paid placement".
    assert d["paid_flag_unknown"] == 1
    assert {b["name"] for b in c["brands"]} == {"Pepsi", "Lidl"}
    assert "Kaufland" in d["mentioned_only"]  # named without any collaboration cue: a mention, not an ad
    assert c["contacts"]["email"] == "colaborari@gusturinoi.ro" and c["contacts"]["instagram"] == "gusturinoi"


def test_conflict_with_brief_brand_competitor(world):
    c = _by_id(_run(world, mode="casting", brand="Coca-Cola", category="Food & drink"))[NEW_CH]
    assert [x["brand"] for x in c["conflict"]] == ["Pepsi"]
    assert c["recommendation"]["decision"] == "Refuză"


def test_growth_and_generic_comments(world):
    got = _by_id(_run(world, category="Food & drink"))
    g = got[NEW_CH]["growth"]
    assert g["ratio"] == 2.0 and g["consistent"] == 1.0 and g["viral"] is None
    assert got[FAKE_CH]["growth"]["ratio"] == 1.0
    auth = got[FAKE_CH]["checks"]["authenticity"]
    assert auth["status"] == "red" and any("generice" in e for e in auth["evidence"])
    assert got[FAKE_CH]["recommendation"]["decision"] == "Refuză"
    assert got[NEW_CH]["checks"]["authenticity"]["status"] in ("green", "yellow")


def test_viral_video_does_not_count_as_growth():
    vids = [yr.video_record(v) for v in _videos("v", 20, 1000, 1000, extra={0: {"statistics": {"viewCount": "90000", "likeCount": "10", "commentCount": "1"}}})]
    g = yr.growth_signal(vids, NOW, False)
    assert g["viral"]["views"] == 90000 and g["ratio"] == 1.0


def test_weights_renormalize_when_data_missing(world):
    world.videos[NEW_CH] = world.videos[NEW_CH][:6]  # too few uploads for growth
    c = _by_id(_run(world, category="Food & drink"))[NEW_CH]
    parts = {p["key"]: p for p in c["score_parts"]}
    assert parts["growth"]["value"] is None and parts["growth"]["weight"] == 0
    assert abs(sum(p["weight"] for p in c["score_parts"]) - 1) < 0.02
    assert "Creștere constantă" in c["missing"]


def test_safety_drops_invented_quotes():
    texts = ["Azi facem o ciorbă de burtă", "Comentariu: ce bun"]
    fake = lambda _t: [{"quote": "pariuri online", "source": 0, "severity": "high", "risk": "jocuri de noroc"},
                       {"quote": "ciorbă de burtă", "source": 0, "severity": "medium", "risk": "test"}]
    res = yr.safety_check(texts, fake)
    assert res["status"] == "yellow" and res["dropped_quotes"] == 1
    assert yr.safety_check(texts, None)["status"] == "unknown"


def test_cache_and_quota(world):
    c = _client(world)
    c.channels([NEW_CH])
    c.channels([NEW_CH])
    assert sum(ep == "channels" for ep, _ in world.calls) == 1  # second answer from the cache
    tight = _client(world, daily_units=150)
    tight.search_videos("rețete")
    with pytest.raises(QuotaExceeded):
        tight.search_videos("altceva")


def test_missing_key(world):
    with pytest.raises(MissingKey):
        YouTubeClient(key="", session=world, clock=lambda: NOW).channels([NEW_CH])


def test_purge_after_30_days(world):
    c = _client(world)
    c.channels([NEW_CH])
    later = YouTubeClient(key="test", session=world, clock=lambda: NOW + timedelta(days=31))
    assert later.purge() == 1
    yr.record_snapshot(NEW_CH, 100, 1000, NOW)
    assert yr.snapshot_history(NEW_CH, NOW + timedelta(days=31)) == []


def test_lookalike_excludes_model_and_wbt(world):
    world.channels[WBT_CH]["snippet"]["title"] = "Ada Petcu"
    res = yr.radar(get_kg(), _client(world), like="Ada Petcu", source="both", safety_fn=None)
    ids = {c["channel_id"] for c in res["candidates"]}
    assert WBT_CH not in ids and NEW_CH in ids
    assert res["like"]["name"] == "Ada Petcu"


def test_prospects_pipeline_and_purge():
    p = prospects.upsert(NEW_CH, snapshot={"name": "Gusturi Noi", "read_at": NOW.isoformat()})
    assert p["status"] == "nou"
    p = prospects.upsert(NEW_CH, status="contactat", note="Am scris pe email")
    assert p["status"] == "contactat" and len(p["history"]) == 2 and p["notes"][0]["text"] == "Am scris pe email"
    assert "contactat" in prospects.export_csv()
    with pytest.raises(ValueError):
        prospects.upsert(NEW_CH, status="inventat")
    with pytest.raises(ValueError):
        prospects.get("../etc/passwd")
    assert prospects.purge_stale(datetime.now(timezone.utc) + timedelta(days=31)) == 1
    p = prospects.get(NEW_CH)
    assert "name" not in p and p["status"] == "contactat" and p["notes"]  # the agency's own data stays


def test_weekly_records_changes(world):
    kg = get_kg()
    prospects.upsert(NEW_CH, status="de urmărit")
    yr.weekly(kg, _client(world))
    world.channels[NEW_CH]["statistics"]["subscriberCount"] = "15000"
    later = YouTubeClient(key="test", session=world, clock=lambda: NOW + timedelta(days=8))
    res = yr.weekly(kg, later)
    assert any(c["kind"] == "creștere" for c in res["changes"])
    assert prospects.changes()


def test_roster_audit_lists_only_wbt(world):
    res = yr.roster_audit(get_kg(), _client(world))
    assert res["status"] == "success"
    assert WBT_CH in {r["channel_id"] for r in res["talents"]} and COMP_CH not in {r["channel_id"] for r in res["talents"]}
    assert all(r["talent_id"] in get_kg().wbt_roster for r in res["talents"])
    assert "Posibil nemarcat" in res["note"]


def test_validation_counts_agent_decisions():
    snap = {"name": "X", "recommendation": {"decision": "Semnează"}, "score": 0.8}
    prospects.upsert(NEW_CH, snapshot=snap)
    prospects.upsert(NEW_CH, status="contactat")
    prospects.upsert(FAKE_CH, snapshot=snap)
    prospects.upsert(FAKE_CH, status="refuzat")
    prospects.upsert(FOREIGN_CH, snapshot=snap)  # still "nou": no human decision
    v = prospects.validation()
    assert v["decided"] == 2 and v["precision"] == 0.5


def test_bitly_and_platforms_are_not_collaborations():
    kg = get_kg()
    gi = yr.GraphIndex(kg)
    vids = [yr.video_record(v) for v in _videos("p", 3, 100, 100, extra={
        0: {"description": "Ascultă pe Spotify: bit.ly/piesa-noua"},
        1: {"description": "Mulțumesc că mă urmăriți! Pepsi e băutura mea preferată de mic copil, de fapt nu, glumesc, mereu am iubit apa plată și "
                           "sucurile naturale, dar asta e altă poveste. Abonează-te."},
        2: {"title": "cod reducere GRAURE pe sneaker-store"},
    })]
    d = yr.disclosure_check(vids, gi, kg.ref_year)
    assert d["commercial"] == 1 and d["unmarked"] == 1  # only the promo code
    assert "Pepsi" in d["mentioned_only"]


@pytest.fixture
def offline_radar(world, monkeypatch):
    """The agent tool and routes build their own client: point it at the simulated API, without Gemini."""
    monkeypatch.setattr("services.youtube_radar.YouTubeClient", lambda *a, **k: _client(world))
    monkeypatch.setattr("services.youtube_radar.gemini_safety", lambda texts: [])
    return world


def test_agent_tool_shortlist_and_export(offline_radar, ctx):
    from wbt_agent.tools import discovery_tools as dt
    from wbt_agent.tools.graph_tools import set_shortlist
    from wbt_agent.tools.plan_tools import export_deliverable

    res = dt.youtube_radar(mode="recruit", category="Food & drink", tool_context=ctx)
    assert res["status"] == "success" and res["_ui"]["youtube_candidates"]["candidates"]
    ids = {c["id"] for c in res["candidates"]}
    assert f"youtube:{NEW_CH}" in ids and f"youtube:{WBT_CH}" not in ids
    assert all(set(c["checks"]) >= {"active", "authenticity", "safety", "disclosure", "agency"} for c in res["candidates"])
    sl = set_shortlist([f"youtube:{NEW_CH}", "Ada Petcu", "youtube:UCzzzzzzzzzzzzzzzzzzzzzz"], tool_context=ctx)
    assert sl["shortlist"][0] == {"id": f"youtube:{NEW_CH}", "name": "Gusturi Noi", "external": True}
    assert sl["not_found"] == ["youtube:UCzzzzzzzzzzzzzzzzzzzzzz"]  # not found by the radar: not invented
    up = dt.prospect_update(f"youtube:{NEW_CH}", "de urmărit", "bun pentru Lidl", tool_context=ctx)
    assert up["prospect"]["status"] == "de urmărit" and up["prospect"]["name"] == "Gusturi Noi"
    assert dt.prospect_update(NEW_CH, "pe gânduri", tool_context=ctx)["status"] == "error"
    ex = export_deliverable(tool_context=ctx)
    from wbt_agent import config

    md = next(config.EXPORTS_DIR.glob("*.md")).read_text()
    assert ex["status"] == "success" and "Gusturi Noi (YouTube, din afara rosterului, de contactat)" in md


def test_agent_tool_reports_missing_key(monkeypatch, ctx):
    monkeypatch.setattr("services.youtube_radar.YouTubeClient", lambda *a, **k: YouTubeClient(key=""))
    res = __import__("wbt_agent.tools.discovery_tools", fromlist=["x"]).youtube_radar(category="food", tool_context=ctx)
    assert res["status"] == "error" and "YOUTUBE_API_KEY" in res["error_message"]


def test_card_stats_and_benchmarks(world):
    res = _run(world, category="Food & drink")
    c = _by_id(res)[NEW_CH]
    st = c["stats"]
    assert st["total_views"] == 900_000 and st["video_count"] == 120 and st["gap_days"] == 4.0
    assert st["spark"][0] == 1500 and st["spark"][-1] == 3000 and len(st["spark"]) == 20  # oldest first
    assert (st["views_low"], st["views_high"]) == (1500, 3000) and st["uploads_30d"] == 6
    assert st["subs_change"] is None  # one read: nothing to compare with
    assert not [k for k in c if k.startswith("_")] and not [k for k in c["checks"]["disclosure"] if k.startswith("_")]
    assert res["benchmarks"] == {}  # fewer than four channels per tier: no median worth showing


def test_subs_change_needs_a_day():
    snap = lambda d, n: {"at": (NOW - timedelta(days=d)).isoformat(), "subs": n}
    assert yr.subs_change([snap(0.2, 100), snap(0, 110)], NOW) is None
    assert yr.subs_change([snap(10, 1000), snap(0, 1100)], NOW) == {"days": 10, "diff": 100, "ratio": 0.1}


def test_reason_says_when_views_go_down(world):
    world.videos[NEW_CH] = _videos("n", 25, 1200, 1500)
    rec = _by_id(_run(world, category="Food & drink"))[NEW_CH]["recommendation"]
    assert rec["decision"] == "Nu încă" and "scad (×0,80" in rec["reason"]  # not a channel to recruit now
    rec = _by_id(_run(world, category="Food & drink", mode="casting"))[NEW_CH]["recommendation"]
    assert rec["decision"] == "Propune" and "scad (×0,80)" in rec["reason"]  # fine for a brief, but said out loud


def test_read_at_is_when_youtube_was_read(world):
    _run(world, category="Food & drink")
    later = YouTubeClient(key="test", session=world, clock=lambda: NOW + timedelta(days=2))
    res = yr.radar(get_kg(), later, source="search", safety_fn=None, category="Food & drink")
    assert _by_id(res)[NEW_CH]["read_at"] == NOW.isoformat()  # uploads come from the two-day-old cache


def _sorter(verdicts, calls=None):
    """A model that sorts the pages by name: {name: (kind, on_theme)}; whoever is not named is a creator."""
    def ask(prompt):
        if calls is not None:
            calls.append(prompt)
        out = []
        for m in re.finditer(r"^\[(\d+)\] (.+?) \(", prompt, re.M):
            kind, on = verdicts.get(m.group(2), ("creator", True))
            out.append({"page": int(m.group(1)), "kind": kind, "on_theme": on, "reason": "după titluri"})
        return out
    return ask


def test_prefilter_takes_out_shows_and_off_theme(world):
    calls = []
    ask = _sorter({"Rețete Rapide": ("emisiune", True), "Balkandreea": ("creator", False)}, calls)
    res = _run(world, category="Food & drink", prefilter_fn=ask)
    assert set(_by_id(res)) == {NEW_CH}
    assert {x["channel_id"]: x["why"] for x in res["prefilter"]["removed"]} == {FAKE_CH: "emisiune TV", COMP_CH: "în afara temei"}
    assert res["prefilter"]["status"] == "ok" and res["n_read"] == 3
    assert "Chefi la cuțite" in calls[0] and "Gusturi Noi" in calls[0]
    _run(world, category="Food & drink", prefilter_fn=ask)
    assert len(calls) == 1  # the same pages and theme: answered from disk
    # A search without a theme has nothing to be off.
    assert COMP_CH in _by_id(_run(world, prefilter_fn=ask))


def test_prefilter_leaves_the_list_whole_without_an_answer(world):
    def broken(_prompt):
        raise RuntimeError("503")

    for ask, status in ((None, "off"), (lambda p: None, "unavailable"), (broken, "unavailable"), (lambda p: [{"page": 99, "kind": "emisiune"}], "unavailable"),
                        (lambda p: [{"page": 0, "kind": "neclar", "on_theme": True, "reason": ""}], "partial")):
        res = _run(world, category="Food & drink", prefilter_fn=ask)
        assert res["prefilter"]["status"] == status and len(res["candidates"]) == 3, status


def test_quota_reached_while_reading_keeps_what_was_read(world):
    full = _client(world)
    yr.radar(get_kg(), full, source="search", safety_fn=None, category="Food & drink")
    spent_before_reading = full.spent - 2 * 3 - 3 * 3  # 2 units per channel read, 3 comment pages each
    client = _client(world, cache_dir=full.cache_dir.parent / "other", daily_units=spent_before_reading + 2)
    res = yr.radar(get_kg(), client, source="search", safety_fn=None, category="Food & drink")
    assert res["partial"] and "Bugetul zilnic" in res["partial_reason"] and len(res["candidates"]) == 1


def test_safety_answers_are_cached(world):
    calls = []
    fn = yr.cached_safety(_client(world), lambda t: calls.append(t) or [])
    assert fn(["a"]) == [] and fn(["a"]) == [] and len(calls) == 1
    broken = yr.cached_safety(_client(world), lambda t: None)
    assert broken(["b"]) is None and broken(["b"]) is None  # no model: asked again next time


@pytest.mark.parametrize("ref", [
    NEW_CH, f"https://www.youtube.com/channel/{NEW_CH}/videos", "https://youtu.be/n00000000", "@gusturinoi", "https://www.youtube.com/@gusturinoi?si=x",
    "https://youtube.com/c/gusturinoi",
])
def test_resolve_channel(world, ref, monkeypatch):
    world.videos[NEW_CH][0]["id"] = "n0000000000"[:11]
    world.videos[NEW_CH][0]["snippet"]["channelId"] = NEW_CH
    monkeypatch.setattr(YouTubeClient, "channel_by_handle", lambda self, h: world.channels[NEW_CH] if h.lstrip("@") == "gusturinoi" else None)
    ref = ref.replace("n00000000", "n0000000000"[:11])
    assert yr.resolve_channel(_client(world), ref)["id"] == NEW_CH


@pytest.mark.parametrize("ref", ["rețete de post", "https://www.youtube.com/watch?v=", "https://www.youtube.com/playlist?list=PL1", "@nimeni"])
def test_resolve_channel_refuses_what_it_cannot_find(world, ref):
    with pytest.raises(yr.YouTubeError):
        yr.resolve_channel(_client(world), ref)


def test_analyze_channel_detail(world):
    res = yr.analyze_channel(get_kg(), NEW_CH, _client(world), safety_fn=None)
    c, d = res["candidate"], res["detail"]
    assert c["checks"]["safety"]["status"] == "unknown" and c["sources"] == ["Analizat direct"]
    assert len(d["uploads"]) == 25 and sum(u["collab"] for u in d["uploads"]) == 2
    assert [(f["label"], f["n"]) for f in d["formats"]] == [("Long-form", 25)]
    assert sum(w["n"] for w in d["weekdays"]) == 25
    assert {tuple(x["brands"]): x["marked"] for x in d["collabs"]} == {("Pepsi",): False, ("Lidl",): True}
    own = yr.analyze_channel(get_kg(), WBT_CH, _client(world), safety_fn=None)["candidate"]
    assert own["recommendation"]["decision"] == "În roster"


@pytest.fixture
def api(offline_radar, monkeypatch):
    from fastapi.testclient import TestClient

    from wbt_agent import radar_routes
    from wbt_agent.app import app

    monkeypatch.setattr(radar_routes, "_client", lambda: _client(offline_radar))
    return TestClient(app)


def _events(text):
    return [json.loads(line[6:]) for line in text.splitlines() if line.startswith("data: ")]


def test_stream_reports_progress_then_result(api):
    r = api.get("/api/radar/youtube/stream", params={"category": "food", "source": "search"})
    evs = _events(r.text)
    assert {e["stage"] for e in evs[:-1]} == {"find", "read", "filter", "check"} and all(e["done"] <= e["total"] for e in evs[:-1])
    assert evs[-1]["type"] == "result" and NEW_CH in {c["channel_id"] for c in evs[-1]["result"]["candidates"]}
    evs = _events(api.get("/api/radar/youtube/stream", params={"like": "Nimeni Cunoscut Xyz"}).text)
    assert evs[-1]["type"] == "error" and "Nu găsesc talentul" in evs[-1]["message"]
    assert _events(api.get("/api/radar/youtube/stream", params={"category": "food", "source": "search", "k": 200}).text)[-1]["type"] == "result"
    assert api.get("/api/radar/youtube", params={"k": 201}).status_code == 422


def test_prefilter_is_on_by_default_and_can_be_turned_off(api, monkeypatch):
    monkeypatch.setattr("services.radar_prefilter.gemini_ask", _sorter({"Gusturi Noi": ("emisiune", True)}))
    ask = {"category": "food", "source": "search"}
    on = api.get("/api/radar/youtube", params=ask).json()
    assert NEW_CH not in _by_id(on) and on["prefilter"]["removed"][0]["name"] == "Gusturi Noi"
    off = api.get("/api/radar/youtube", params={**ask, "prefilter": "false"}).json()
    assert NEW_CH in _by_id(off) and off["prefilter"]["status"] == "off"


def test_search_stops_when_nobody_waits(world):
    def progress(stage, done, total):
        if stage == "read":
            raise yr.Cancelled
    with pytest.raises(yr.Cancelled):
        _run(world, category="Food & drink", progress=progress)
    assert not any(ep == "commentThreads" for ep, _ in world.calls)


def test_channel_route_and_first_figures_in_the_pipeline(api):
    body = {"status": "de urmărit", "snapshot": {"name": "Gusturi Noi", "read_at": NOW.isoformat()}, "last_read": {"subs": 12000, "growth": 2.0, "x": 1}}
    assert api.put(f"/api/prospects/{NEW_CH}", json=body).json()["last_read"]["subs"] == 12000
    res = api.get("/api/radar/channel", params={"ref": NEW_CH}).json()
    assert res["candidate"]["pipeline"]["status"] == "de urmărit" and res["prospect"]["notes"] == []
    assert api.get("/api/radar/channel", params={"ref": "ceva fără sens"}).status_code == 400
    assert "Ada Petcu" in api.get("/api/radar/meta").json()["like_talents"]


def test_prospect_brand_ties_reach_the_graph_layer_and_expire(api):
    kg = get_kg()
    tid = kg.resolve("Alina Ceusan", "talent")
    body = {"status": "de urmărit", "snapshot": {"name": "Gusturi Noi", "read_at": NOW.isoformat()},
            "brand_ties": [{"brand_id": "brand:pepsi", "year": 2026, "videos": 2}, {"brand_id": "brand:nu-exista", "year": 2026}],
            "graph_talent": tid}
    p = api.put(f"/api/prospects/{NEW_CH}", json=body).json()
    assert p["brand_ties"] == [{"brand_id": "brand:pepsi", "year": 2026, "videos": 2}] and p["graph_talent"] == tid
    # Something the graph does not have is not kept as a talent.
    assert api.put(f"/api/prospects/{NEW_CH}", json={**body, "graph_talent": "talent:nimeni"}).json()["graph_talent"] is None
    layer = api.get("/api/graph/prospects").json()
    assert [n["id"] for n in layer["nodes"]] == [f"prospect:yt:{NEW_CH}"]
    assert layer["edges"][0]["o"] == "brand:pepsi"
    # Brands seen in the posts are platform data: blanked with the rest after 30 days.
    prospects.purge_stale(datetime.now(timezone.utc) + timedelta(days=31))
    assert "brand_ties" not in prospects.get(NEW_CH)
    assert api.get("/api/graph/prospects").json()["unplaced"] == 1


def test_agency_read_from_the_channel_page(world, tmp_path):
    """A creator the graph does not know can still say who represents them."""
    gi = yr.GraphIndex(get_kg())

    def check(text):
        return yr.agency_check(gi, None, text, "descriere")

    assert check("Colaborări: ana@hitalent.ro")["status"] == "competitor" and "HITalent" in check("Colaborări: ana@hitalent.ro")["label"]
    res = check("Management: vlad@wtalent.ro")  # by the agency's site
    assert res["status"] == "competitor" and res["agencies"] == ["agency:w-talent-management-hub"]
    assert check("instagram.com/wtalenthub")["agencies"] == ["agency:w-talent-management-hub"]
    assert check("Contact: ana@altwtalent.ro")["status"] != "competitor"  # another domain with the same ending
    assert check("Management: Iconic Talents United")["status"] == "competitor"
    assert check("Contact: ingrid@wbt.ro")["status"] == "wbt"
    for text in ("Management: ion@firma.ro", "Impresar: 0722 309 220", "Business: ana@power-talentagency.it", "Reprezentată de Firma X"):
        assert check(text)["status"] == "possible" and text in check(text)["evidence"][0], text
    for text in ("Contact: colaborari@gusturinoi.ro", "Social media management: eu@gmail.com", "Account managed by parents", "Fost manager la bancă", ""):
        assert check(text)["status"] == "unknown", text
    # A line repeated under the videos counts; one that appears once (a guest's manager) does not.
    vids = [{"description": "Azi gătim\nManagement: ion@firma.ro"}] * 3
    assert check(yr.channel_text("", vids))["status"] == "possible" and check(yr.channel_text("", vids[:1]))["status"] == "unknown"
    # In a run it shows on the candidate and in the reason, but does not decide.
    before = _by_id(_run(world, category="Food & drink", tier="emergent"))[NEW_CH]["recommendation"]["decision"]
    world.channels[NEW_CH]["snippet"]["description"] += "\nManagement: ion@firma.ro"
    got = _by_id(yr.radar(get_kg(), _client(world, cache_dir=tmp_path), source="search", safety_fn=None, category="Food & drink", tier="emergent"))[NEW_CH]
    assert got["checks"]["agency"]["status"] == "possible" and got["recommendation"]["decision"] == before


def test_conflict_route(api):
    r = api.post("/api/radar/conflict", json={"brand": "brand:coca-cola", "brand_ties": [{"brand_id": "brand:pepsi", "year": get_kg().ref_year}]})
    assert r.status_code == 200 and r.json()["verdict"] == "conflict"
    assert api.post("/api/radar/conflict", json={"brand": "Nimic Xyz"}).status_code == 404
    assert api.post("/api/radar/conflict", json={"brand": "Coca-Cola", "brand_ties": [{"brand_id": "brand:pepsi", "year": 1}]}).status_code == 422
    r = api.post("/api/radar/conflicts", json={"brand_ties": [{"brand_id": "brand:pepsi", "year": get_kg().ref_year}]})
    assert r.status_code == 200 and r.json()["conflicts"][0]["brand"] == "Pepsi"
    brands = api.get("/api/radar/meta").json()["brands"]
    assert any(b["id"] == "brand:coca-cola" for b in brands) and all(b["subcategory"] for b in brands)


def test_weekly_keeps_brand_ties_fresh(world):
    prospects.upsert(NEW_CH, status="de urmărit")
    yr.weekly(get_kg(), _client(world))
    p = prospects.get(NEW_CH)
    assert isinstance(p["brand_ties"], list) and "graph_talent" in p
