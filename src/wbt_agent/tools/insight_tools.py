"""Insights over the graph3 tables: campaign effectiveness, competing agencies, talents outside the roster,
and audience quality. Every figure is computed here; the model only explains it."""
from __future__ import annotations

import csv
import math
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from wbt_agent import config, exports, facts
from wbt_agent.kg import TIE_PREDS, WBT, get_kg
from wbt_agent.market import get_market, median
from wbt_agent.workflow import focus, get_workflow, set_step

COMPETITORS = ["agency:influence-room", "agency:iconic-talents-united", "agency:squad-influencers",
               "agency:romanian-artists-agency", "agency:it-girls-media"]
EVIDENCE_LABEL = {
    "agency_site": "site de agenție", "agency_portfolio": "site de agenție", "agency_social": "postare de agenție",
    "award_credit": "credit de premiu", "trade_press": "presă de specialitate", "campaign_research": "cercetare campanie",
}
AGENCY_DISPLAY = {"agency:influence-room": "Influence Room (influenceroom.ro)"}


def _agency_name(aid: str) -> str:
    return AGENCY_DISPLAY.get(aid) or get_kg().name(aid)


# ── 1. Campaign effectiveness ───────────────────────────────────────────────


def _store_facts(tool_context, f: dict[str, Any]) -> None:
    if tool_context is None:
        return
    wf = get_workflow(tool_context)
    rep = dict(wf["steps"]["report"].get("data") or {})
    rep["effectiveness"] = f
    set_step(tool_context, "report", data=rep, merge=False,
             status=None if wf["steps"]["report"]["status"] == "done" else "running",
             summary=f"Eficiență · {f['name']}: {f['verdict']['status']}")


def _model_view(f: dict[str, Any]) -> dict[str, Any]:
    """What the agent says out loud; the dossier and the exports have the full ledger."""
    c = f.get("content") or {}
    k = f.get("kpis") or {}
    return {
        "campaign": f["name"], "campaign_key": f.get("campaign_key"), "kind": f["kind"],
        "verdict": f["verdict"],
        "targets": [{x: t.get(x) for x in ("kpi", "value", "unit", "period", "status", "ratio", "in_progress", "measured_max")} for t in k.get("targets", [])],
        "rules_not_targets": [{"kpi": r["kpi"], "value": r["value"], "unit": r["unit"]} for r in k.get("rules", [])],
        "results_reported": [{"kpi": a["kpi"], "value": a["value"], "unit": a["unit"], "period": a["period"]} for a in k.get("actuals", [])][:12],
        "not_used_unverified": [{"kpi": u["kpi"], "value": u["value"], "confidence": u["confidence"]} for u in k.get("unverified", [])],
        "content": {
            "posts_confirmed": c.get("n_confirmed"), "posts_inferred": c.get("n_inferred"), "with_views": c.get("n_with_views"),
            "with_engagement": c.get("n_with_engagement"), "with_creator_baseline": c.get("n_with_baseline"), "median_lift": c.get("median_lift"),
            "reach_by_platform": c.get("reach_by_platform"), "period": c.get("period"),
            "posts": [{x: p.get(x) for x in ("platform", "creator", "format", "published", "views", "lift", "baseline_median", "baseline_n",
                                             "baseline_note", "link", "age_days", "url", "unverified_views")} for p in c.get("posts", [])][:15],
        },
        "awards": f.get("awards", []),
        "audience_reaction": exports.reaction_summary(f.get("reaction")),
        "brand_feedback": [{x: fb.get(x) for x in ("what_worked", "what_did_not", "requests", "would_repeat", "rating", "quotes")} for fb in f.get("feedback", [])],
        "gaps": f.get("gaps", [])[:8],
        "method": f.get("method"),
        "as_of": f.get("as_of"),
    }


