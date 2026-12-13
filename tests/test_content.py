"""Content analysis and its presentation, on the simulated YouTube API and a fake model: no key, no network."""
from __future__ import annotations

import asyncio
import json
import re

import pytest
from tests.test_youtube import NEW_CH, NOW, WBT_CH, _client, _events, _videos, offline_radar, world  # noqa: F401  (fixtures)

from services import abcd
from services import content_analysis as ca
from services.youtube_discovery import YouTubeError
from wbt_agent import config, content_deck
from wbt_agent.kg import get_kg


def seen(brand=None, elements=(), **over):
    """What the model saw: everything there from the first second, except what `over` changes."""
    checks = {k: {"met": True, "at": "0:01", "evidence": "se vede"} for _, k, _, _ in abcd.SEEN}
    return abcd.AbcdSeen(**(checks | over), promoted_brand=brand, brand_elements=[{"kind": k, "at": at} for k, at in elements])


def test_abcd_rules_are_applied_in_code():
    no = {"met": False, "at": None, "evidence": "lipsește"}
    e = abcd.evaluate(seen(early_face={"met": True, "at": "0:05", "evidence": "fața"}, people={"met": True, "at": "9:00", "evidence": "oameni"}, on_screen_text=no), 60)
    got = {c["key"]: c["met"] for c in e["criteria"]}
    assert got["early_face"] is False and got["people"] is None  # later than the first 5 seconds; a moment past the end
    assert "text_matches_speech" not in got and "product_used" not in got
    assert next(x for x in e["letters"] if x["letter"] == "B")["of"] == 0  # nothing promoted: not a zero
    ad = abcd.evaluate(seen("Lidl", [("nume rostit", "0:02"), ("produs sau ambalaj", "0:10"), ("logo sau nume pe ecran", "0:11"), ("produs sau ambalaj", "0:30")]), 60)
    got = {c["key"]: c["met"] for c in ad["criteria"]}
    assert (got["early_brand"], got["spoken_brand"], got["two_ways"], got["three_times"]) == (False, True, True, False)  # heard early, seen later; 0:10 and 0:11 are one shot


def test_abcd_compares_groups_only_with_two_videos_on_each_side():
    good, weak = abcd.evaluate(seen(), 60), abcd.evaluate(seen(spoken_cta={"met": False, "at": None, "evidence": "-"}), 60)
    top = abcd.compare([good, good], [weak, weak])[0]
    assert (top["key"], top["good"], top["weak"], top["gap"]) == ("spoken_cta", [2, 2], [0, 2], 1.0)
    assert all(r["gap"] is None for r in abcd.compare([good], [weak, weak]))


class FakeModel:
    """Answers each schema; `watched` counts the videos it was shown."""

    def __init__(self, broken=(), no_agentic=False, **synthesis):
        self.no_agentic = no_agentic
        self.watched, self.broken, self.synthesis, self.sheets = [], broken, synthesis, None

    def __call__(self, system, contents, schema):
        if schema is ca.VideoReading:
            vid = contents[0]["uri"].split("v=")[1]
            self.watched.append(contents[0])
            if contents[0]["processing"] == "agentic" and self.no_agentic:
                raise type("Refused", (Exception,), {"status_code": 400})("agentic not supported")
            if vid in self.broken:
                raise RuntimeError("video blocked")
            return ca.VideoReading(summary="O rețetă.", topic="cină", hook="Arată farfuria gata.", hook_type="rezultatul final", hook_strength="puternic",
                                   structure=[{"at": "0:00", "text": "Farfuria"}, {"at": "59:00", "text": "Inventat"}], strengths=[{"at": "0:03", "text": "Ritm bun"}],
                                   weaknesses=[{"at": "fără", "text": "Sunet slab"}], production="Lumină caldă", tone="cald", brands=[], abcd=seen())
        if schema is ca.Synthesis:
            self.sheets = json.loads(contents)["videoclipuri"]
            weak = [s["cod"] for s in self.sheets if s["rol"] == "Sub obișnuit"]
            c = {"title": "Deschide cu rezultatul", "text": "Farfuria apare prima.", "videos": ["V1"]}
            base = dict(headline="Rețetele simple merg.", summary="Canal de rețete. Crește cu 40% pe lună.", pillars=[c], limits=[c], recommendations=[c], brand_fit=[c],
                        works=[{**c, "title": "Stilul canalului", "missing_in": []}, {**c, "missing_in": weak}],
                        ideas=[{**c, "hook": "Farfuria pe masă", "format": "Short"}])
            return ca.Synthesis(**(base | self.synthesis))
        if schema is content_deck.DeckCopy:
            self.brief = json.loads(contents)
            t = "Rețetele deschid cu rezultatul final"
            return content_deck.DeckCopy(subtitle="Ce face canalul", message="Un canal de rețete clare.", pillars=t, works="Videoclipurile bune aduc cu 300% mai mult", limits=t, recommendations=t,
                                         ideas=t, brand_fit=t, closing="Ce urmează", takeaways=["Rețete simple"], next_steps=[{"title": "Alege ideea", "text": "Echipa alege o idee."}])
        raise AssertionError(schema)


