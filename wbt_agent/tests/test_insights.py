"""Campaign effectiveness, agencies, discovery and feedback, on the real graph3 tables."""
from wbt_agent import facts, feedback
from wbt_agent.market import get_market
from wbt_agent.tools import insight_tools as it


def test_platform_names_are_folded():
    m = get_market()
    assert all(p.platform == p.platform.lower() for p in m.posts.values())
    assert not any(k[1] == "YouTube" for k in m.by_creator)


def test_award_year_periods_are_not_exact_and_get_no_inferred_posts():
    m = get_market()
    avon = m.campaign_id("MMB26-AVON-COLORUP")
    assert not m.period(avon)["exact"]
    assert m.inferred_posts(avon, ["brand:avon"]) == []
    assert m.period(m.campaign_id("MMB26-COKE-TOUR"))["exact"]


def test_baseline_leaves_out_every_post_of_the_campaign():
    f = facts.researched_campaign("MMB26-LIDL-COOK")
    # Lidl's channel has no posts outside the campaign: no normal level, so no lift is invented.
    assert f["content"]["n_with_views"] == 5
    assert all(p.get("lift") is None and "reper insuficient" in p["baseline_note"] for p in f["content"]["posts"])


def test_rules_and_programme_sizes_are_not_targets():
    k = facts.researched_campaign("MMB26-MAIB-VISA")["kpis"]
    assert not k["targets"] and len(k["rules"]) == 2  # 500 tickets offered, 250 per draw
    coke = facts.researched_campaign("MMB26-COKE-TOUR")["kpis"]
    assert any("Daily max" in r["kpi"] for r in coke["rules"])


def test_unverified_kpis_stay_out_of_the_figures():
    f = facts.researched_campaign("MMB26-WIZZ-AWAY")
    assert {u["confidence"] for u in f["kpis"]["unverified"]} == {"UNVERIFIED"}
    # The 4 million views copied from the unverified KPI into the post do not count as reach.
    assert f["content"]["reach_total"] is None
    assert any(p.get("unverified_views") for p in f["content"]["posts"])


def test_comparable_target_and_campaign_in_progress():
    f = facts.researched_campaign("MMB26-BRD-BEATAGORA")
    t = f["kpis"]["targets"][0]
    assert t["status"] == "comparabil" and t["ratio"] == 0.5 and t["in_progress"]
    assert f["verdict"]["status"] == "ok" and "în curs" in f["verdict"]["text"]


def test_verdict_is_locked_without_evidence():
    for key in ("MMB26-IQOS-ETU", "MMB26-COKE-TWIST"):
        v = facts.researched_campaign(key)["verdict"]
        assert v["status"] == facts.VERDICT_INSUFFICIENT and v["locked"]


def test_audience_reaction_needs_30_comments():
    assert facts.reaction_facts(["bravo"] * 29)["status"] == "date_insuficiente"
    r = facts.reaction_facts(["super"] * 30, classify=lambda xs: {"pozitiv": 30})
    assert r["status"] == "ok" and r["shares"]["pozitiv"] == 1.0


def test_campaign_effectiveness_tool_stores_facts(ctx):
    res = it.campaign_effectiveness("MMB26-AVON-COLORUP", tool_context=ctx)
    assert res["status"] == "success" and res["_ui"]["graph_focus"]["primary"] == ["campaign:color-up-your-summer-look"]
    assert ctx.state["wbt"]["steps"]["report"]["data"]["effectiveness"]["campaign_key"] == "MMB26-AVON-COLORUP"
    assert it.campaign_effectiveness("NU-EXISTA")["status"] == "not_found"


def test_agency_benchmark_covers_five_agencies():
    res = it.agency_benchmark()
    names = [a["agency"] for a in res["agencies"]]
    assert len(names) == 5 and "Influence Room (influenceroom.ro)" in names
    ir = next(a for a in res["agencies"] if a["agency_id"] == "agency:influence-room")
    assert "Nicole Cherry" in ir["shared_with_wbt"]  # Delia is a former WBT talent since the 13 Dec rebuild and ir["roster_low_confidence"] > 0
    assert res["wbt"]["roster"] > 100