def campaign_effectiveness(campaign: Optional[str] = None, tool_context=None) -> dict[str, Any]:
    """Pas 7 (Raport). Cât de eficientă a fost o campanie: rezultate separate, calculate în cod.

    - Țintă vs realizat: doar ținte de performanță cu realizat în aceeași unitate. Regulile și mărimile de
      program (ex. „5 coduri pe zi”, „500 de bilete oferite”) nu sunt ținte.
    - Conținut vs normalul creatorului: vizualizările ÷ mediana postărilor neplătite ale aceluiași creator,
      aceeași platformă și format, fără postările campaniei (minimum 5 postări). 1,4× = cu 40% peste normal.
    - Reach măsurat pe platformă, premii, reacția publicului (minimum 30 de comentarii), feedback confirmat de la brand, lipsuri.
    - KPI cu încredere UNVERIFIED/UNKNOWN apar separat și nu intră în calcule.
    - Verdictul e blocat („dovezi_insuficiente”) fără țintă comparabilă și fără postări cu reper: atunci NU
      trage o concluzie despre eficiență, spune ce lipsește. ROI nu se poate calcula (lipsesc bugetele și vânzările).

    Args:
        campaign: Cheia (MMB26-LIDL-COOK), id-ul sau numele unei campanii cercetate. Lipsă = campania planificată în sesiune.

    Returns:
        {"status", "verdict", "targets", "content", "awards", "audience_reaction", "brand_feedback", "gaps", "method"}.
    """
    kg = get_kg()
    if not campaign:
        if tool_context is None:
            return {"status": "error", "error_message": "Dă o campanie cercetată sau planifică întâi una în sesiune."}
        f = facts.session_campaign(get_workflow(tool_context))
        if not f:
            return {"status": "error", "error_message": "Nu există o campanie în sesiune. Dă cheia unei campanii cercetate.",
                    "available": [c.get("campaign_key") for c in get_market().campaigns.values() if (c.get("campaign_key") or "").startswith("MMB26")]}
        _store_facts(tool_context, f)
        return {"status": "success", **f}
    f = facts.researched_campaign(campaign)
    if not f:
        return {"status": "not_found", "campaign": campaign,
                "available": sorted(c["campaign_key"] for c in get_market().campaigns.values() if (c.get("campaign_key") or "").startswith("MMB26"))}
    _store_facts(tool_context, f)
    cid = f["campaign_id"]
    nodes = [cid, *[b["id"] for b in f["brands"]], *[e["s"] for e in kg.inn.get(cid, []) if e["pred"] in ("PARTICIPATED_IN", "CREDITED_ON")]]
    out = {"status": "success", **_model_view(f)}
    out["_ui"] = {"graph_focus": focus(nodes, kg.subgraph_edges(nodes), mode="brand", label=f"Eficiență · {f['name']}", primary=[cid])}
    return out


# ── 2. Competing agencies ──────────────────────────────────────────────────


def _evidence_levels(edges: list[dict]) -> dict[str, int]:
    c: Counter = Counter()
    for e in edges:
        types = (e.get("p") or {}).get("evidence_types") or []
        labels = {EVIDENCE_LABEL.get(t, t) for t in (types if isinstance(types, list) else str(types).split("|")) if t}
        for lbl in labels or {"necunoscut"}:
            c[lbl] += 1
    return dict(c.most_common())


def _agency_card(aid: str, wbt_roster: set[str], category: str | None) -> dict[str, Any]:
    kg, m = get_kg(), get_market()
    reps = [e for e in kg.inn.get(aid, []) if e["pred"] == "REPRESENTED_BY" and (e.get("p") or {}).get("recency") != "past"]
    roster = {e["s"] for e in reps}
    low = {e["s"] for e in reps if (e.get("p") or {}).get("confidence") == "low"}
    clients = [e["s"] for e in kg.inn.get(aid, []) if e["pred"] == "CLIENT_OF"]
    if category:
        clients = [b for b in clients if kg.props(b).get("category") == category]
    campaigns = [e["o"] for e in kg.out.get(aid, []) if e["pred"] == "CREDITED_ON"]
    awards = [e["o"] for e in kg.out.get(aid, []) if e["pred"] == "CREDITED_ON_AWARD"]
    with_aud = [t for t in roster if kg.audience(t) or (m.talents.get(t, {}).get("audience_max") or "").isdigit()]
    auds = [int(m.talents[t]["audience_max"]) for t in roster if (m.talents.get(t, {}).get("audience_max") or "").isdigit()]
    cats = Counter(kg.props(b).get("category") for b in clients if kg.props(b).get("category"))
    return {
        "agency_id": aid, "agency": _agency_name(aid),
        "roster": len(roster), "roster_low_confidence": len(low),
        "roster_evidence": _evidence_levels(reps),
        "clients": len(clients), "client_brands": sorted(kg.name(b) for b in clients)[:25],
        "client_categories": dict(cats.most_common()),
        "campaigns_credited": len(campaigns), "awards_credited": len(awards),
        "audience_known": len(with_aud), "audience_median": int(median(auds)) if auds else None,
        "shared_with_wbt": sorted(kg.name(t) for t in roster & wbt_roster) if aid != WBT else [],
        "_roster": roster, "_low": low, "_clients": set(clients),
    }