@pytest.fixture
def varied(world):  # noqa: F811
    """Views that differ, a long video, and one too new to judge."""
    vids = _videos("n", 25, 3000, 3000, extra={
        3: {"statistics": {"viewCount": "30000", "likeCount": "900", "commentCount": "90"}}, 4: {"statistics": {"viewCount": "300", "likeCount": "9", "commentCount": "1"}},
        1: {"description": "#publicitate Produs oferit de Lidl"}})
    vids[0]["snippet"]["publishedAt"] = NOW.isoformat().replace("+00:00", "Z")
    vids[0]["statistics"]["viewCount"] = "10"
    world.videos[NEW_CH] = vids
    return world


def _run(world, ask=None, ref=NEW_CH, **kw):  # noqa: F811
    return ca.analyze_content(get_kg(), ref, _client(world), ask or FakeModel(), safety_fn=None, **kw)


def test_sample_compares_good_and_weak_videos(varied):
    ask = FakeModel()
    a = _run(varied, ask)
    roles = {v["id"][-2:]: (v["role"], v["lift"]) for v in a["videos"]}
    assert roles["03"] == ("top", 10.0) and roles["04"] == ("weak", 0.1)
    assert roles["01"][0] == "collab" and roles["00"] == ("recent", None)  # published today: no verdict on its views
    assert len(a["videos"]) <= ca.MAX_VIDEOS
    assert a["figures"]["views_median"] == a["figures"]["formats"][0]["views_usual"] == 3000  # one "usual" everywhere
    assert {p["processing"] for p in ask.watched} == {"agentic"} and all(v["watched_s"] == v["duration_s"] for v in a["videos"])  # 9 minutes long: seen to the end


def test_a_model_without_agentic_video_reads_the_opening(varied):
    ask = FakeModel(no_agentic=True)
    a = _run(varied, ask)
    assert {v["watched_s"] for v in a["videos"]} == {ca.STATIC_MAX_S} and ask.watched[-1]["processing"]["end_offset"] == "300s"
    short = {"id": "x", "title": "t", "duration_s": 30, **ca._mode(30)}
    assert ca._processing(short) == {"type": "static", "fps": 3}  # all of it, at more frames a second


def test_one_video_is_checked_on_its_own(varied):
    vid = varied.videos[NEW_CH][3]["id"] = "singleVideo"
    v = ca.check_video(f"https://www.youtube.com/watch?v={vid}", " Lidl ", _client(varied), FakeModel())
    assert v["id"] == vid and v["reading"]["abcd"]["letters"][0]["met"] > 0
    with pytest.raises(YouTubeError, match="Nu recunosc"):
        ca.check_video("https://example.com/", None, _client(varied), FakeModel())