def test_discovery_skips_current_wbt_and_labels_competitors():
    from wbt_agent.kg import get_kg

    kg = get_kg()
    res = it.discover_talents("Lidl", include_represented=True, k=20)
    assert res["candidates"]
    for c in res["candidates"]:
        assert c["talent_id"] not in kg.wbt_roster or c["status"]["kind"] != "wbt"
        assert c["status"]["kind"] != "wbt"
        st = get_market().agency_status(c["talent_id"])
        if st["current"]:
            assert c["status"]["kind"] == "competitor" and "fără agenție" not in c["status"]["text"]
    default = it.discover_talents("Lidl")
    assert all(c["status"]["kind"] in ("unrepresented", "former_wbt") for c in default["candidates"])


def test_audience_quality_is_a_signal_not_a_score():
    before = it.discover_talents("Lidl")["candidates"]
    q = it.audience_quality("Selly")
    assert q["status"] == "success" and {s["signal"] for s in q["signals"]} == {"engagement", "comentarii_generice"}
    after = it.discover_talents("Lidl")["candidates"]
    assert [c["score"] for c in before] == [c["score"] for c in after]


def test_feedback_quotes_must_be_in_the_source_and_confirmation_needs_a_later_turn():
    src = "Salut! Campania a mers foarte bine, mai ales episodul cu carbonara. Data viitoare vrem mai multe Shorts."
    fb = feedback.create_draft(source_text=src, source_kind="chat", source_ref=None, brand_id="brand:lidl", brand_name="Lidl",
                               campaign_id="campaign:let-us-cook", fields={"what_worked": "episodul cu carbonara", "rating": "9/10"},
                               quotes=["a mers foarte bine", "a fost cea mai bună campanie"], turn_id="turn-1")
    assert fb["quotes"] == ["a mers foarte bine"] and fb["dropped_quotes"] == 1
    assert fb["rating"] is None  # the brand gave no rating
    assert feedback.confirm(fb["id"], None, "turn-1")["status"] == "error"
    assert not feedback.confirmed(brand_ids=["brand:lidl"])
    assert feedback.confirm(fb["id"], {"requests": "mai multe Shorts"}, "turn-2")["status"] == "success"
    got = feedback.confirmed(campaign_id="campaign:let-us-cook")
    assert len(got) == 1 and got[0]["requests"] == "mai multe Shorts"
    assert "Salut" not in str(got[0])  # the source text itself is not stored
    assert facts.researched_campaign("MMB26-LIDL-COOK")["feedback"][0]["id"] == fb["id"]


def test_report_and_deck_read_the_same_facts(ctx):
    import json

    from wbt_agent import config, exports
    from wbt_agent.tools.report_tools import export_report

    res = export_report("MMB26-AVON-COLORUP", tool_context=ctx)
    assert res["status"] == "success" and [a["kind"] for a in res["_ui"]["artifacts"]] == ["pdf", "deck"]
    f = facts.researched_campaign("MMB26-AVON-COLORUP")
    html = (config.EXPORTS_DIR / res["pdf_url"].rsplit("/", 1)[1]).read_text(encoding="utf-8")
    deck = json.loads((config.EXPORTS_DIR / res["deck_url"].rsplit("/", 1)[1]).read_text(encoding="utf-8"))
    reach = exports.fmt_int(f["content"]["reach_total"])
    assert reach in html
    kpis = next(s for s in deck["slides"] if s["layout"] == "kpis")
    assert kpis["metrics"][0]["value"] == reach
    assert f["verdict"]["text"] in html.replace("&#x27;", "'")


def test_locked_verdict_in_every_format(ctx):
    from wbt_agent import exports

    f = facts.researched_campaign("MMB26-IQOS-ETU")
    assert "Dovezi insuficiente" in exports.html_from_facts(f)
    assert next(s for s in exports.deck_from_facts(f)["slides"] if s["layout"] == "statement")["kicker"] == "DOVEZI INSUFICIENTE"
