"""Views estimate for planned deliverables, before launch, from each creator's own history.

The local method, which runs without BigQuery: a post's estimate is the median views of the creator's unpaid
posts on that platform and format, with P25–P75 as the range. A BigQuery ML model (AI.PREDICT) may replace it
only when it beats this method on the same held-out posts (bq_ml.py); `evaluate()` is that yardstick.

Views grow after publication, so history uses only posts read at least SETTLED_DAYS after they went out, when
there are enough of them. Nothing here calls a model or the network.
"""
from __future__ import annotations

import re
import statistics
from datetime import UTC, datetime
from functools import lru_cache
from typing import Any

from wbt_agent.kg import get_kg
from wbt_agent.market import MIN_BASELINE, Market, Post, get_market, platform

SETTLED_DAYS = 30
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
            "evaluation": evaluate(), "as_of": datetime.now(UTC).date().isoformat()}


@lru_cache(maxsize=1)
def evaluate() -> dict[str, Any]:
    """How the local method did on posts it had not seen: for every creator and platform, the latest post read
    at least SETTLED_DAYS after it went out is predicted from the posts before it (a split in time)."""
    m = get_market()
    hits = 0
    errors: list[float] = []
    for (creator, plat), pids in m.by_creator.items():
        if not creator.startswith("talent:"):
            continue
        dated = sorted((p for p in m.creator_posts(creator, plat) if p.published and (p.age_days() or 0) >= SETTLED_DAYS),
                       key=lambda p: p.published)
        if len(dated) <= MIN_BASELINE:
            continue
        test = dated[-1]
        use, _ = _history(m, creator, plat, test.format_class, before=test.published)
        vals = [p.views for p in use if p.views is not None]
        if len(vals) < MIN_BASELINE or not test.views:
            continue
        r = _range(vals)
        hits += r["p25"] <= test.views <= r["p75"]
        errors.append(abs(r["estimate"] - test.views) / test.views)
    if not errors:
        return {"n": 0}
    return {"n": len(errors), "in_range": round(hits / len(errors), 3), "median_abs_pct_error": round(statistics.median(errors), 3),
            "how": "ultima postare a fiecărui creator, prezisă din postările de dinainte"}


def platform_name(p: str) -> str:
    return {"instagram": "Instagram", "tiktok": "TikTok", "youtube": "YouTube", "facebook": "Facebook"}.get(platform(p), p)