def test_good_and_weak_videos_of_the_same_format_are_compared():
    def up(i, short, views, days=30):
        return {"id": f"{i:011d}", "title": "t", "published": (NOW - ca.timedelta(days=days + i)).isoformat(), "views": views, "likes": 1, "comments": 1,
                "duration_s": 40 if short else 900, "short": short}
    # Shorts vary a lot, long videos hardly: by lift alone every good one would be a Short.
    ups = [up(i, True, v) for i, v in enumerate([90_000, 50_000, 1000, 1000, 1000, 1000, 900, 100, 90])] + [up(20 + i, False, v) for i, v in enumerate([7000, 5000, 5000, 5000, 3000])]
    picks = ca.pick_videos(ups, NOW, True)
    for short in (True, False):
        assert {"top", "weak"} <= {p["role"] for p in picks if p["short"] == short}


def test_inactive_channel_is_said_up_front(varied):
    for v in varied.videos[NEW_CH]:
        v["snippet"]["publishedAt"] = v["snippet"]["publishedAt"].replace("2026", "2024")
    a = _run(varied)
    deck = content_deck.build_deck(a, "brand", content_deck.write_copy(a, "brand", ask=FakeModel()))
    assert a["figures"]["last_upload_days"] > 60 and any("ultima încărcare e din" in s["title"] for s in deck["slides"])


def test_what_the_model_cannot_know_is_dropped(varied):
    a = _run(varied, FakeModel(limits=[{"title": "Fără dovadă", "text": "Nu citează nimic real.", "videos": ["V99"]}]))
    r = a["videos"][0]["reading"]
    assert [m["at"] for m in r["structure"]] == ["0:00"] and r["weaknesses"] == []  # a moment past the end, and one without a time
    assert a["limits"] == [] and a["dropped"] > 0
    assert a["summary"] == "Canal de rețete."  # the sentence with a figure is gone
    assert [w["sets_apart"] for w in a["works"]] == [True, False] and a["works"][1]["title"] == "Stilul canalului"


@pytest.mark.parametrize("text,kept", [
    ("Filmează în 4K, gata în 5 minute.", True), ("Are 20 mii de vizualizări.", False), ("Aduce de două ori mai mult.", False), ("Crește retenția.", False), ("Strânge 3x mai mult.", False)])
def test_performance_figures_come_only_from_code(text, kept):
    assert bool(ca.clean_text(text, 200)) is kept


def test_readings_are_cached_and_one_blocked_video_does_not_stop_the_rest(varied):
    steps = []
    first = FakeModel()
    a = _run(varied, first, progress=lambda *s: steps.append(s))
    assert [s[0] for s in (steps[0], steps[1], steps[-1])] == ["channel", "watch", "synthesis"] and ("watch", len(a["videos"]), len(a["videos"])) in steps
    again = FakeModel()
    _run(varied, again)
    assert again.watched == []
    asked = varied.videos[WBT_CH][12]
    asked["id"], asked["snippet"]["channelId"] = "askedVideo1", WBT_CH
    b = _run(varied, FakeModel(broken={varied.videos[WBT_CH][5]["id"]}), ref="https://youtu.be/askedVideo1")
    assert (b["videos"][0]["id"], b["videos"][0]["role"]) == ("askedVideo1", "asked")  # a video link asks about that video
    with pytest.raises(YouTubeError, match="prea puține pentru o analiză"):
        _run(varied, FakeModel(broken={v["id"] for v in varied.videos["UCcccccccccccccccccccccc"]}), ref="UCcccccccccccccccccccccc")


