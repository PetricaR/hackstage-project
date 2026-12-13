"""Steps 2–4 — Audit, Influence Map, Influencer Mapping. All read the knowledge graph."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field

from wbt_agent import notes as graph_notes
from wbt_agent.kg import TIE_PREDS, get_kg
from wbt_agent.workflow import focus, get_workflow, set_step


def _brief(tool_context) -> dict[str, Any]:
    if tool_context is None:
        return {}
    wf = get_workflow(tool_context)
    return ((wf["steps"]["brief"].get("data") or {}).get("extraction")) or {}


def _brand_default(brand: Optional[str], tool_context) -> Optional[str]:
    if brand:
        return brand
    if tool_context is None:
        return None
    wf = get_workflow(tool_context)
    return wf.get("brand_id") or wf.get("brand")


def audit_brand(brand: Optional[str] = None, tool_context=None) -> dict[str, Any]:
    """Pas 2 (Communication Auditing). Ce știe graful despre brand: campanii, talente, agenții,
    festivaluri, competitori din aceeași subcategorie și ce au făcut ei.

    Args:
        brand: Numele sau id-ul brandului. Lipsă = brandul din brief.

    Returns:
        {"status", "brand", "wbt_client", "category", "subcategory", "campaigns", "group_campaigns", "talents",
        "agencies", "festivals", "competitors", ...}. `wbt_client` nenul = brandul apare drept client WBT: o spui prima,
        cu data sursei și încrederea. "not_found" = brandul nu e în graf: spune-i utilizatorului; web_research doar dacă e nevoie.
    """
    kg = get_kg()
    brand = _brand_default(brand, tool_context)
    if not brand:
        return {"status": "error", "error_message": "Nu știu brandul: rulează întâi extract_brief sau dă numele brandului."}
    res = kg.audit_brand(brand)
    if res["status"] != "success":
        if tool_context is not None:
            set_step(tool_context, "audit", status="running", summary="Brand absent din graf", data={"in_graph": False})
        return res
    bid = res["brand_id"]
    summary = ("client WBT · " if res["wbt_client"] else "") + (
        f"{len(res['campaigns'])} campanii proprii · {len(res['group_campaigns'])} în grup · "
        f"{res['n_talents']} talente ({res['n_wbt_talents']} WBT) · {len(res['agencies'])} agenții · "
        f"{len(res['competitors'])} competitori activi"
    )
    if tool_context is not None:
        set_step(tool_context, "audit", status="done", summary=summary, data={"kg": res, "in_graph": True})
    nodes = [bid, *[c["campaign_id"] for c in res["campaigns"]], *[t["talent_id"] for t in res["talents"][:10]],
             *[a["id"] for a in res["agencies"]], *[f["id"] for f in res["festivals"]], *[c["brand_id"] for c in res["competitors"][:4]]]
    res["_ui"] = {"graph_focus": focus(nodes, kg.subgraph_edges(nodes), mode="brand", label=f"Audit · {res['brand']}", primary=[bid],
                                         notes=graph_notes.audit_notes(kg, res))}
    return res


class ExternalVector(BaseModel):
    kind: str = Field(description="media, ong, comunitate, eveniment, brand partener, creator etc.")
    name: str = Field(description="Numele concret")
    why: str = Field(description="De ce contează pentru publicul țintă")


def build_influence_map(
    brand: Optional[str] = None,
    category: Optional[str] = None,
    subcategory: Optional[str] = None,
    external_vectors: Optional[list[ExternalVector]] = None,
    tool_context=None,
) -> dict[str, Any]:
    """Pas 3 (Influence Map Model). Vectorii de influență din jurul brandului, din graf:
    creatori/artiști, branduri partenere cu public comun (necompetitori), festivaluri/evenimente, agenții.

    Args:
        brand: Brandul (lipsă = cel din brief).
        category: Categoria (ex. "Beauty & personal care", "Finance"), dacă nu ai un brand din graf. Merge și „beauty”.
        subcategory: Subcategoria (ex. "cosmetics", "bank"), dacă nu ai un brand din graf.
        external_vectors: Vectori pe care îi propui TU din afara grafului (media, ONG-uri, comunități).
            Sunt marcați ca ipoteze în livrabil.

    Returns:
        {"status", "vectors": {creatori_si_artisti, branduri_partenere, festivaluri_si_evenimente, agentii},
        "hypotheses": [...] (vectorii tăi, in_graph=false)}.
    """
    kg = get_kg()
    b = _brief(tool_context)
    brand = _brand_default(brand, tool_context)
    res = kg.influence_map(brand, category or b.get("category"), subcategory or b.get("subcategory"))
    hyps = [
        {**(v.model_dump() if isinstance(v, BaseModel) else dict(v)), "in_graph": False, "label": "ipoteză"}
        for v in (external_vectors or [])
    ]
    res["hypotheses"] = hyps
    nodes = res.pop("_nodes", [])
    counts = {k: len(v) for k, v in res["vectors"].items()}
    summary = " · ".join(f"{v} {k.replace('_', ' ')}" for k, v in counts.items()) + (f" · {len(hyps)} ipoteze" if hyps else "")
    if tool_context is not None:
        set_step(tool_context, "influence_map", status="done", summary=summary, data={"vectors": res["vectors"], "hypotheses": hyps})
    res["_ui"] = {"graph_focus": focus(nodes, kg.subgraph_edges(nodes), mode="map", label="Harta de influență", primary=[res["brand_id"]] if res.get("brand_id") else [],
                                         notes=graph_notes.influence_notes(kg, res))}
    return res


def _card(t: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": t["talent_id"],
        "name": t["name"],
        "score": t.get("score"),
        "components": t.get("components", {}),
        "weights": t.get("weights", {}),
        "audience": t.get("audience"),
        "wbt": t.get("wbt"),
        "label": t.get("label"),
        "brands": sorted({b["brand"] for b in t.get("brands", [])}),
        "last_year": t.get("last_year"),
        "reasons": t.get("reasons", []),
        "has_pic": t.get("has_pic"),
        "exclusivity": t.get("exclusivity") or {"status": "ok", "conflicts": []},
    }


def match_talents(
    brand: Optional[str] = None,
    category: Optional[str] = None,
    subcategory: Optional[str] = None,
    k: int = 6,
    roster: str = "wbt",
    tool_context=None,
) -> dict[str, Any]:
    """Pas 4 (Influencer Mapping). Propune talente din graf pentru brief, cu scor explicat și verificare
    de exclusivitate față de competitorii brandului.

    Scor: potrivire de categorie (legături ponderate cu branduri din aceeași subcategorie/categorie) 50%,
    PageRank 25%, recență 15%, audiență Instagram 10% (când lipsește, ponderile se renormalizează).
    Talentele cu conflict (competitor în ultimii 2 ani) sunt scoase și listate separat. `exclusivity.status` =
    "unverified": a lucrat cu un competitor, dar graful nu știe anul (vezi `undated`); rămâne în listă doar condiționat.

    Args:
        brand: Brandul (lipsă = cel din brief).
        category: Categoria (ex. "Beauty & personal care", "Finance"), dacă nu ai un brand din graf. Merge și „beauty”.
        subcategory: Subcategoria (ex. "cosmetics", "bank"), dacă nu ai un brand din graf.
        k: Câte talente să propui (implicit 6).
        roster: "wbt" = doar rosterul WBT (implicit); "all" = toată piața din graf.

    Returns:
        {"status", "talents": [...], "excluded_conflicts": [...], "wbt_roster_without_history", "scoring"}.
    """
    kg = get_kg()
    b = _brief(tool_context)
    brand = _brand_default(brand, tool_context)
    res = kg.match_talents(brand=brand, category=category or b.get("category"), subcategory=subcategory or b.get("subcategory"), k=k, roster=roster)
    if res["status"] != "success":
        return res
    talents = res["talents"]
    bid = res.get("brand_id")
    edges = [e for t in talents for e in t.pop("_edges", [])]
    conflict_edges = []
    for x in res["excluded_conflicts"]:
        x.pop("_edges", None)
        for c in x["conflicts"]:
            conflict_edges.append({"s": x["talent_id"], "o": c["brand_id"], "pred": "CONFLICT"})
    for t in talents:
        ex = t.get("exclusivity") or {}
        for h in [*ex.get("undated", []), *ex.get("history", [])]:
            conflict_edges.append({"s": t["talent_id"], "o": h["brand_id"], "pred": "HISTORY"})
    nodes = [*([bid] if bid else []), *[t["talent_id"] for t in talents], *[e["o"] for e in edges],
             *[x["talent_id"] for x in res["excluded_conflicts"]], *[e["o"] for e in conflict_edges]]
    cards = [_card(t) for t in talents]
    excluded_cards = [
        {"id": x["talent_id"], "name": x["name"], "score": x["score"], "wbt": True, "excluded": True,
         "exclusivity": {"status": "conflict", "conflicts": x["conflicts"]}, "brands": [c["brand"] for c in x["conflicts"]], "reasons": []}
        for x in res["excluded_conflicts"]
    ]
    summary = f"{len(talents)} propuse · {len(res['excluded_conflicts'])} excluse pentru conflict · roster {roster}"
    if tool_context is not None:
        set_step(
            tool_context,
            "talents",
            status="done",
            summary=summary,
            data={"shortlist": [c["id"] for c in cards], "cards": cards, "excluded": excluded_cards, "scoring": res["scoring"],
                  "roster_without_history": res["wbt_roster_without_history"]},
            merge=False,
        )
    res["_ui"] = {
        "talents": cards + excluded_cards,
        "graph_focus": focus(nodes, edges, mode="talents", label=f"Talente propuse · {kg.name(bid) if bid else res.get('subcategory') or res.get('category')}",
                             conflicts=conflict_edges, primary=[c["id"] for c in cards], notes=graph_notes.match_notes(kg, res)),
    }
    # The model gets the essentials, not every edge.
    res["talents"] = [{k: v for k, v in t.items() if k not in ("brands", "weights", "has_pic")} | {"brands": sorted({x["brand"] for x in t["brands"]})} for t in talents]
    return res


def check_exclusivity(talents: list[str], brand: Optional[str] = None, window_years: int = 1, tool_context=None) -> dict[str, Any]:
    """Verifică dacă talentele pot lucra cu brandul fără conflict de exclusivitate.

    Conflict = a lucrat cu un competitor (aceeași subcategorie, alt grup) într-un an aflat la cel mult
    `window_years` de anul de referință al grafului. Mai vechi = „atenție” (istoric). Competitor fără an în graf =
    „neverificat”: poate fi în fereastră, deci nu e nici liber, nici conflict. Graful are doar ani, nu luni.

    Args:
        talents: Nume sau id-uri de talente.
        brand: Brandul (lipsă = cel din brief).
        window_years: Fereastra în ani (implicit 1).

    Returns:
        {"status", "results": [{"talent", "status": ok|warning|unverified|conflict, "conflicts", "undated", "older_or_same_group"}]}.
    """
    kg = get_kg()
    brand = _brand_default(brand, tool_context)
    if not brand:
        return {"status": "error", "error_message": "Spune brandul pentru care verifici exclusivitatea."}
    res = kg.check_exclusivity(talents, brand, window_years)
    if res["status"] == "success":
        bid = res["brand_id"]
        conflicts, nodes = [], [bid]
        for r in res["results"]:
            if r.get("talent_id"):
                nodes.append(r["talent_id"])
                for c in r["conflicts"]:
                    conflicts.append({"s": r["talent_id"], "o": c["brand_id"], "pred": "CONFLICT"})
                    nodes.append(c["brand_id"])
                for c in [*r["undated"], *r["older_or_same_group"]]:
                    if not c.get("same_group"):
                        conflicts.append({"s": r["talent_id"], "o": c["brand_id"], "pred": "HISTORY"})
                        nodes.append(c["brand_id"])
        res["_ui"] = {"graph_focus": focus(nodes, kg.subgraph_edges(nodes, set(TIE_PREDS)), mode="conflict", label=f"Exclusivitate · {res['brand']}", conflicts=conflicts, primary=[bid],
                                             notes=graph_notes.exclusivity_notes(kg, res))}
    return res


def talent_profile(talent: str, tool_context=None) -> dict[str, Any]:
    """Fișa unui talent din graf: roster, label, PageRank, comunitate, audiență, conturi, branduri, campanii.

    Args:
        talent: Numele sau id-ul talentului.

    Returns:
        {"status", "name", "wbt", "audience", "brands", "campaigns", ...}.
    """
    kg = get_kg()
    res = kg.talent_profile(talent)
    if res["status"] == "success":
        tid = res["talent_id"]
        nodes = [tid, *[b["brand_id"] for b in res["brands"][:12]]]
        res["_ui"] = {"graph_focus": focus(nodes, kg.subgraph_edges(nodes), mode="talents", label=res["name"], primary=[tid],
                                             notes=graph_notes.profile_notes(kg, res))}
    return res


def set_shortlist(talents: list[str], tool_context=None) -> dict[str, Any]:
    """Fixează lista finală de talente pentru strategie și campanie (după ce utilizatorul a ales).

    Args:
        talents: Nume sau id-uri, în ordinea preferată. Merg și canale din youtube_radar („youtube:UC…”) sau
            conturi din instagram_radar („instagram:username”): intră ca talente externe, din afara rosterului, de contactat.

    Returns:
        {"status", "shortlist": [{"id", "name", "external"}], "not_found": [...]}.
    """
    kg = get_kg()
    wf = get_workflow(tool_context)
    data = dict(wf["steps"]["talents"].get("data") or {})
    radar_found = {**(data.get("youtube_candidates") or {}), **(data.get("instagram_candidates") or {})}
    ids, missing, external = [], [], {}
    for t in talents:
        if t.startswith(("youtube:", "instagram:", "UC")):
            key = f"youtube:{t}" if t.startswith("UC") else t
            if key in radar_found:
                ids.append(key)
                external[key] = radar_found[key]["name"]
            else:
                missing.append(t)
            continue
        tid = kg.resolve(t, "talent")
        (ids.append(tid) if tid else missing.append(t))
    name = lambda i: external.get(i) or kg.name(i)  # noqa: E731
    data["shortlist"] = ids
    data["external"] = {i: {"name": n, "url": radar_found[i]["url"]} for i, n in external.items()}
    set_step(tool_context, "talents", status="done", summary=f"Shortlist final: {', '.join(name(i) for i in ids)}", data=data, merge=False)
    in_graph = [i for i in ids if i not in external]
    return {
        "status": "success",
        "shortlist": [{"id": i, "name": name(i), "external": i in external} for i in ids],
        "not_found": missing,
        "_ui": {"graph_focus": focus([*([wf["brand_id"]] if wf.get("brand_id") else []), *in_graph], mode="talents", label="Shortlist final", primary=in_graph,
                                      notes=graph_notes.shortlist_notes(kg, wf.get("brand_id"), in_graph))},
    }
