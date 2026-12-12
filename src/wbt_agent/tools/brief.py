"""Step 1 — Brief: refine (clarity only) and extract (never invent; unknown = null + question).

The two rules come from One-Brief (one-brief-main/app/backend/services/prompts.py); the persona
is rewritten for an influencer-marketing agency instead of retail visuals.
"""
from __future__ import annotations

import json
from functools import lru_cache
from typing import Any, Optional

from pydantic import BaseModel, Field

from wbt_agent import config
from wbt_agent.kg import get_kg
from wbt_agent.notes import brand_notes
from wbt_agent.workflow import focus, get_workflow, save_workflow, set_step

REFINE_PROMPT = """Ești strateg senior la o agenție de influencer marketing și comunicare 360 (WBT · Influence Room).
Primești un brief brut de la un brand. Îl rescrii ca să fie clar, ordonat și complet ca formulare.

REGULI STRICTE:
1. Îmbunătățești doar claritatea și structura. NU schimbi scopul, direcția, bugetul, perioada, publicul sau canalele.
2. Păstrezi exact toate numele, cifrele, datele, sumele și restricțiile din original. Nu inventezi nimic.
3. Ce lipsește NU completezi: scrii la final o secțiune „De clarificat” cu ce lipsește.
4. Limba: română. Fără preambul, fără blocuri de cod.

Structură: Brand & context · Obiective · Public țintă · Buget & perioadă · Canale & formate dorite · Restricții (competitori, exclusivități, valori) · De clarificat."""

EXTRACT_PROMPT = """Extragi un brief structurat de campanie de influencer marketing dintr-un brief scris.

Pentru fiecare câmp extragi DOAR ce brief-ul spune explicit sau implică fără ambiguitate.
Dacă un câmp nu se poate stabili, îl lași null și adaugi în `open_questions` o întrebare scurtă,
concretă, la care un brand manager poate răspunde într-o propoziție. Nu inventezi, nu ghicești,
nu pui valori implicite.

Întrebările opresc lucrul și pun brief-ul înapoi în fața brandului, deci pui întrebări DOAR pentru
câmpurile fără de care agenția nu poate lucra: `brand`, `target_audience`, `budget`, `period`.
Maximum 4 întrebări. Toate celelalte câmpuri (produs, ton, canale, tipuri de conținut, KPI-uri,
festivaluri, limbă) le lași null sau listă goală FĂRĂ întrebare: agenția le propune în pașii următori.
`objectives` se pot deduce din ce cere brandul (awareness, lansare, vânzări, engagement); le scrii scurt.

Categoria și subcategoria le alegi DOAR din taxonomia dată (exact cum e scrisă). Dacă brandul e în
lista de branduri cunoscute, folosești categoria lui. Dacă nu se potrivește nimic, null fără întrebare.
`excluded_competitors`: doar branduri numite explicit sau „concurența directă” → lași lista goală și notezi
în `constraints` „fără concurență directă” (agenția o calculează din graf).
Întrebările le scrii în română."""


class BriefExtraction(BaseModel):
    brand: Optional[str] = Field(None, description="Brandul care comandă campania")
    product_or_service: Optional[str] = Field(None, description="Produsul, gama sau serviciul promovat")
    category: Optional[str] = Field(None, description="Categoria brandului, exact din taxonomie")
    subcategory: Optional[str] = Field(None, description="Subcategoria brandului, exact din taxonomie")
    objectives: list[str] = Field(default_factory=list, description="Obiectivele de business/comunicare")
    target_audience: Optional[str] = Field(None, description="Publicul țintă (vârstă, profil, zonă)")
    budget: Optional[str] = Field(None, description="Bugetul, exact cum e scris")
    period: Optional[str] = Field(None, description="Perioada campaniei, exact cum e scrisă")
    channels: list[str] = Field(default_factory=list, description="Canale sau platforme cerute explicit")
    content_types: list[str] = Field(default_factory=list, description="Tipuri de conținut cerute explicit")
    kpis: list[str] = Field(default_factory=list, description="KPI-uri cerute explicit")
    tone: Optional[str] = Field(None, description="Tonul sau registrul cerut")
    constraints: list[str] = Field(default_factory=list, description="Restricții: exclusivități, valori, lucruri de evitat")
    excluded_competitors: list[str] = Field(default_factory=list, description="Competitori numiți explicit ca excluși")
    language: Optional[str] = Field(None, description="Limba comunicării")
    open_questions: list[str] = Field(default_factory=list, description="Întrebări pentru câmpurile nedeterminate")