def test_only_the_videos_the_user_picked_are_watched(varied):
    vids, other = varied.videos[NEW_CH], varied.videos[WBT_CH][12]
    for v, i in ((vids[3], "pickedGood1"), (vids[4], "pickedWeak1"), (vids[0], "pickedToday"), (other, "otherChanel")):
        v["id"] = i
    other["snippet"]["channelId"] = WBT_CH
    ask = FakeModel()
    a = _run(varied, ask, chosen=["pickedWeak1", "pickedGood1", "pickedToday", "pickedGood1"])
    assert [(v["code"], v["id"], v["role"]) for v in a["videos"]] == [("V1", "pickedWeak1", "weak"), ("V2", "pickedGood1", "top"), ("V3", "pickedToday", "recent")]
    assert a["chosen"] is True and len(ask.watched) == 3
    b = _run(varied, FakeModel(works=[]), chosen=["pickedWeak1", "pickedToday"])  # nothing above the usual: no "what works", still an analysis
    assert b["works"] == [] and content_deck.build_deck(b, "echipa", content_deck.write_copy(b, "echipa", ask=FakeModel()))["slides"]
    one = _run(varied, FakeModel(works=[]), chosen=["pickedWeak1"])  # a single video: nothing to compare, its own ABCD instead
    assert len(one["videos"]) == 1 and one["abcd"] == []
    deck = content_deck.build_deck(one, "echipa", content_deck.write_copy(one, "echipa", ask=FakeModel()))
    assert "chart" not in {s["layout"] for s in deck["slides"]} and any(s.get("columns", [])[-1:] == ["Moment"] for s in deck["slides"])
    assert "1 videoclipuri" not in json.dumps(deck, ensure_ascii=False) + content_deck.build_page(one, "echipa", content_deck.write_copy(one, "echipa", ask=FakeModel()))
    with pytest.raises(YouTubeError, match="între 1 și 12"):
        _run(varied, chosen=[f"video{i:06d}" for i in range(13)])
    with pytest.raises(YouTubeError, match="același canal"):
        _run(varied, chosen=["pickedWeak1", "otherChanel"])


def test_too_few_videos(varied):
    varied.videos[NEW_CH] = varied.videos[NEW_CH][:2]
    with pytest.raises(YouTubeError, match="prea puține videoclipuri"):
        _run(varied)


def test_saved_analysis_is_purged_with_the_youtube_cache(varied):
    _run(varied)
    client = _client(varied)
    assert ca.saved(client, NEW_CH)["channel_id"] == NEW_CH
    with pytest.raises(YouTubeError):
        ca.saved(client, "../../etc")
    path = ca._saved_path(client, NEW_CH)
    path.write_text(path.read_text().replace('"version": 2', '"version": 0'))
    assert ca.saved(client, NEW_CH) is None  # written by an older release: made again, not misread
    path.write_text(path.read_text().replace('"version": 0', '"version": 2'))
    client.clock = lambda: NOW + ca.timedelta(days=31)
    assert ca.saved(client, NEW_CH) is None
    client.purge()
    assert not list((client.cache_dir / "api" / "content").glob("*.json"))


def _deck(res):
    return json.loads((config.EXPORTS_DIR / res["deck_url"].rsplit("/", 1)[1]).read_text(encoding="utf-8"))


def test_presentation_by_audience(varied):
    a = _run(varied, FakeModel(limits=[{"title": "Sunetul e slab", "text": "Se aude ecou.", "videos": ["V1"]}]))
    team = content_deck.present(get_kg(), a, "echipa", ask=FakeModel())
    deck = _deck(team)
    assert deck["theme"] == "wbt" and {s["layout"] for s in deck["slides"]} <= {"title", "statement", "kpis", "points", "chart", "table", "closing"}
    assert "Sunetul e slab" in json.dumps(deck, ensure_ascii=False)
    assert any("ABCD" in s["title"] for s in deck["slides"])
    assert "300%" not in json.dumps(deck) and content_deck.DEFAULT_TITLES["works"] in team["slides"]  # the model's figure is refused
    model = FakeModel()
    brand = content_deck.present(get_kg(), a, "brand", "Coca-Cola", ask=model)
    page = (config.EXPORTS_DIR / brand["pdf_url"].rsplit("/", 1)[1]).read_text(encoding="utf-8")
    for text in (json.dumps(_deck(brand), ensure_ascii=False), page, json.dumps(model.brief, ensure_ascii=False)):
        assert "ABCD" not in text and "Sub obișnuit" not in text and "puternic" not in text and "verifică-le" not in text
        assert "Sunetul e slab" not in text and "Se aude ecou" not in text  # a brand does not get the notes for the creator
    assert "Coca-Cola" in page and re.fullmatch(r"/api/exports/[a-z0-9-]+\.deck\.json", brand["deck_url"])
    with pytest.raises(ValueError):
        content_deck.present(get_kg(), a, "presa", ask=model)


