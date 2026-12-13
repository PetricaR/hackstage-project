"""Audience reaction from YouTube comments: only counts reach the facts, templates are dropped, 30 clear comments minimum."""
import importlib.util
import json

from services import paths
from wbt_agent import config, dossier, exports, facts

_spec = importlib.util.spec_from_file_location("campaign_reaction", paths.ROOT / "pipelines/youtube/campaign_reaction.py")
cr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cr)

STOCK = "vreau si eu sa castig premiul la concursul lidl pentru familia mea"


def _write(tmp_path, monkeypatch, key, data):
    d = tmp_path / key / "data"
    d.mkdir(parents=True)
    (d / "reaction.json").write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(config, "CAMPAIGNS_DIR", tmp_path)


def test_templates_shared_by_many_people_are_found():
    comments = [(f"u{i}", STOCK) for i in range(8)] + [(f"v{i}", f"ce piesa buna {i}") for i in range(12)]
    assert cr.templated(comments) == set(range(8))


def test_a_few_similar_comments_are_not_templates():
    comments = [(f"u{i}", STOCK) for i in range(3)] + [(f"v{i}", f"ce piesa buna asta {i}") for i in range(30)]
    assert cr.templated(comments) == set()  # under 20% of the campaign: real people can repeat a phrase


def test_usable_keeps_one_comment_per_person_and_no_authors():
    videos = [{"title": "T", "texts": [("a", "super"), ("a", "din nou eu"), ("b", "frumos")]}]
    rows, dropped = cr.usable(videos)
    assert [r["text"] for r in rows] == ["super", "frumos"]
    assert dropped["same_person"] == 1
    assert all("author" not in r for r in rows)


def test_summary_needs_30_clear_comments():
    rows = [{"id": i, "title": "T", "text": "x"} for i in range(35)]
    labels = [{"id": i, "sentiment": "neclar" if i < 6 else "pozitiv", "subject": "altceva"} for i in range(35)]
    out = cr.summary([], rows, labels, {"template": 0})
    assert out["status"] == "date_insuficiente" and out["n_comments"] == 29 and "shares" not in out
    labels = [{"id": i, "sentiment": "pozitiv" if i % 2 else "negativ", "subject": "brand sau campanie"} for i in range(35)]
    out = cr.summary([], rows, labels, {"template": 0})
    assert out["status"] == "ok" and out["by_subject"]["brand sau campanie"] == {"negativ": 18, "pozitiv": 17}


def test_reaction_file_reaches_facts_and_keeps_the_gate(tmp_path, monkeypatch):
    _write(tmp_path, monkeypatch, "K", {"status": "ok", "n_comments": 12, "shares": {"pozitiv": 1.0}, "text": "nu trebuie copiat"})
    r = facts.campaign_reaction("K")
    assert r["status"] == "date_insuficiente" and "text" not in r
    assert facts.campaign_reaction("ALTA") is None


def test_reaction_wording_is_shared_by_pdf_deck_and_dossier(tmp_path, monkeypatch):
    _write(tmp_path, monkeypatch, "K", {"status": "ok", "n_comments": 40, "unclear": 4, "shares": {"pozitiv": 0.625, "neutru": 0.15, "negativ": 0.225},
                                        "by_subject": {"brand sau campanie": {"pozitiv": 7, "negativ": 4, "neutru": 1}},
                                        "dropped": {"template": 113, "same_person": 4}, "method": "AI.CLASSIFY", "as_of": "2026-12-13"})
    rs = exports.reaction_summary(facts.campaign_reaction("K"))
    assert rs["headline"] == "40 comentarii YouTube: 62% pozitive, 15% neutre, 22% negative."
    assert any("113 comentarii scrise după șablon" in x for x in rs["notes"])
    assert rs["notes"][-1].startswith("reacția din comentarii nu e o dovadă")
    f = {"kind": "researched", "name": "Test", "brands": [], "verdict": {"text": "v"}, "content": {}, "reaction": facts.campaign_reaction("K")}
    assert rs["headline"] in exports.html_from_facts(f)
    slide = next(s for s in exports.deck_from_facts(f)["slides"] if s["title"] == "Reacția publicului")
    assert slide["chart"]["categories"] == ["Despre brand sau campanie"]
    assert slide["chart"]["series"][0]["values"] == [7]


def test_real_lidl_cook_reaction_is_in_its_dossier():
    if not (config.CAMPAIGNS_DIR / "MMB26-LIDL-COOK" / "data" / "reaction.json").exists():
        return
    d = dossier.campaign_dossier("MMB26-LIDL-COOK")
    eff = next(c for c in d["chapters"] if c["id"] == "eficienta")["markdown"]
    assert "#### Reacția publicului" in eff and "după șablon" in eff
