"""One facts ledger per campaign: every number the chat, the PDF, the slides and the dossier show.

Adapted from stage-proof (backend/stageproof/report/facts.py): every view reads this dictionary, so a
figure cannot differ between them. The verdict is locked the same way stage-proof's governance gates lock
an ROI claim: without a performance target or posts with figures, the facts say "insufficient evidence"
and no format may print a conclusion.

Two kinds of campaign:
- researched: data/campaigns/<KEY> (Deep Research tables) + the graph3 tables;
- planned in the session: the campaign step's KPIs and the actuals logged with log_result.
"""
from __future__ import annotations

import csv
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable

from wbt_agent import config
from wbt_agent.kg import get_kg
from wbt_agent.market import MIN_BASELINE, Market, get_market, median

UNKNOWN = {"", "unknown", "n/a", "none", "null"}
MIN_COMMENTS = 30  # below this, audience reaction is "date insuficiente"
# A TARGET row that is a rule or the size of a programme, not a result to reach.
RULE_WORDS = ("max", "per user", "per draw", "offered", "selected", "per year", "daily")

VERDICT_INSUFFICIENT = "dovezi_insuficiente"


def _num(v: Any) -> float | None:
    """'1.279.091', '1,2 mil.', '23000000', '25 000' -> float. None for text."""
    if v is None:
        return None
    s = str(v).strip().lower().replace(" ", " ")
    m = re.match(r"^([0-9][0-9 .,]*)\s*(mil\.?|milioane|million|m|k|mii)?\b", s)
    if not m:
        return None
    raw, mult = m.group(1).strip(), m.group(2)
    if re.fullmatch(r"\d{1,3}([ .]\d{3})+", raw):  # thousands separators
        x = float(re.sub(r"[ .]", "", raw))
    elif re.fullmatch(r"\d{1,3}(,\d{3})+", raw):
        x = float(raw.replace(",", ""))
    else:
        x = float(raw.replace(" ", "").replace(",", "."))
    if mult in ("mil", "mil.", "milioane", "million", "m"):
        x *= 1_000_000
    elif mult in ("k", "mii"):
        x *= 1_000
    return x


def _unit(u: str | None) -> str:
    """'views (more than)' -> 'views'."""
    w = re.findall(r"[a-zăâîșțA-Z/]+", (u or "").lower())
    return w[0] if w else ""


def _last_year(period: str | None) -> int | None:
    ys = re.findall(r"(?:19|20)\d{2}", period or "")
    return int(ys[-1]) if ys else None