def agency_benchmark(agencies: Optional[list[str]] = None, category: Optional[str] = None, tool_context=None) -> dict[str, Any]:
    """Pas 2 (Audit) — concurența: WBT față de alte agenții de talente, pe datele din graf.

    Pentru fiecare agenție: rosterul actual (și câte talente au încredere scăzută), nivelul de dovadă
    (site de agenție, postare de agenție, credit de premiu), branduri client și categoriile lor,
    campanii și premii creditate, câte talente au audiență cunoscută, talentele comune cu WBT; apoi
    categoriile și brandurile unde concurența e prezentă și WBT nu, și brandurile-prospect.

    Reguli când prezinți: WBT are mai multe surse în date decât concurența, deci diferențele se spun
    „găsite în datele noastre”, nu ca diferențe reale de mărime. Audiența se compară doar unde e acoperită
    (Influence Room). Talentele cu încredere scăzută sunt „neclar”. Concurentul se numește „Influence Room
    (influenceroom.ro)”, ca să nu fie confundat cu numele aplicației.

    Args:
        agencies: Agențiile de comparat (nume sau id). Lipsă = cele 5 agenții de talente concurente.
        category: Doar brandurile dintr-o categorie (ex. „Food & drink”).

    Returns:
        {"status", "wbt", "agencies", "gaps_for_wbt", "prospects", "notes"}.
    """
    kg = get_kg()
    cat = kg.resolve_category(category, None)[0] if category else None
    ids = []
    for a in agencies or COMPETITORS:
        aid = kg.resolve(a, "agency")
        if aid and aid != WBT:
            ids.append(aid)
    if not ids:
        return {"status": "not_found", "agencies": agencies, "known": [_agency_name(a) for a in COMPETITORS]}
    wbt = _agency_card(WBT, set(), cat)
    wbt_roster = wbt["_roster"]
    cards = [_agency_card(a, wbt_roster, cat) for a in ids]
    wbt_cats = set(wbt["client_categories"])
    gaps = []
    for c in cards:
        only = {k: v for k, v in c["client_categories"].items() if k not in wbt_cats}
        brands = sorted(kg.name(b) for b in c["_clients"] - wbt["_clients"])
        if only or brands:
            gaps.append({"agency": c["agency"], "categories_without_wbt": only, "brands_without_wbt": brands[:15]})
    names = {kg.name(a).lower() for a in ids} | {c["agency"].lower() for c in cards}
    prospects = [p for p in kg.results.get("prospects", []) if any(n.split(" (")[0] in " ".join(p.get("why", [])).lower() for n in names)]
    for c in [wbt, *cards]:
        for k in ("_roster", "_low", "_clients"):
            c.pop(k, None)
    res = {
        "status": "success", "category": cat, "wbt": wbt, "agencies": cards, "gaps_for_wbt": gaps,
        "prospects": [{"brand": p["brand"], "category": p.get("category"), "why": p.get("why", [])} for p in prospects][:15],
        "notes": [
            "Cifrele sunt „găsite în datele noastre”: pentru WBT avem mai multe surse (site, campanii, premii) decât pentru concurență.",
            "Audiența se poate compara doar unde e acoperită (vezi audience_known față de roster).",
            "roster_low_confidence = talente pe care sursele le dau ca actuale, dar cu încredere scăzută: prezintă-le ca „neclar”.",
        ],
    }
    if tool_context is not None:
        wf = get_workflow(tool_context)
        aud = dict(wf["steps"]["audit"].get("data") or {})
        aud["competition"] = {k: v for k, v in res.items() if k != "status"}
        set_step(tool_context, "audit", data=aud, merge=False, status=None)
    nodes = [WBT, *ids]
    res["_ui"] = {"graph_focus": focus(nodes, kg.subgraph_edges(nodes), mode="map", label="Concurență · agenții", primary=ids)}
    return res


# ── 3. Talents outside the roster ──────────────────────────────────────────


