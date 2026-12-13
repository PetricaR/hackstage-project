"""Local views estimate: per-creator history, honest about what it cannot estimate."""
import importlib.util

import pytest

from services import paths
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


def test_backtest_never_sees_the_future():
    folds = forecast.backtest_folds()
    assert len(folds) == 3
    m = get_market()
    for f in folds:
        x = f["test"][0]
        before = [p for p in m.posts.values() if p.creator == x["_creator"] and p.platform == x["platform"] and p.views and not p.paid
                  and p.published and p.published.isoformat() < f["cut"] and (p.age_days() or 0) >= forecast.SETTLED_DAYS]
        assert MIN_BASELINE <= x["n_hist"] <= len(before)
        assert len(f["train"]) > len(f["test"])


def test_model_wins_only_when_clearly_better():
    pytest.importorskip("google.cloud.bigquery")
    spec = importlib.util.spec_from_file_location("cmp", paths.ROOT / "pipelines/forecast/compare_ai_predict.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    same = [(f"c{i % 5}", 10.0, 10.5, 10.5) for i in range(50)]
    better = [(f"c{i % 5}", 10.0, 10.5, 10.1) for i in range(50)]
    one_creator = [(f"c{i % 5}", 10.0, 10.5, 10.0 if i % 5 == 0 else 10.55) for i in range(50)]
    assert [mod.compare(x, 400)["winner"] for x in (same, better, one_creator)] == ["local", "model", "local"]


def test_extra_features_use_no_outcome_and_no_later_post(monkeypatch):
    np = pytest.importorskip("numpy")
    monkeypatch.syspath_prepend(str(paths.ROOT / "pipelines/forecast"))
    features = importlib.import_module("features")
    assert not set(features.TYPES) & {"views", "likes", "comments", "shares", "saves", "engagement_rate", "followers"}
    assert features.place("Milan, Italy")[0] == "IT" and features.place("mascara L’Oréal Paris") is None
    # The same fold, with the outcome of every test post changed: no feature may move.
    fold = forecast.backtest_folds()[0]
    fold = {**fold, "train": fold["train"][-300:], "test": fold["test"][:20]}
    rng = np.random.default_rng(0)
    vec = {x["_id"]: rng.normal(size=32) for s in ("train", "test") for x in fold[s]}
    changed = {**fold, "test": [{**x, "label": x["label"] + 5} for x in fold["test"]]}
    a, b = (features.enrich(f, vec)["test"] for f in (fold, changed))
    assert all(x[c] == y[c] for x, y in zip(a, b, strict=True) for c in features.TYPES)
