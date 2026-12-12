"""YouTube radar on a simulated YouTube Data API: no key, no network."""
from __future__ import annotations

import json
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