def _topic_fit(families: list[str], fit_fams: list[str]) -> float | None:
    if not fit_fams:
        return None
    if not families:
        return 0.0
    # The first family of a category matters most, as in services/youtube_radar.category_fit.
    return round(min(1.0, sum((1 - 0.15 * i) for i, f in enumerate(fit_fams) if f in families) / max(1, len(families)) * 1.4), 3)


def _engagement(t: dict[str, str]) -> float | None:
    vals = [float(v) for k in ("instagram_engagement_rate", "tiktok_engagement_rate", "youtube_engagement_rate") if (v := t.get(k))]
    return max(vals) if vals else None


def talent_status(tid: str) -> dict[str, Any]:
    """Representation according to every REPRESENTED_BY and SIGNED_TO tie, not the roster flag alone."""
    kg, m = get_kg(), get_market()
    st = m.agency_status(tid)
    labels = [kg.name(c) for c in st["labels"]]
    if WBT in st["current"]:
        kind, text = "wbt", "WBT"
    elif st["current"]:
        others = [_agency_name(a) for a in st["current"]]
        unclear = [_agency_name(a) for a in st["low_confidence"]]
        kind, text = "competitor", "la " + ", ".join(others) + (f" (neclar: {', '.join(unclear)})" if unclear else "")
    elif WBT in st["past"]:
        kind, text = "former_wbt", "fost WBT"
    else:
        kind, text = "unrepresented", "fără agenție în date (de verificat)"
    if labels:
        text += f" · label: {', '.join(labels)}"
    return {"kind": kind, "text": text, "labels": labels}


