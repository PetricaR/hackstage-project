"""Step 4, outside the graph: the YouTube radar (scouting Romanian creators) and the prospects pipeline."""
from __future__ import annotations

from typing import Any, Optional

from wbt_agent import prospects
from wbt_agent.kg import get_kg
from wbt_agent.workflow import focus, get_workflow, set_step

EXTERNAL_PREFIX = "youtube:"


def _brief(tool_context) -> dict[str, Any]:
    if tool_context is None:
        return {}
    wf = get_workflow(tool_context)
    return ((wf["steps"]["brief"].get("data") or {}).get("extraction")) or {}


def _model_view(c: dict[str, Any]) -> dict[str, Any]:
    """What the agent needs to talk about a candidate; the card in the tab has the rest."""
    ch = c["checks"]
    return {
        "id": EXTERNAL_PREFIX + c["channel_id"], "name": c["name"], "url": c["url"], "subs": c["subs"], "tier": c["tier"], "format": c["format"],
        "score": c["score"], "confidence": c["confidence"], "recommendation": c["recommendation"],
        "growth_ratio": c["growth"]["ratio"], "uploads_per_month": c["growth"]["cadence_per_month"],
        "views_per_sub": c["performance"]["views_per_sub"], "engagement": c["performance"]["engagement"],
        "checks": {k: {"status": v["status"], "label": v["label"], "evidence": v.get("evidence", [])[:2]} for k, v in ch.items()},
        "brands": [b["name"] for b in c["brands"]], "conflict": [x["brand"] for x in c["conflict"]],
        "competes_with_wbt": [x["name"] for x in c["roster"]["competes_with"]], "sources": c["sources"][:2],
        "contacts": {k: v for k, v in c["contacts"].items() if v}, "missing": c["missing"],
        "in_graph": (c.get("graph_match") or {}).get("name"),
    }


def youtube_radar(
    mode: str = "recruit",
    brand: Optional[str] = None,
    category: Optional[str] = None,
    query: Optional[str] = None,
    like_talent: Optional[str] = None,
    tier: Optional[str] = None,
    k: int = 8,
    tool_context=None,
) -> dict[str, Any]:
    """Pas 4, în afara grafului. Caută pe YouTube creatori români noi: recrutare în roster sau casting pentru un brief.

    Fluxul unei agenții: găsește (videoclipuri RO în trend + colaborări ale canalelor din graf) → verificări obligatorii
    (activ, autenticitate estimată, siguranța brandului, marcarea reclamelor ANPC, statut de agenție) → scor de potrivire
    (creștere constantă, potrivire, performanță reală, istoric comercial, rosterul WBT) → recomandare
    Semnează / Propune / Nu încă / Refuză. Talentele WBT nu apar; cele de la alte agenții sunt marcate.
    Cifrele vin din YouTube Data API, citite acum; scorurile și verificările sunt calculate de WBT, nu de YouTube.

    Args:
        mode: "recruit" = de adus în roster (implicit); "casting" = pentru brief-ul curent, cu verificare de conflict.
        brand: Brandul (lipsă = cel din brief). În casting, scoate creatorii care au lucrat recent cu competitorii lui.
        category: Categoria (ex. "Food & drink") sau o familie ("food", "beauty & fashion"). Lipsă = cea din brief.
        query: Cuvinte de căutat (ex. "rețete de post"), opțional.
        like_talent: Un talent din graf cu canal YouTube: caută creatori asemănători („încă unul ca X”).
        tier: "emergent" (1k–20k abonați), "mid" (20k–200k), "mare" (peste 200k). Lipsă = toate.
        k: Câți candidați să întorci (implicit 8, maximum 12).

    Returns:
        {"status", "candidates": [...], "read_at", "units_spent", "disclaimer", ...}. "error" = cheie lipsă sau cotă atinsă: spune-i utilizatorului.
    """
    from services.youtube_discovery import YouTubeError
    from services.youtube_radar import radar

    kg = get_kg()
    b = _brief(tool_context)
    wf = get_workflow(tool_context) if tool_context is not None else {}
    brand = brand or (wf.get("brand_id") or wf.get("brand") if mode == "casting" else None)
    try:
        res = radar(kg, mode="casting" if mode == "casting" else "recruit", category=category or b.get("category"), query=query, like=like_talent,
                    tier=tier if tier in ("emergent", "mid", "mare") else None, brand=brand, k=max(1, min(int(k or 8), 12)))
    except YouTubeError as exc:
        return {"status": "error", "error_message": str(exc)}
    cands = res["candidates"]
    for c in cands:
        p = prospects.get(c["channel_id"])
        c["pipeline"] = {"status": p["status"], "notes": len(p["notes"])} if p else None
    if tool_context is not None:
        wf = get_workflow(tool_context)
        data = dict(wf["steps"]["talents"].get("data") or {})
        data["youtube_candidates"] = {EXTERNAL_PREFIX + c["channel_id"]: {"name": c["name"], "url": c["url"]} for c in cands}
        set_step(tool_context, "talents", data=data, merge=False)
    linked = [c["graph_match"]["talent_id"] for c in cands if c.get("graph_match")]
    seeds = [x["talent_id"] for x in [res.get("like")] if x]
    ui: dict[str, Any] = {"youtube_candidates": {k2: v for k2, v in res.items() if k2 != "candidates"} | {"candidates": cands}}
    if linked or seeds or res.get("brand"):
        nodes = [*([res["brand"]["id"]] if res.get("brand") else []), *seeds, *linked]
        ui["graph_focus"] = focus(nodes, mode="talents", label="Radar YouTube · legături cu graful", primary=seeds + linked)
    return {
        "status": "success", "mode": res["mode"], "category": res["category"], "like": res["like"], "brand": res["brand"], "tier": res["tier"],
        "read_at": res["read_at"], "n_found": res["n_found"], "n_read": res["n_read"], "excluded": res["excluded"],
        "units_spent": res["units_spent"], "disclaimer": res["disclaimer"],
        "candidates": [_model_view(c) for c in cands],
        "_ui": ui,
    }


def prospect_update(channel: str, status: str, note: Optional[str] = None, tool_context=None) -> dict[str, Any]:
    """Mută un canal YouTube în pipeline-ul de scouting (doar la cererea utilizatorului).

    Args:
        channel: Id-ul canalului ("youtube:UC…" sau "UC…") dintr-un rezultat youtube_radar.
        status: Unul din: nou, de urmărit, contactat, în discuții, semnat, nu încă, refuzat.
        note: O notă scurtă (opțional), ex. „email trimis managerului”.

    Returns:
        {"status", "prospect": {"channel_id", "status", "notes"}}.
    """
    cid = channel.removeprefix(EXTERNAL_PREFIX).strip()
    snap = None
    if tool_context is not None:
        known = ((get_workflow(tool_context)["steps"]["talents"].get("data") or {}).get("youtube_candidates") or {}).get(EXTERNAL_PREFIX + cid)
        snap = {"name": known["name"]} if known else None
    try:
        p = prospects.upsert(cid, status=status, note=note, by="agent", snapshot=snap)
    except ValueError as exc:
        return {"status": "error", "error_message": str(exc)}
    return {"status": "success", "prospect": {"channel_id": p["channel_id"], "name": p.get("name"), "status": p["status"], "notes": len(p["notes"])}}
