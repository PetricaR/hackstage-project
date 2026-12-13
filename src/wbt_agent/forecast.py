"""Views estimate for planned deliverables, before launch, from each creator's own history.

The local method, which runs without BigQuery: a post's estimate is the median views of the creator's unpaid
posts on that platform and format, with P25–P75 as the range. A BigQuery ML model (AI.PREDICT) may replace it
only when it beats this method on the same held-out posts. pipelines/forecast/compare_ai_predict.py runs that
test on `backtest_folds()`; on 2026-12-13 the model did not win, so the local method is the one in use.

Views grow after publication, so history uses only posts read at least SETTLED_DAYS after they went out, when
there are enough of them. Nothing here calls a model or the network.
"""
from __future__ import annotations

import json
import math
import re
import statistics
from datetime import UTC, date, datetime
from functools import lru_cache
from itertools import pairwise
from typing import Any

from services import paths
from wbt_agent.kg import get_kg
from wbt_agent.market import MIN_BASELINE, Market, Post, get_market, platform

SETTLED_DAYS = 30
FOLDS = (0.55, 0.70, 0.85, 1.0)
COMPARISON = paths.DATA / "forecast" / "model_comparison.json"
METHOD = ("Mediana vizualizărilor din postările neplătite ale creatorului, pe aceeași platformă și același format "
          f"(intervalul: P25–P75), doar postări citite la cel puțin {SETTLED_DAYS} de zile de la publicare când sunt "
          f"cel puțin {MIN_BASELINE}. Estimarea e pentru o postare; totalul livrabilului = estimarea × numărul de postări.")

PLATFORMS = {"instagram": "instagram", "insta": "instagram", "ig": "instagram", "tiktok": "tiktok", "tik tok": "tiktok",
             "youtube": "youtube", "yt": "youtube", "facebook": "facebook", "fb": "facebook"}
# Words for a post, the format class they are measured as on each platform; None = no views in the data.
FORMATS = [
    (r"reel|reels|clip", {"instagram": "reel", "facebook": "reel"}),
    (r"short|shorts", {"youtube": "short"}),
    (r"vlog|video lung|long|integrare|integration", {"youtube": "long"}),
    (r"tiktok|tiktok-uri|video|videoclip|clipuri", {"tiktok": "video", "youtube": "long", "instagram": "reel"}),
    (r"postare|postări|post|posts|carusel|carousel|foto|photo", {"instagram": "static", "tiktok": "static"}),
    (r"story|stories|storyuri", {}),
]


def _platform_of(channel: str | None) -> str | None:
    c = (channel or "").lower()
    return next((p for k, p in PLATFORMS.items() if re.search(rf"\b{re.escape(k)}\b", c)), None)


def parse_content(content: str | None, plat: str) -> tuple[list[tuple[int, str]], list[str]]:
    """'2 reels + 3 stories' → ([(2, 'reel')], ['3 stories']): measurable posts per format, and the rest."""
    measured: list[tuple[int, str]] = []
    skipped: list[str] = []
    parts = [p.strip() for p in re.split(r"\+|,|;| și | si | and ", content or "") if p.strip()]
    for part in parts or [""]:
        low = part.lower()
        m = re.search(r"(\d+)", low)
        n = int(m.group(1)) if m else 1
        fmt = None
        known = False
        for pat, by_plat in FORMATS:
            if re.search(rf"\b(?:{pat})\b", low):
                known, fmt = True, by_plat.get(plat)
                break
        if fmt:
            measured.append((n, fmt))
        elif known or part:
            skipped.append(part)
    if not measured and not skipped:
        default = {"instagram": "reel", "tiktok": "video", "youtube": "long"}.get(plat)
        if default:
            measured.append((1, default))
    return measured, skipped


def _history(m: Market, creator: str, plat: str, fmt: str, before=None) -> tuple[list[Post], dict[str, Any]]:
    posts = [p for p in m.creator_posts(creator, plat) if before is None or (p.published and p.published < before)]
    same = [p for p in posts if p.format_class == fmt]
    use, same_format = (same, True) if len(same) >= MIN_BASELINE else (posts, False)
    settled = [p for p in use if (p.age_days() or 0) >= SETTLED_DAYS]
    if len(settled) >= MIN_BASELINE:
        use, all_settled = settled, True
    else:
        all_settled = False
    return use, {"same_format": same_format, "settled": all_settled}


def _range(vals: list[int]) -> dict[str, float]:
    vals = sorted(vals)
    if len(vals) >= 4:
        q = statistics.quantiles(vals, n=4)
        return {"p25": q[0], "estimate": statistics.median(vals), "p75": q[2]}
    return {"p25": vals[0], "estimate": statistics.median(vals), "p75": vals[-1]}


def estimate_post(m: Market, creator: str, plat: str, fmt: str) -> dict[str, Any]:
    use, how = _history(m, creator, plat, fmt)
    vals = [p.views for p in use if p.views is not None]
    if len(vals) < MIN_BASELINE:
        return {"n": len(vals), "enough": False, **how}
    return {"n": len(vals), "enough": True, **how, **{k: round(v) for k, v in _range(vals).items()}}