def discover_talents(
    brand: Optional[str] = None,
    category: Optional[str] = None,
    k: int = 8,
    include_represented: bool = False,
    tool_context=None,
) -> dict[str, Any]:
    """Pas 4 (Talente) — talent discovery în graf, în afara rosterului WBT actual.

    Candidați: talentele fără agenție în date și foștii WBT; cu include_represented=True și talentele
    agențiilor concurente, marcate clar. Scor: potrivire nișă–categorie 40%, audiență 20%, engagement 20%,
    legătură cu rosterul WBT (colaborări, follow) 10%, momentum 10%; ponderile se renormalizează când lipsesc
    date, iar „confidence” spune ce pondere s-a putut calcula. Conflictele de exclusivitate cu brandul sunt
    scoase. „Fără agenție în date” înseamnă „de verificat” (web_research), nu „liber”. Pentru creatori din
    afara grafului folosește youtube_radar.

    Args:
        brand: Brandul (lipsă = cel din brief).
        category: Categoria, dacă nu ai un brand din graf.
        k: Câți candidați (implicit 8).
        include_represented: True = și talentele celor 5 agenții concurente.

    Returns:
        {"status", "candidates": [...], "excluded_conflicts", "scoring", "pool"}.
    """
    from services.taxonomy import CATEGORY_FIT

    kg, m = get_kg(), get_market()
    if brand is None and tool_context is not None:
        wf = get_workflow(tool_context)
        brand = wf.get("brand_id") or wf.get("brand")
        category = category or ((wf["steps"]["brief"].get("data") or {}).get("extraction") or {}).get("category")
    bid = kg.resolve(brand, "brand") if brand else None
    cat = (kg.props(bid).get("category") if bid else None) or (kg.resolve_category(category, None)[0] if category else None)
    if not cat:
        return {"status": "error", "error_message": "Dă un brand din graf sau o categorie.", "categories": sorted(CATEGORY_FIT)}
    fit_fams = CATEGORY_FIT.get(cat, [])
    cat_brands = {b for b in kg.nodes if kg.nodes[b]["type"] == "brand" and kg.props(b).get("category") == cat}
    momentum = {x["talent_id"]: x for x in kg.results.get("momentum_content", [])}
    wbt_roster = kg.wbt_roster

    pool, statuses = [], {}
    for tid in m.talents:
        st = talent_status(tid)
        if st["kind"] == "wbt" or (st["kind"] == "competitor" and not include_represented):
            continue
        statuses[tid] = st
        pool.append(tid)

    rows = []
    for tid in pool:
        t = m.talents[tid]
        fams = [f for f in (t.get("topic_families") or "").split("|") if f]
        ties = [e for e in kg.out.get(tid, []) if e["pred"] in TIE_PREDS and e["o"] in cat_brands]
        comp: dict[str, float] = {}
        tf = _topic_fit(fams, fit_fams)
        tie_fit = min(1.0, len(ties) / 3) if ties else 0.0
        if tf is not None or ties:
            comp["nisa"] = max(tf or 0.0, tie_fit)
        aud = int(t["audience_max"]) if (t.get("audience_max") or "").isdigit() else (kg.audience(tid) or {}).get("followers")
        if aud:
            comp["audienta"] = min(1.0, math.log10(max(aud, 1)) / 7)  # 10M followers = 1
        er = _engagement(t)
        if er is not None:
            comp["engagement"] = min(1.0, er / 0.06)  # 6% = 1
        links = [e for e in [*kg.out.get(tid, []), *kg.inn.get(tid, [])] if e["pred"] in ("COLLABORATED_WITH", "FOLLOWS_ON_INSTAGRAM")
                 and (e["o"] if e["s"] == tid else e["s"]) in wbt_roster]
        comp["legatura_roster"] = min(1.0, len(links) / 3)
        mo = momentum.get(tid)
        if mo and mo.get("change_pct") is not None:
            comp["momentum"] = max(0.0, min(1.0, 0.5 + mo["change_pct"] / 200))
        if not comp.get("nisa"):
            continue  # nothing ties them to the category: not a candidate for this brief
        weights = {"nisa": 0.4, "audienta": 0.2, "engagement": 0.2, "legatura_roster": 0.1, "momentum": 0.1}
        wsum = sum(weights[c] for c in comp)
        score = sum(weights[c] * v for c, v in comp.items()) / wsum
        reasons = []
        if ties:
            reasons.append(f"a lucrat cu {', '.join(sorted({kg.name(e['o']) for e in ties})[:3])} ({cat})")
        if tf:
            reasons.append(f"nișă: {', '.join(fams)}")
        if aud:
            reasons.append(f"audiență maximă {aud:,}".replace(",", "."))
        if links:
            reasons.append(f"{len(links)} legături cu talente WBT")
        if mo:
            reasons.append(f"momentum {mo['platform']}: {mo['change_pct']:+.0f}% vizualizări")
        rows.append({"talent_id": tid, "name": kg.name(tid), "score": round(score, 3), "confidence": round(wsum, 2),
                     "components": {c: round(v, 3) for c, v in comp.items()}, "status": statuses[tid],
                     "audience": {"followers": aud} if aud else None, "engagement_rate": er, "reasons": reasons,
                     "missing": [c for c in weights if c not in comp]})
    # Renormalised weights flatter talents with little data, so the order also weighs how much could be computed.
    rows.sort(key=lambda r: (-(r["score"] * (0.6 + 0.4 * r["confidence"])), -r["confidence"]))
    excluded = []
    if bid and rows:
        ex = {x["talent_id"]: x for x in kg.check_exclusivity([r["talent_id"] for r in rows[: k * 3]], bid)["results"]}
        kept = []
        for r in rows:
            x = ex.get(r["talent_id"])
            if x and x.get("status") == "conflict":
                excluded.append({"talent_id": r["talent_id"], "name": r["name"], "conflicts": x.get("conflicts", [])})
            else:
                r["exclusivity"] = {"status": (x or {}).get("status", "ok"), "conflicts": (x or {}).get("conflicts", []),
                                    "undated": (x or {}).get("undated", [])}
                kept.append(r)
        rows = kept
    top = rows[:k]
    for r in top:
        r["quality"] = audience_quality(r["talent_id"])["signals"]
    cards = [{"id": r["talent_id"], "name": r["name"], "score": r["score"], "components": r["components"],
              "weights": {}, "audience": r["audience"], "wbt": False, "label": ", ".join(r["status"]["labels"]) or None,
              "brands": [], "last_year": None, "reasons": [r["status"]["text"], *r["reasons"]], "has_pic": r["talent_id"] in kg.pics,
              "exclusivity": r.get("exclusivity") or {"status": "ok", "conflicts": []}, "discovery": True} for r in top]
    res = {
        "status": "success", "brand_id": bid, "category": cat, "fit_families": fit_fams,
        "scoring": "nișă 40% · audiență 20% · engagement 20% · legătură cu rosterul WBT 10% · momentum 10% (renormalizat; confidence = ponderea calculată)",
        "pool": {"total": len(pool), "unrepresented": sum(1 for s in statuses.values() if s["kind"] == "unrepresented"),
                 "former_wbt": sum(1 for s in statuses.values() if s["kind"] == "former_wbt"),
                 "competitor": sum(1 for s in statuses.values() if s["kind"] == "competitor"), "matching_category": len(rows) + len(excluded)},
        "candidates": top, "excluded_conflicts": excluded,
    }
    nodes = [*([bid] if bid else []), *[r["talent_id"] for r in top]]
    res["_ui"] = {"talents": cards, "graph_focus": focus(nodes, kg.subgraph_edges(nodes), mode="talents", label=f"Talente noi · {kg.name(bid) if bid else cat}",
                                                         primary=[r["talent_id"] for r in top])}
    return res