def test_presentation_warns_about_a_rival_and_survives_without_the_model(varied):
    a = _run(varied) | {"brands": [{"id": get_kg().resolve("Pepsi", "brand"), "name": "Pepsi"}], "name": "<script>x</script>"}

    def down(*_a):
        raise RuntimeError("503")
    res = content_deck.present(get_kg(), a, "brand", "Coca-Cola", ask=down)
    assert "Pepsi" in res["warning"] and res["written_by_model"] is False and len(res["slides"]) >= 7
    assert "<script>x" not in (config.EXPORTS_DIR / res["pdf_url"].rsplit("/", 1)[1]).read_text(encoding="utf-8")


@pytest.fixture
def offline_content(offline_radar, monkeypatch):  # noqa: F811
    from wbt_agent import radar_routes

    monkeypatch.setattr(radar_routes, "_client", lambda: _client(offline_radar))
    monkeypatch.setattr(ca, "YouTubeClient", lambda: _client(offline_radar))
    for fn in (ca.analyze_content, ca.latest_or_new):
        monkeypatch.setitem(fn.__kwdefaults__ or {}, "ask", FakeModel())
        fn_defaults = tuple(FakeModel() if d is ca.gemini else d for d in fn.__defaults__)
        monkeypatch.setattr(fn, "__defaults__", fn_defaults)
    monkeypatch.setattr(content_deck.present, "__defaults__", tuple(FakeModel() if d is ca.gemini else d for d in content_deck.present.__defaults__))
    return offline_radar


def test_routes(offline_content):
    from fastapi.testclient import TestClient

    from wbt_agent.app import app

    api = TestClient(app)
    assert api.get("/api/radar/content", params={"channel": NEW_CH}).json() == {"analysis": None}
    assert api.post("/api/radar/content/presentation", json={"channel": NEW_CH}).status_code == 404
    evs = _events(api.get("/api/radar/content/stream", params={"channel": NEW_CH}).text)
    assert evs[0]["type"] == "progress" and evs[-1]["type"] == "result"
    assert api.get("/api/radar/content", params={"channel": NEW_CH}).json()["analysis"]["headline"]
    made = api.post("/api/radar/content/presentation", json={"channel": NEW_CH, "audience": "creator"}).json()
    assert [x["kind"] for x in made["artifacts"]] == ["deck", "pdf"]
    assert all(api.get(x["url"]).status_code == 200 for x in made["artifacts"])
    assert api.get("/api/radar/content", params={"channel": "../x"}).status_code == 422
    assert api.get("/api/radar/content/stream", params={"channel": NEW_CH, "videos": "../x"}).status_code == 422
    evs = _events(api.get("/api/radar/content/stream", params={"channel": NEW_CH, "videos": "unknownVid1"}).text)
    assert evs[-1]["type"] == "error" and "nu pot fi urmărite" in evs[-1]["message"]


def test_agent_tools(offline_content):
    from wbt_agent.app import TOOL_LABELS, _summarize
    from wbt_agent.tools import WORKFLOW_TOOLS
    from wbt_agent.tools.content_tools import analyze_content, content_presentation

    assert {t.__name__ for t in WORKFLOW_TOOLS} <= set(TOOL_LABELS)
    a = asyncio.run(analyze_content(f"youtube:{NEW_CH}"))
    assert a["status"] == "success" and a["works"][0]["videos"][0]["url"].startswith("https://www.youtube.com/") and "_ui" not in a
    assert "videoclipuri urmărite" in _summarize("analyze_content", a)
    d = asyncio.run(content_presentation(f"youtube:{NEW_CH}", audience="brand", brand="Lidl"))
    assert "deck_url" not in d  # raw JSON: only the card can open it
    assert len(d["_ui"]["artifacts"]) == 2 and "slide-uri" in _summarize("content_presentation", d)
    assert asyncio.run(content_presentation(NEW_CH, audience="presa"))["status"] == "error"