def forecast(deliverables: list[dict[str, Any]], m: Market | None = None) -> dict[str, Any]:
    """Estimate per deliverable. A deliverable without a social platform, a talent in the graph or enough
    history is listed with the reason, never with a guessed figure."""
    m = m or get_market()
    kg = get_kg()
    items, skipped = [], []
    for d in deliverables:
        talent, content, channel = d.get("talent"), d.get("content"), d.get("channel")
        plat = _platform_of(channel) or _platform_of(content)
        tid = kg.resolve(talent, "talent") if talent else None
        if not plat:
            skipped.append({"talent": talent, "content": content, "reason": "canal fără vizualizări în date (nu e o rețea socială)"})
            continue
        if not tid:
            skipped.append({"talent": talent, "content": content, "reason": "talentul nu e în graf"})
            continue
        measured, rest = parse_content(content, plat)
        for part in rest:
            skipped.append({"talent": kg.name(tid), "content": part, "reason": "format fără vizualizări în date (ex. stories)"})
        for n, fmt in measured:
            e = estimate_post(m, tid, plat, fmt)
            if not e["enough"]:
                skipped.append({"talent": kg.name(tid), "content": f"{n} × {fmt} {plat}",
                                "reason": f"istoric insuficient ({e['n']} postări; minimum {MIN_BASELINE})"})
                continue
            items.append({"talent": kg.name(tid), "talent_id": tid, "platform": plat, "format": fmt, "posts": n,
                          "per_post": {k: e[k] for k in ("p25", "estimate", "p75")},
                          "p25": e["p25"] * n, "estimate": e["estimate"] * n, "p75": e["p75"] * n,
                          "n": e["n"], "same_format": e["same_format"], "settled": e["settled"]})
    total = {k: sum(x[k] for x in items) for k in ("p25", "estimate", "p75")} if items else None
    return {"method": METHOD, "method_id": "local_median", "items": items, "skipped": skipped, "total": total,
            "evaluation": evaluate(), "model_comparison": model_comparison(), "as_of": datetime.now(UTC).date().isoformat()}


def _features(p: Post, hist: list[Post]) -> dict[str, Any] | None:
    """What was known about a post before it went out, in logs: the creator's history up to then."""
    same = [h for h in hist if h.format_class == p.format_class]
    use = same if len(same) >= MIN_BASELINE else hist
    if len(use) < MIN_BASELINE:
        return None
    r = _range([h.views for h in use])
    recent = sorted(hist, key=lambda h: h.published)[-5:]
    return {"platform": p.platform, "format": p.format_class, "log_median": math.log(r["estimate"]),
            "iqr": math.log(r["p75"]) - math.log(r["p25"]), "n_hist": len(use),
            "log_recent": statistics.median(math.log(h.views) for h in recent),
            "month": p.published.month, "age_days": p.age_days(), "label": math.log(p.views),
            "_id": p.id, "_date": p.published.isoformat(), "_weekday": p.published.weekday(),
            "_gap": (p.published - recent[-1].published).days, "_creator": p.creator, "_p25": r["p25"], "_p75": r["p75"]}


@lru_cache(maxsize=1)
def backtest_folds() -> list[dict[str, Any]]:
    """Three splits in time over the settled, unpaid posts of every creator with enough history. Test posts
    come after the cut and see only the history from before it, as when a campaign is planned."""
    by: dict[tuple[str, str], list[Post]] = {}
    for p in get_market().posts.values():
        if (p.creator or "").startswith("talent:") and p.views and not p.paid and p.published and (p.age_days() or 0) >= SETTLED_DAYS:
            by.setdefault((p.creator, p.platform), []).append(p)
    rows = []
    for ps in by.values():
        for p in ps:
            f = _features(p, [h for h in ps if h.published < p.published])
            if f:
                rows.append((p, ps, f))
    rows.sort(key=lambda r: (r[0].published, r[0].id))
    folds = []
    for a, b in pairwise(FOLDS):
        if not rows:
            break
        cut = rows[int(len(rows) * a)][0].published
        end = rows[int(len(rows) * b)][0].published if b < 1 else date.max
        test = [f for p, ps, _ in rows if cut <= p.published < end
                and (f := _features(p, [h for h in ps if h.published < cut]))]
        folds.append({"cut": cut.isoformat(), "train": [f for p, _, f in rows if p.published < cut], "test": test})
    return folds


@lru_cache(maxsize=1)
def evaluate() -> dict[str, Any]:
    """How the local method does on posts it has not seen (see backtest_folds)."""
    test = [x for f in backtest_folds() for x in f["test"]]
    if not test:
        return {"n": 0}
    return {"n": len(test), "creators": len({x["_creator"] for x in test}),
            "in_range": round(sum(x["_p25"] <= math.exp(x["label"]) <= x["_p75"] for x in test) / len(test), 3),
            "median_abs_pct_error": round(statistics.median(abs(math.exp(x["log_median"] - x["label"]) - 1) for x in test), 3),
            "how": "trei împărțiri în timp: postările de după o dată, prezise doar din istoricul de dinainte"}


def model_comparison() -> dict[str, Any] | None:
    """The last AI.PREDICT vs local comparison (pipelines/forecast/compare_ai_predict.py), if it was run."""
    try:
        return json.loads(COMPARISON.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def platform_name(p: str) -> str:
    return {"instagram": "Instagram", "tiktok": "TikTok", "youtube": "YouTube", "facebook": "Facebook"}.get(platform(p), p)