def _read(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _clean(v: str | None) -> str | None:
    return None if v is None or v.strip().lower() in UNKNOWN else v.strip()


# ── KPIs ────────────────────────────────────────────────────────────────────


def kpi_facts(rows: list[dict[str, str]]) -> dict[str, Any]:
    """Split the researched KPIs: comparable target/actual pairs, rules, results, and what cannot be used."""
    usable, unverified = [], []
    for r in rows:
        conf = (r.get("confidence") or "").upper()
        item = {"kpi": r.get("kpi"), "value": _clean(r.get("value")), "unit": _clean(r.get("unit")), "period": _clean(r.get("measurement_period")),
                "kind": (r.get("data_classification") or "").upper(), "confidence": conf, "source": _clean(r.get("source_url"))}
        if conf in ("UNVERIFIED", "UNKNOWN") or item["value"] is None:
            unverified.append(item)
        else:
            usable.append(item)
    actuals = [k for k in usable if k["kind"] == "ACTUAL"]
    baselines = [k for k in usable if k["kind"] == "BASELINE"]
    targets, rules = [], []
    for t in (k for k in usable if k["kind"] == "TARGET"):
        name = (t["kpi"] or "").lower()
        same_unit = [a for a in actuals if _unit(a["unit"]) and _unit(a["unit"]) == _unit(t["unit"])]
        if any(w in name for w in RULE_WORDS) and not same_unit:
            rules.append({**t, "why": "regulă sau mărime de program, nu un rezultat de atins"})
            continue
        pair: dict[str, Any] = {**t, "actuals": same_unit, "status": None, "ratio": None}
        tv = _num(t["value"])
        if not same_unit:
            pair["status"] = "fara_realizat"
        elif len(same_unit) == 1 and tv:
            av = _num(same_unit[0]["value"])
            pair["ratio"] = round(av / tv, 3) if av is not None else None
            pair["status"] = "comparabil" if pair["ratio"] is not None else "fara_realizat"
            ty, ay = _last_year(t["period"]), _last_year(same_unit[0]["period"])
            pair["in_progress"] = bool(ty and ay and ty > ay)  # target runs to 2028, result measured to 2026
        else:
            # Several partial measurements (one per video or channel): their sum is not the campaign total.
            pair["status"] = "partial"
            pair["measured_max"] = max((_num(a["value"]) or 0) for a in same_unit)
        targets.append(pair)
    return {"targets": targets, "rules": rules, "actuals": actuals, "baselines": baselines, "unverified": unverified}


# ── content ────────────────────────────────────────────────────────────────


def content_facts(m: Market, campaign_id: str, brand_ids: list[str], unverified_values: set[float] = frozenset()) -> dict[str, Any]:
    """Posts of the campaign against each creator's normal. A post whose views equal an UNVERIFIED KPI is the same
    unverified figure copied into the post, so it is marked and left out of reach and lift."""
    confirmed = m.posts_of_campaign(campaign_id)
    inferred = m.inferred_posts(campaign_id, brand_ids)
    exclude = {p.id for p in confirmed} | {p.id for p in inferred}
    items, lifts, reach = [], [], {}
    for p, how in [*((p, "confirmat") for p in confirmed), *((p, "dedus") for p in inferred)]:
        it: dict[str, Any] = {"post_id": p.id, "url": p.url, "platform": p.platform, "creator": p.creator, "format": p.format_class,
                              "published": p.published.isoformat() if p.published else None, "paid": p.paid, "views": p.views,
                              "engagement_rate": p.engagement_rate, "comments": p.comments, "link": how,
                              "age_days": p.age_days(), "checked_at": p.checked_at.isoformat() if p.checked_at else None}
        if p.views is not None and float(p.views) in unverified_values:
            it["unverified_views"] = True
            items.append(it)
            continue
        if p.views is not None and p.creator:
            b = m.creator_baseline(p.creator, p.platform, exclude=exclude, format_class=p.format_class, near=p.published)
            it["baseline_median"], it["baseline_n"], it["baseline_same_format"] = b["median"], b["n"], b["same_format"]
            if b["enough"] and b["median"]:
                it["lift"] = round(p.views / b["median"], 2)
                if how == "confirmat":
                    lifts.append(it["lift"])
            else:
                it["lift"] = None
                it["baseline_note"] = f"reper insuficient: {b['n']} postări ale creatorului în afara campaniei, la cel mult 2 ani de ea (minimum {MIN_BASELINE})"
        if p.views is not None and how == "confirmat":
            reach[p.platform] = reach.get(p.platform, 0) + p.views
        items.append(it)
    with_views = [i for i in items if i["views"] is not None and i["link"] == "confirmat" and not i.get("unverified_views")]
    return {
        "posts": items,
        "n_confirmed": len(confirmed),
        "n_inferred": len(inferred),
        "n_with_views": len(with_views),
        "n_with_engagement": sum(1 for i in items if i["engagement_rate"] is not None and i["link"] == "confirmat"),
        "n_with_baseline": len(lifts),
        "median_lift": round(median(lifts), 2) if lifts else None,
        "reach_by_platform": reach,
        "reach_total": sum(reach.values()) if reach else None,
        "period": m.period(campaign_id),
    }


# ── audience reaction ──────────────────────────────────────────────────────

Classifier = Callable[[list[str]], dict[str, int] | None]


def reaction_facts(comments: list[str], classify: Classifier | None = None) -> dict[str, Any]:
    if len(comments) < MIN_COMMENTS:
        return {"status": "date_insuficiente", "n_comments": len(comments), "min": MIN_COMMENTS}
    counts = classify(comments) if classify else None
    if not counts:
        return {"status": "neclasificat", "n_comments": len(comments)}
    total = sum(counts.values()) or 1
    return {"status": "ok", "n_comments": len(comments), "counts": counts, "shares": {k: round(v / total, 3) for k, v in counts.items()}}


REACTION_KEYS = ("status", "n_comments", "min", "unclear", "counts", "shares", "by_subject", "dropped", "videos", "unavailable", "method", "as_of")


def campaign_reaction(key: str) -> dict[str, Any] | None:
    """Counts written by pipelines/youtube/campaign_reaction.py; only aggregates, never comment texts or authors."""
    path = config.CAMPAIGNS_DIR / key / "data" / "reaction.json"
    if not path.exists():
        return None
    try:
        r = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    out = {k: r[k] for k in REACTION_KEYS if k in r}  # n_comments counts clear comments only ("neclar" is in unclear)
    if out.get("status") == "ok" and int(out.get("n_comments") or 0) < MIN_COMMENTS:
        out["status"] = "date_insuficiente"  # the gate holds even if the file was written with a lower minimum
    out.setdefault("min", MIN_COMMENTS)
    out["source"] = "YouTube"
    return out


def campaign_comments(key: str) -> list[str]:
    """Comment texts on the campaign's own posts (services/youtube_comments.py writes them); no author names."""
    return [r["text"] for r in _read(config.CAMPAIGNS_DIR / key / "data" / "comments.csv") if r.get("text")]


# ── verdict ────────────────────────────────────────────────────────────────


def verdict(kpis: dict[str, Any], content: dict[str, Any]) -> dict[str, Any]:
    """Locked unless there is evidence: a comparable target, or posts measured against the creator's normal."""
    comparable = [t for t in kpis["targets"] if t["status"] == "comparabil"]
    lift = content.get("median_lift")
    gates = {
        "tinta_comparabila": bool(comparable),
        "continut_cu_reper": bool(content.get("n_with_baseline")),
    }
    if not any(gates.values()):
        missing = []
        if not kpis["targets"]:
            missing.append("nicio țintă de performanță în cercetare")
        elif not comparable:
            missing.append("țintele nu au un realizat comparabil")
        if not content.get("n_with_views"):
            missing.append("nicio postare a campaniei cu vizualizări")
        elif not content.get("n_with_baseline"):
            missing.append("postările nu au un reper al creatorului (minimum 5 postări în afara campaniei)")
        return {"status": VERDICT_INSUFFICIENT, "locked": True, "gates": gates, "why": missing,
                "text": "Dovezi insuficiente pentru o concluzie despre eficiență: " + "; ".join(missing) + "."}
    parts = []
    for t in comparable:
        a = t["actuals"][0]
        parts.append(f"{t['kpi']}: {a['value']} din {t['value']} {t['unit'] or ''} ({t['ratio'] * 100:.0f}%"
                     + (f"; ținta e până în {_last_year(t['period'])}, realizatul măsurat până în {_last_year(a['period'])}, deci campania e în curs" if t.get("in_progress") else "")
                     + ")")
    if lift is not None:
        level = "peste" if lift >= 1.2 else "sub" if lift < 0.8 else "în linie cu"
        parts.append(f"conținutul a avut {lift:.2f}× vizualizările obișnuite ale creatorilor ({content['n_with_baseline']} postări), adică {level} normal")
    return {"status": "ok", "locked": False, "gates": gates, "text": "; ".join(parts) + "."}


# ── the ledger ─────────────────────────────────────────────────────────────


def _feedback(brand_ids: list[str], campaign_id: str | None) -> list[dict[str, Any]]:
    try:
        from wbt_agent import feedback
    except ImportError:  # pragma: no cover
        return []
    return feedback.confirmed(brand_ids=brand_ids, campaign_id=campaign_id)


def researched_campaign(campaign: str, *, classify: Classifier | None = None) -> dict[str, Any] | None:
    """The facts of a researched campaign, by key (MMB26-LIDL-COOK), graph id or name. None if unknown."""
    kg, m = get_kg(), get_market()
    cid = m.campaign_id(campaign) or (kg.resolve(campaign, "campaign") if campaign else None)
    if not cid or cid not in m.campaigns:
        return None
    c = m.campaigns[cid]
    key = c.get("campaign_key") or None
    d = config.CAMPAIGNS_DIR / key if key else None
    data = d / "data" if d and d.is_dir() else None
    brand_ids = [e["o"] for e in kg.out.get(cid, []) if e["pred"] == "FOR_BRAND"]
    kpis = kpi_facts(_read(data / "kpis.csv")) if data else kpi_facts([])
    unverified_values = {v for k in kpis["unverified"] if (v := _num(k["value"])) is not None}
    content = content_facts(m, cid, brand_ids, unverified_values)
    awards = [{k: _clean(r.get(k)) for k in ("award_show", "year", "category", "result", "level", "source_url")} for r in _read(data / "awards.csv")] if data else []
    gaps = [{k: _clean(r.get(k)) for k in ("gap", "why_it_matters", "suggested_source")} for r in _read(data / "gaps.csv")] if data else []
    report_md = d / "report" / "report.md" if d else None
    return {
        "kind": "researched",
        "campaign_id": cid,
        "campaign_key": key,
        "name": c.get("name") or kg.name(cid),
        "year": c.get("year") or None,
        "brands": [{"id": b, "name": kg.name(b)} for b in brand_ids],
        "talents": sorted(kg.name(e["s"]) for e in kg.inn.get(cid, []) if e["pred"] == "PARTICIPATED_IN"),
        "agencies": sorted({kg.name(e["s"]) for e in kg.inn.get(cid, []) if e["pred"] == "CREDITED_ON" and e["s"].startswith("agency:")}),
        "kpis": kpis,
        "content": content,
        "awards": awards,
        "reaction": (campaign_reaction(key) if key else None) or reaction_facts(campaign_comments(key) if key else [], classify),
        "feedback": _feedback(brand_ids, cid),
        "gaps": gaps,
        "research_report": str(report_md.relative_to(config.ROOT)) if report_md and report_md.exists() else None,
        "verdict": verdict(kpis, content),
        "as_of": str(kg.meta.get("as_of") or ""),
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "method": {
            "lift": "vizualizările postării ÷ mediana postărilor neplătite ale aceluiași creator, pe aceeași platformă și același format, "
                    f"fără postările campaniei; minimum {MIN_BASELINE} postări",
            "targets": "doar ținte de performanță cu un realizat în aceeași unitate; regulile și mărimile de program sunt context",
            "excluded": "KPI cu încredere UNVERIFIED/UNKNOWN nu intră în calcule",
            "inferred": "postări deduse (brand + talent + dată) doar când perioada e exactă",
        },
    }


def session_campaign(wf: dict[str, Any]) -> dict[str, Any] | None:
    """The facts of the campaign planned in the session: targets vs logged actuals, and the forecast if made."""
    camp = (wf["steps"]["campaign"].get("data") or {})
    rep = (wf["steps"]["report"].get("data") or {})
    tracking = rep.get("tracking") or []
    if not camp and not tracking:
        return None
    targets = []
    for t in tracking:
        tv, av = _num(t.get("target")), _num(t.get("actual"))
        targets.append({"kpi": t["kpi"], "value": t.get("target"), "actual": t.get("actual"), "source": t.get("source"),
                        "ratio": round(av / tv, 3) if tv and av is not None else None,
                        "status": "comparabil" if tv and av is not None else "fara_realizat" if t.get("target") else "fara_tinta"})
    comparable = [t for t in targets if t["status"] == "comparabil"]
    v = ({"status": "ok", "locked": False, "text": "; ".join(f"{t['kpi']}: {t['ratio'] * 100:.0f}% din țintă" for t in comparable) + "."}
         if comparable else {"status": VERDICT_INSUFFICIENT, "locked": True,
                             "text": "Dovezi insuficiente: niciun KPI cu țintă numerică și realizat raportat."})
    brand_ids = [wf["brand_id"]] if wf.get("brand_id") else []
    return {
        "kind": "session",
        "name": camp.get("campaign_name") or "Campania din sesiune",
        "brands": [{"id": b, "name": get_kg().name(b)} for b in brand_ids] or ([{"id": None, "name": wf.get("brand")}] if wf.get("brand") else []),
        "kpis": {"targets": targets},
        "deliverables": camp.get("deliverables") or [],
        "forecast": rep.get("forecast"),
        "feedback": _feedback(brand_ids, None),
        "verdict": v,
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
