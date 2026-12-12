"""Local views estimate: per-creator history, honest about what it cannot estimate."""
from wbt_agent import exports, facts, forecast
from wbt_agent.market import MIN_BASELINE, get_market
from wbt_agent.tools.forecast_tools import forecast_campaign


def test_parse_content_counts_measurable_posts_only():
    assert forecast.parse_content("2 reels + 3 stories", "instagram") == ([(2, "reel")], ["3 stories"])
    assert forecast.parse_content("1 vlog și 2 shorts", "youtube") == ([(1, "long"), (2, "short")], [])
    assert forecast.parse_content("", "tiktok") == ([(1, "video")], [])


def test_forecast_estimates_from_the_creators_own_posts():
    f = forecast.forecast([{"talent": "Selly", "content": "2 shorts", "channel": "YouTube"}])
    (x,) = f["items"]
    assert x["talent_id"] == "talent:selly" and x["format"] == "short" and x["posts"] == 2
    assert x["p25"] <= x["estimate"] <= x["p75"] and x["estimate"] == x["per_post"]["estimate"] * 2
    assert x["n"] >= MIN_BASELINE
    views = sorted(p.views for p in get_market().creator_posts("talent:selly", "youtube") if p.format_class == "short")
    assert views[0] <= x["per_post"]["estimate"] <= views[-1]


def test_forecast_never_guesses():
    f = forecast.forecast([
        {"talent": "Selly", "content": "concert", "channel": "festival"},
        {"talent": "Nume Inexistent Xyz", "content": "1 reel", "channel": "Instagram"},
        {"talent": "Irina Rimes", "content": "3 stories", "channel": "Instagram"},
    ])
    assert f["items"] == [] and f["total"] is None
    assert [s["reason"][:12] for s in f["skipped"]] == ["canal fără v", "talentul nu ", "format fără "]


def test_evaluation_is_a_split_in_time():
    ev = forecast.evaluate()
    assert ev["n"] > 0 and 0 <= ev["in_range"] <= 1 and ev["median_abs_pct_error"] >= 0


def test_tool_stores_the_forecast_for_the_report(ctx):
    ctx.state["wbt"]["steps"]["campaign"]["data"] = {"campaign_name": "Vară", "deliverables": [
        {"talent": "Irina Rimes", "content": "2 reels", "channel": "Instagram"}]}
    res = forecast_campaign(tool_context=ctx)
    assert res["status"] == "success" and res["items"][0]["talent"] == "Irina Rimes"
    assert "nevăzute" in res["evaluation"]
    stored = ctx.state["wbt"]["steps"]["report"]["data"]["forecast"]
    assert stored["method_id"] == "local_median"
    f = facts.session_campaign(ctx.state["wbt"])
    assert any(s.get("kicker") == "ESTIMARE" for s in exports.deck_from_facts(f)["slides"])
    assert "Estimare înainte de lansare" in exports.html_from_facts(f)


def test_tool_without_deliverables_says_so(ctx):
    assert forecast_campaign(tool_context=ctx)["status"] == "error"