@lru_cache(maxsize=1)
def _client():
    # Kept alive: a Client closes its HTTP session when it is garbage-collected.
    from google import genai

    return genai.Client()


def _generate(system: str, prompt: str, schema: type[BaseModel] | None = None) -> Any:
    from google.genai import types

    cfg = types.GenerateContentConfig(
        system_instruction=system, temperature=0.2, thinking_config=types.ThinkingConfig(thinking_level=config.THINKING)
    )
    if schema is not None:
        cfg.response_mime_type = "application/json"
        cfg.response_schema = schema
    resp = _client().models.generate_content(model=config.TOOL_MODEL, contents=prompt, config=cfg)
    if schema is not None:
        return resp.parsed if resp.parsed is not None else schema.model_validate_json(resp.text)
    return (resp.text or "").strip()


def _known_context() -> str:
    kg = get_kg()
    brands = sorted({n["name"] for n in kg.nodes.values() if n["type"] == "brand"})
    return (
        "TAXONOMIE (categorie: subcategorii):\n"
        + "\n".join(f"- {c}: {', '.join(s)}" for c, s in kg.taxonomy().items())
        + "\n\nBRANDURI CUNOSCUTE ÎN GRAF:\n"
        + ", ".join(brands)
    )


def refine_brief(brief_text: str, tool_context=None) -> dict[str, Any]:
    """Pas 1a. Rescrie brief-ul brut mai clar, fără să-i schimbe scopul sau cifrele.

    Args:
        brief_text: Brief-ul exact cum l-a scris utilizatorul.

    Returns:
        {"status", "refined_brief"}: textul rafinat, cu secțiunea „De clarificat” dacă lipsesc date.
    """
    try:
        refined = _generate(REFINE_PROMPT, brief_text)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "error_message": f"Rafinarea a eșuat: {exc}"}
    if tool_context is not None:
        set_step(tool_context, "brief", status="running", data={"raw": brief_text, "refined": refined})
    return {"status": "success", "refined_brief": refined}


def _apply_extraction(tool_context, ext: dict[str, Any]) -> dict[str, Any]:
    kg = get_kg()
    bid = kg.resolve(ext.get("brand") or "", "brand")
    filled_from_graph = []
    if bid:
        bp = kg.props(bid)
        filled_from_graph = [ro for key, ro in (("category", "categoria"), ("subcategory", "subcategoria")) if not ext.get(key) and bp.get(key)]
        ext["category"] = ext.get("category") or bp.get("category")
        ext["subcategory"] = ext.get("subcategory") or bp.get("subcategory")
    ext["brand_id"] = bid
    ext["brand_in_graph"] = bool(bid)
    questions = ext.get("open_questions") or []
    status = "needs_input" if questions else "done"
    filled = sum(1 for k, v in ext.items() if k not in ("open_questions", "brand_id", "brand_in_graph") and v not in (None, [], ""))
    summary = f"{ext.get('brand') or 'Brand nestabilit'} · {filled} câmpuri" + (f" · {len(questions)} întrebări deschise" if questions else "")
    if tool_context is not None:
        set_step(tool_context, "brief", status=status, summary=summary, data={"extraction": ext}, open_questions=questions)
        wf = get_workflow(tool_context)
        wf["brand"], wf["brand_id"] = ext.get("brand"), bid
        save_workflow(tool_context, wf)
    out = {"status": "success", "step_status": status, "extraction": ext, "open_questions": questions}
    if bid:
        out["_ui"] = {"graph_focus": focus([bid], mode="brand", label=kg.name(bid), primary=[bid], notes=brand_notes(kg, bid, filled_from_graph))}
    return out


