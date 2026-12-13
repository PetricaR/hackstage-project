"""Workflow tools: state writes, UI side channel, brief rules (Gemini mocked)."""
from wbt_agent.tools import brief as brief_tools
from wbt_agent.tools import graph_tools, plan_tools
from wbt_agent.workflow import after_tool, drain_ui


def test_extract_brief_keeps_unknowns_as_questions(ctx, monkeypatch):
    def fake_generate(system, prompt, schema=None):
        assert "Nu inventezi" in system
        return schema(brand="Coca-Cola", target_audience="18–30", budget=None, period=None,
                      open_questions=["Care e bugetul?", "Care e perioada?"])

    monkeypatch.setattr(brief_tools, "_generate", fake_generate)
    res = brief_tools.extract_brief("Coca-Cola, campanie pentru 18–30", tool_context=ctx)
    assert res["step_status"] == "needs_input"
    assert res["extraction"]["budget"] is None
    assert res["extraction"]["brand_id"] == "brand:coca-cola"
    assert res["extraction"]["subcategory"] == "soft drinks"  # filled from the graph, not guessed
    st = ctx.state["wbt"]["steps"]["brief"]
    assert st["status"] == "needs_input" and len(st["open_questions"]) == 2
    assert ctx.state["wbt"]["brand_id"] == "brand:coca-cola"

    res = brief_tools.update_brief({"budget": "120.000 €", "period": "iunie–august 2027"}, remaining_questions=[], tool_context=ctx)
    assert res["step_status"] == "done"
    assert ctx.state["wbt"]["steps"]["brief"]["data"]["extraction"]["budget"] == "120.000 €"


def test_ui_payload_is_stripped_before_the_model(ctx):
    res = graph_tools.match_talents(brand="Coca-Cola", tool_context=ctx)
    assert "_ui" in res

    class T:
        name = "match_talents"

    out = after_tool(T(), {}, ctx, res)
    assert "_ui" not in out
    items = drain_ui("sess-test", "fc-1")
    assert items and items[0]["ui"]["talents"] and items[0]["ui"]["graph_focus"]["mode"] == "talents"
    assert items[0]["workflow"]["steps"]["talents"]["status"] == "done"


def test_conflicts_reach_the_graph_focus(ctx):
    res = graph_tools.match_talents(brand="Coca-Cola", tool_context=ctx)
    preds = {e["pred"] for e in res["_ui"]["graph_focus"]["conflicts"]}
    assert "CONFLICT" in preds and "HISTORY" in preds


def test_existing_campaign_report_reads_research(ctx):
    res = plan_tools.campaign_report("MMB26-COKE-TOUR", tool_context=ctx)
    assert res["kind"] == "existing" and res["kpis"]
    assert "Selly" in res["graph"]["talents"]


def test_planned_campaign_report_and_export(ctx):
    plan_tools.save_campaign_plan(
        campaign_name="Vara Coca-Cola",
        kpis=[plan_tools.Kpi(name="Reach", target=None, source="Meta")],
        deliverables=[plan_tools.Deliverable(talent="Selly", content="2 reels", channel="Instagram")],
        content_types=["reels"],
        calendar=[plan_tools.RoadmapItem(period="iunie 2027", focus="teasing")],
        tool_context=ctx,
    )
    rep = plan_tools.campaign_report(tool_context=ctx)
    assert rep["kind"] == "planned" and rep["tracking"][0]["actual"] is None
    plan_tools.log_result("Reach", "1,2 mil.", "Meta Insights", tool_context=ctx)
    assert ctx.state["wbt"]["steps"]["report"]["status"] == "done"
    exp = plan_tools.export_deliverable(tool_context=ctx)
    assert exp["url"].startswith("/api/exports/")
    md = plan_tools.render_markdown(ctx.state["wbt"])
    assert "| Reach | de stabilit | 1,2 mil. |" in md


def test_graph_steps_say_what_they_found_at_each_node(ctx):
    steps = [
        graph_tools.audit_brand("Coca-Cola"),
        graph_tools.build_influence_map("Coca-Cola"),
        graph_tools.build_influence_map(category="Finance"),
        graph_tools.match_talents("Coca-Cola"),
        graph_tools.check_exclusivity(["Selly", "INNA"], "Coca-Cola"),
        graph_tools.talent_profile("INNA"),
        graph_tools.set_shortlist(["Selly", "INNA"], tool_context=ctx),
        plan_tools.campaign_report("MMB26-COKE-TOUR"),
    ]
    for res in steps:
        f = res["_ui"]["graph_focus"]
        assert f["stops"] and set(f["stops"]) <= set(f["notes"]) and set(f["stops"]) <= set(f["nodes"])
        for note in f["notes"].values():
            assert note["name"] and all(isinstance(x, str) for x in note["found"])


def test_match_notes_explain_proposals_and_exclusions():
    res = graph_tools.match_talents("Coca-Cola")
    notes = res["_ui"]["graph_focus"]["notes"]
    assert notes[res["talents"][0]["talent_id"]]["insight"].startswith("Propus pe locul 1")
    out = res["excluded_conflicts"][0]
    assert notes[out["talent_id"]]["insight"] == "Exclus: conflict cu " + ", ".join(c["brand"] for c in out["conflicts"])


def test_unverified_exclusivity_and_wbt_client_reach_the_notes_and_the_trace():
    from wbt_agent.app import _summarize

    res = graph_tools.check_exclusivity(["Irina Rimes", "INNA", "The Motans"], "OPPO")
    notes = res["_ui"]["graph_focus"]["notes"]
    assert notes["talent:irina-rimes"]["insight"].startswith("Neverificat")
    assert "1 de verificat" in notes["brand:oppo"]["insight"]
    assert "1 neverificate" in _summarize("check_exclusivity", res)
    audit = graph_tools.audit_brand("OPPO")
    assert audit["_ui"]["graph_focus"]["notes"]["brand:oppo"]["found"][0] == "Apare drept client WBT (sursă din 2026-07-18)"
    assert _summarize("audit_brand", audit).startswith("client WBT")