# ── audience quality ───────────────────────────────────────────────────────


@lru_cache(maxsize=1)
def _comments_index() -> dict[str, tuple[str, ...]]:
    """Talent id -> comment texts on their posts, from data/talents/work/talents/<slug>/comments.csv.

    One file per talent. Other trees (data/talents/data/, collected/) hold copies of the same comments, and
    reading them too would count every comment twice as a "duplicate". Deduplicated by comment_id; the
    talent's own replies are left out; author names are never read.
    """
    out: dict[str, tuple[str, ...]] = {}
    root = Path(config.TALENTS_DIR) / "work" / "talents"
    for path in sorted(root.glob("*/comments.csv")):
        seen, texts = set(), []
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                cid = r.get("comment_id") or (r.get("post_id"), r.get("text"))
                if cid in seen or (r.get("by_talent") or "").lower() == "true" or not (r.get("text") or "").strip():
                    continue
                seen.add(cid)
                texts.append(r["text"])
        out[f"talent:{path.parent.name}"] = tuple(texts)
    return out


def _comment_texts(tid: str) -> list[str]:
    return list(_comments_index().get(tid, ()))


def audience_quality(talent: str, tool_context=None) -> dict[str, Any]:
    """Semnale de calitate a audienței pentru un talent din graf: SEMNALE, nu verdict, și nu schimbă scorul.

    - engagement / followeri față de mediana nișei lui (din graf);
    - ponderea comentariilor generice (doar emoji, 1–3 cuvinte banale, duplicate), din comentariile colectate,
      cu aceeași metodă ca Talent Scouting YouTube (minimum 20 de comentarii).
    Fără date → „date insuficiente”. Prezintă-le ca avertismente de verificat, nu ca acuzație de fraudă.

    Args:
        talent: Numele sau id-ul talentului.

    Returns:
        {"status", "talent", "signals": [{"signal", "status", "detail"}]}.
    """
    from services.youtube_radar import generic_comment_share

    kg, m = get_kg(), get_market()
    tid = kg.resolve(talent, "talent")
    if not tid or tid not in m.talents:
        return {"status": "not_found", "talent": talent, "signals": []}
    t = m.talents[tid]
    signals = []
    er = _engagement(t)
    niche = (t.get("topic_families") or "").split("|")[0]
    peers = [x for x in (_engagement(p) for p in m.talents.values() if (p.get("topic_families") or "").split("|")[0] == niche) if x is not None]
    if er is None:
        signals.append({"signal": "engagement", "status": "date_insuficiente", "detail": "rata de engagement lipsește din graf"})
    elif len(peers) < 5:
        signals.append({"signal": "engagement", "status": "fara_reper", "detail": f"engagement {er:.2%}; prea puține talente din nișă cu engagement ({len(peers)}) pentru o comparație"})
    else:
        med = median(peers)
        flag = "atentie" if er < med / 3 else "ok"
        signals.append({"signal": "engagement", "status": flag, "detail": f"engagement {er:.2%} față de mediana nișei {med:.2%} ({len(peers)} talente)"})
    texts = _comment_texts(tid)
    share = generic_comment_share(texts)
    if share is None:
        signals.append({"signal": "comentarii_generice", "status": "date_insuficiente", "detail": f"{len(texts)} comentarii colectate (minimum 20)"})
    else:
        signals.append({"signal": "comentarii_generice", "status": "atentie" if share >= 0.5 else "ok",
                        "detail": f"{share:.0%} din {len(texts)} comentarii sunt generice sau duplicate"})
    return {"status": "success", "talent": kg.name(tid), "talent_id": tid, "signals": signals,
            "note": "Semnale de verificat, nu verdict; nu intră în scorul talentului."}