def extract_brief(brief_text: str, tool_context=None) -> dict[str, Any]:
    """Pas 1b. Extrage brief-ul structurat. Câmpurile care nu se pot stabili devin întrebări deschise.

    Args:
        brief_text: Brief-ul (rafinat sau brut), plus răspunsurile utilizatorului dacă există.

    Returns:
        {"status", "step_status": "done"|"needs_input", "extraction", "open_questions"}.
        Când step_status e "needs_input", oprește-te și pune utilizatorului întrebările.
    """
    try:
        parsed = _generate(EXTRACT_PROMPT, f"{_known_context()}\n\nBRIEF:\n{brief_text}", BriefExtraction)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "error_message": f"Extracția a eșuat: {exc}"}
    ext = parsed.model_dump() if isinstance(parsed, BaseModel) else dict(parsed)
    return _apply_extraction(tool_context, ext)


def update_brief(updates: dict[str, Any], remaining_questions: list[str], tool_context=None) -> dict[str, Any]:
    """Completează sau corectează câmpuri din brief cu răspunsurile utilizatorului.

    Args:
        updates: Câmpurile de schimbat, cu numele din extracție (ex. {"budget": "120.000 €", "period": "iunie–august 2027"}).
            Pune doar ce a spus utilizatorul, exact cum a spus.
        remaining_questions: Întrebările care rămân DESCHISE după răspunsul lui (listă goală dacă a răspuns la toate).

    Returns:
        {"status", "step_status", "extraction", "open_questions"} după actualizare.
    """
    wf = get_workflow(tool_context)
    ext = dict(((wf["steps"]["brief"].get("data") or {}).get("extraction")) or {})
    allowed = set(BriefExtraction.model_fields) - {"open_questions"}
    unknown = [k for k in updates if k not in allowed]
    for k, v in updates.items():
        if k in allowed:
            ext[k] = v
    ext["open_questions"] = list(remaining_questions or [])
    out = _apply_extraction(tool_context, ext)
    if unknown:
        out["ignored_fields"] = unknown
    return out


def save_step_notes(step: str, notes: str, status: Optional[str] = None, tool_context=None) -> dict[str, Any]:
    """Atașează unui pas concluziile tale (Markdown scurt) sau îi schimbă starea.

    Args:
        step: Unul din brief, audit, influence_map, talents, strategy, campaign, report.
        notes: Concluziile tale pentru pas (ex. constatări din audit, din căutarea web). Fără cifre inventate.
        status: Opțional: done, skipped (modul pe care brandul nu-l vrea) sau needs_input.

    Returns:
        {"status", "step", "step_status"}.
    """
    from wbt_agent.workflow import STATUSES, STEP_IDS

    if step not in STEP_IDS:
        return {"status": "error", "error_message": f"Pas necunoscut: {step}. Valori: {', '.join(STEP_IDS)}"}
    if status and status not in STATUSES:
        return {"status": "error", "error_message": f"Stare necunoscută: {status}"}
    wf = set_step(tool_context, step, status=status, notes=notes)
    return {"status": "success", "step": step, "step_status": wf["steps"][step]["status"]}


def workflow_status(tool_context=None) -> dict[str, Any]:
    """Starea curentă a celor 7 pași și următorul pas de făcut. Folosește-o când utilizatorul zice „continuă”.

    Returns:
        {"status", "brand", "steps": {id: {status, summary, open_questions}}, "next_step"}.
    """
    from wbt_agent.workflow import next_step

    wf = get_workflow(tool_context)
    return {
        "status": "success",
        "brand": wf.get("brand"),
        "brand_id": wf.get("brand_id"),
        "steps": {k: {"status": v["status"], "summary": v["summary"], "open_questions": v["open_questions"]} for k, v in wf["steps"].items()},
        "next_step": next_step(wf),
        "brief": json.loads(json.dumps(((wf["steps"]["brief"].get("data") or {}).get("extraction")) or {}, default=str)),
    }
