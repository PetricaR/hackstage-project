"""HTTP API for the WBT agent studio. Keeps the `/api/agent/*` contract of agent/src/lib/api.js,
adds `/api/graph*`, `/api/workflow/*`, `/api/exports/*`, the YouTube radar (`/api/radar/*`, `/api/prospects*`,
see radar_routes.py), and serves the built UI (src/web/dist).

    .venv/bin/python -m uvicorn wbt_agent.app:app --port 8090
"""
from __future__ import annotations

import base64
import binascii
import datetime as dt
import gzip
import hashlib
import json
import logging
import re
import time
import uuid
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, FastAPI, HTTPException, Query, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, Field

from wbt_agent import config
from wbt_agent.kg import get_kg
from wbt_agent.store import SessionStore, new_session_id, valid_session_id
from wbt_agent.workflow import drain_ui, normalize_workflow

logger = logging.getLogger("wbt_agent")
router = APIRouter()
store = SessionStore()

TOOL_LABELS = {
    "workflow_status": ("Starea workflow-ului", "workflow"),
    "refine_brief": ("Rafinare brief", "brief"),
    "extract_brief": ("Extracție brief", "brief"),
    "update_brief": ("Actualizare brief", "brief"),
    "audit_brand": ("Audit de comunicare", "audit"),
    "agency_benchmark": ("Concurență · agenții", "audit"),
    "build_influence_map": ("Hartă de influență", "influence"),
    "match_talents": ("Selecție talente", "talents"),
    "check_exclusivity": ("Verificare exclusivitate", "talents"),
    "talent_profile": ("Profil talent", "talents"),
    "discover_talents": ("Talente noi", "talents"),
    "audience_quality": ("Calitatea audienței", "talents"),
    "youtube_radar": ("Talent Scouting YouTube", "talents"),
    "instagram_radar": ("Talent Scouting Instagram", "talents"),
    "prospect_update": ("Pipeline scouting", "talents"),
    "analyze_content": ("Analiză de conținut", "talents"),
    "check_video_abcd": ("Verificare ABCD", "talents"),
    "content_presentation": ("Prezentare de conținut", "export"),
    "set_shortlist": ("Shortlist final", "talents"),
    "save_strategy": ("Strategie", "strategy"),
    "save_campaign_plan": ("Plan de campanie", "campaign"),
    "forecast_campaign": ("Estimare vizualizări", "campaign"),
    "campaign_report": ("Raport campanie", "report"),
    "campaign_effectiveness": ("Eficiența campaniei", "report"),
    "log_result": ("Rezultat KPI", "report"),
    "extract_brand_feedback": ("Feedback brand · extragere", "report"),
    "confirm_feedback": ("Feedback brand · confirmare", "report"),
    "brand_feedback": ("Feedback brand", "report"),
    "save_step_notes": ("Note pe pas", "workflow"),
    "export_deliverable": ("Export plan", "export"),
    "export_report": ("Raport pentru client", "export"),
    "open_dossier": ("Dosar", "export"),
    "web_research": ("Căutare web", "web"),
}


# Tools whose answers carry email or feedback text: never stored in var/sessions/.
PRIVATE_TOOLS = {"search_brand_emails", "read_email_thread", "create_email_draft", "extract_brand_feedback"}


def _sse(payload: dict[str, Any]) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False, default=str)}\n\n"


def _uid(user_id: str | None) -> str:
    uid = (user_id or config.LOCAL_USER).strip()
    return uid if valid_session_id(uid) else config.LOCAL_USER


def _check_sid(sid: str) -> str:
    if not valid_session_id(sid):
        raise HTTPException(status_code=400, detail="Id de sesiune invalid.")
    return sid


def _not_modified(request: Request, headers: Any) -> Response | None:
    """A 304 when the browser already has this version (Starlette only does this for StaticFiles), else None."""
    etag = headers["etag"].removeprefix("W/")
    seen = [t.strip().removeprefix("W/") for t in request.headers.get("if-none-match", "").split(",")]
    if etag not in seen and "*" not in seen:
        return None
    return Response(status_code=304, headers={k: headers[k] for k in ("etag", "cache-control", "vary") if k in headers})


def _cached_file(request: Request, path: Path, cache_control: str) -> Response:
    resp = FileResponse(path, stat_result=path.stat(), headers={"Cache-Control": cache_control, "Vary": "Accept-Encoding"})
    return _not_modified(request, resp.headers) or resp


# ── ADK runtime ─────────────────────────────────────────────────────────────


@lru_cache(maxsize=1)
def get_session_service():
    from google.adk.sessions import InMemorySessionService

    return InMemorySessionService()


@lru_cache(maxsize=1)
def get_runner():
    from google.adk.runners import Runner

    from wbt_agent.agent import get_agent

    return Runner(app_name=config.APP_NAME, agent=get_agent(), session_service=get_session_service())


def tool_catalog() -> list[dict[str, str]]:
    from wbt_agent.tools import WORKFLOW_TOOLS

    out = []
    for fn in WORKFLOW_TOOLS:
        label, cat = TOOL_LABELS.get(fn.__name__, (fn.__name__, "workflow"))
        desc = (fn.__doc__ or "").strip().split("\n")[0][:220]
        out.append({"name": fn.__name__, "label": label, "category": cat, "icon": cat, "desc": desc})
    label, cat = TOOL_LABELS["web_research"]
    out.append({"name": "web_research", "label": label, "category": cat, "icon": cat, "desc": "Sub-agent cu Google Search pentru informații publice recente."})
    return out


def _describe(name: str) -> dict[str, str]:
    label, cat = TOOL_LABELS.get(name, (name.replace("_", " ").capitalize(), "workflow"))
    return {"label": label, "category": cat, "icon": cat}


def _summarize(name: str, resp: dict[str, Any]) -> str:
    if resp.get("status") == "error" or resp.get("error_message"):
        return str(resp.get("error_message") or "Eroare")[:200]
    if resp.get("status") == "not_found":
        return "Nu există în graf"
    if name in ("extract_brief", "update_brief"):
        q = len(resp.get("open_questions") or [])
        return f"{q} întrebări deschise" if q else "brief complet"
    if name == "audit_brand":
        return ("client WBT · " if resp.get("wbt_client") else "") + f"{len(resp.get('campaigns', []))} campanii · {resp.get('n_talents', 0)} talente · {len(resp.get('competitors', []))} competitori"
    if name == "build_influence_map":
        return " · ".join(f"{len(v)} {k.split('_')[0]}" for k, v in (resp.get("vectors") or {}).items())
    if name == "match_talents":
        return f"{len(resp.get('talents', []))} propuse · {len(resp.get('excluded_conflicts', []))} conflicte"
    if name == "check_exclusivity":
        rs = resp.get("results", [])
        unverified = sum(r.get("status") == "unverified" for r in rs)
        return f"{sum(r.get('status') == 'conflict' for r in rs)} conflicte · " + (f"{unverified} neverificate · " if unverified else "") + f"{sum(r.get('status') == 'warning' for r in rs)} atenționări"
    if name in ("youtube_radar", "instagram_radar"):
        cs = resp.get("candidates") or []
        rising = sum((c.get("growth_ratio") or 0) >= 1.1 for c in cs)
        comp = sum(c["checks"]["agency"]["status"] == "competitor" for c in cs)
        anpc = sum(c["checks"]["disclosure"]["status"] in ("yellow", "red") for c in cs)
        conflict = sum(bool(c.get("conflict")) for c in cs)
        bits = [f"{len(cs)} {'conturi' if name == 'instagram_radar' else 'canale'}", f"{rising} în creștere", f"{comp} la concurență", f"{anpc} risc ANPC"] + ([f"{conflict} conflict"] if conflict else []) + (["listă parțială"] if resp.get("partial") else [])
        return " · ".join(bits)
    if name == "prospect_update":
        p = resp.get("prospect") or {}
        return f"{p.get('name') or p.get('channel_id')}: {p.get('status')}"
    if name == "analyze_content":
        n = len(resp.get("videos") or [])
        return f"{n} {'videoclip urmărit' if n == 1 else 'videoclipuri urmărite'} · {len(resp.get('recommendations') or [])} recomandări · {len(resp.get('ideas') or [])} idei"
    if name == "check_video_abcd":
        return " · ".join(f"{x['label']} {x['met']}/{x['of']}" if x["of"] else f"{x['label']}: nu se aplică" for x in resp.get("letters") or [])
    if name == "content_presentation":
        return f"Prezentare de {len(resp.get('slides') or [])} slide-uri + PDF" + (" · posibil conflict" if resp.get("warning") else "")
    if name == "forecast_campaign":
        t = resp.get("total")
        return f"{len(resp.get('items') or [])} livrabile estimate" + (f" · ~{t['estimate']:,.0f} vizualizări".replace(",", ".") if t else "")
    if name == "campaign_effectiveness":
        v = resp.get("verdict") or {}
        return "Dovezi insuficiente" if v.get("locked") else (v.get("text") or "Gata")[:160]
    if name == "agency_benchmark":
        return " · ".join(f"{a['agency'].split(' (')[0]} {a['roster']}" for a in resp.get("agencies", []))
    if name == "discover_talents":
        pool = resp.get("pool") or {}
        return f"{len(resp.get('candidates', []))} candidați din {pool.get('matching_category', 0)} potriviți · {len(resp.get('excluded_conflicts', []))} conflicte"
    if name == "audience_quality":
        sig = resp.get("signals") or []
        return " · ".join(f"{s['signal']}: {s['status']}" for s in sig) or "Gata"
    if name == "extract_brand_feedback":
        return "Ciornă de feedback · de confirmat" + (f" · {resp['dropped_quotes']} citate eliminate" if resp.get("dropped_quotes") else "")
    if name == "confirm_feedback":
        return "Feedback confirmat" if resp.get("status") == "success" else str(resp.get("status"))
    if name == "brand_feedback":
        return f"{len(resp.get('feedback', []))} feedback confirmat"
    if name == "export_deliverable":
        return "Plan exportat (.md)"
    if name == "open_dossier":
        return f"Dosar {resp.get('title')}: {len(resp.get('chapters', []))} capitole"
    if name == "export_report":
        return "Raport PDF + prezentare" + (" · dovezi insuficiente" if resp.get("verdict") == "dovezi_insuficiente" else "")
    if name == "web_research":
        return "Rezultate web"
    return "Gata"


def _attachment_parts(att: dict[str, Any]):
    from google.genai import types

    name = att.get("name") or "fisier"
    mime = (att.get("mime_type") or "application/octet-stream").lower()
    b64 = att.get("data_base64") or ""
    if b64.startswith("data:") and "," in b64:
        b64 = b64.split(",", 1)[1]
    try:
        raw = base64.b64decode(b64)
    except (binascii.Error, ValueError):
        return [types.Part(text=f"[Notă atașament] {name}: nu am putut citi fișierul.")]
    if mime.startswith("image/") or mime == "application/pdf":
        return [types.Part(text=f"Attached file: {name} ({mime})"), types.Part.from_bytes(data=raw, mime_type=mime)]
    return [types.Part(text=f"Attached file: {name} ({mime})\n```\n{raw.decode('utf-8', errors='replace')[:60000]}\n```")]


async def _ensure_adk_session(uid: str, sid: str, persisted: dict[str, Any]) -> str:
    """Make sure ADK has the session; rebuild it from disk when it was lost. Returns a recap prefix."""
    svc = get_session_service()
    sess = await svc.get_session(app_name=config.APP_NAME, user_id=uid, session_id=sid)
    if sess is not None:
        return ""
    await svc.create_session(app_name=config.APP_NAME, user_id=uid, session_id=sid, state={"wbt": persisted["workflow"]})
    msgs = persisted.get("messages") or []
    if not msgs:
        return ""
    lines = ["[Context din conversația salvată anterior; starea pașilor e în instrucțiuni:]"]
    for m in msgs[-8:]:
        role = "Utilizator" if m.get("role") == "user" else "Agent"
        if m.get("text"):
            lines.append(f"{role}: {m['text'][:1200]}")
    return "\n".join(lines) + "\n\n[Mesajul curent:]\n"


# ── Agent endpoints (contract of agent/src/lib/api.js) ──────────────────────


@router.get("/api/agent/info")
async def agent_info(user_id: str | None = Query(default=None)) -> dict[str, Any]:
    kg = get_kg()
    return {
        "status": "ok",
        "app_name": config.APP_NAME,
        "user": {"user_id": _uid(user_id), "name": "WBT", "email": None, "picture": None},
        "auth": {"mode": "dev", "public": False},
        "model": {"name": config.MODEL, "thinking_level": "default"},
        "onboarding": {"needed": False},
        "oauth": {"configured": False, "connected": False},
        # Browser-side Google sign-in (Slides export); read live so decks made before it was set still work.
        "google_client_id": config.GOOGLE_CLIENT_ID or None,
        "capabilities": {"memory_bank": False, "custom_mcp": False, "workspace": False, "imobiliare": False, "web_search": True},
        "graph": {"nodes": len(kg.nodes), "edges": len(kg.edges), "wbt_roster": len(kg.wbt_roster), "generated_at": kg.meta.get("generated_at")},
        "tools": tool_catalog(),
        "custom_mcp_servers": [],
    }


@router.get("/api/agent/sessions")
async def list_sessions(user_id: str | None = Query(default=None)) -> dict[str, Any]:
    return {"sessions": await store.list_sessions(_uid(user_id))}


@router.post("/api/agent/sessions")
async def create_session(user_id: str | None = Query(default=None)) -> dict[str, Any]:
    s = await store.create(_uid(user_id))
    return {"session_id": s["session_id"], "title": s["title"], "session": s}


@router.get("/api/agent/sessions/{session_id}")
async def get_session(session_id: str, user_id: str | None = Query(default=None)) -> dict[str, Any]:
    s = await store.get(_uid(user_id), _check_sid(session_id), create=True)
    return s or {}


class RenameBody(BaseModel):
    title: str


@router.patch("/api/agent/sessions/{session_id}")
async def rename_session(session_id: str, body: RenameBody, user_id: str | None = Query(default=None)) -> dict[str, Any]:
    s = await store.rename(_uid(user_id), _check_sid(session_id), body.title)
    if s is None:
        raise HTTPException(status_code=404, detail="Conversația nu există.")
    return {"status": "ok", "session_id": session_id, "title": s["title"]}


@router.delete("/api/agent/sessions/{session_id}")
async def delete_session(session_id: str, user_id: str | None = Query(default=None)) -> dict[str, Any]:
    uid = _uid(user_id)
    await store.delete(uid, _check_sid(session_id))
    try:
        await get_session_service().delete_session(app_name=config.APP_NAME, user_id=uid, session_id=session_id)
    except Exception:  # noqa: BLE001 — not in memory is fine
        pass
    return {"status": "ok"}


@router.get("/api/agent/mcp")
async def list_mcp() -> dict[str, Any]:
    return {"servers": []}


@router.get("/api/workflow/{session_id}")
async def get_workflow(session_id: str, user_id: str | None = Query(default=None)) -> dict[str, Any]:
    s = await store.get(_uid(user_id), _check_sid(session_id))
    return {"workflow": (s or {}).get("workflow") or normalize_workflow(None)}


class Attachment(BaseModel):
    name: str = ""
    mime_type: str = ""
    data_base64: str = ""


class StreamBody(BaseModel):
    session_id: str = ""
    user_id: str | None = None
    message: str = ""
    attachments: list[Attachment] = Field(default_factory=list)
    graph_selection: str = ""  # id of the entity the user clicked in the graph


@router.post("/api/agent/stream")
async def stream_turn(body: StreamBody) -> StreamingResponse:
    uid = _uid(body.user_id)
    sid = body.session_id.strip() or new_session_id()
    _check_sid(sid)
    prompt = body.message.strip()
    if not prompt and not body.attachments:
        raise HTTPException(status_code=400, detail="Mesajul nu poate fi gol.")
    return StreamingResponse(
        _turn(uid, sid, prompt, body.attachments, _graph_selection(body.graph_selection)),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no", "Connection": "keep-alive"},
    )


def _graph_selection(node_id: str) -> dict[str, str] | None:
    """The clicked entity, with name and type from the graph itself; None when the id is not in it."""
    kg = get_kg()
    node = kg.nodes.get(node_id.strip())
    return {"id": node["id"], "label": kg.name(node["id"]), "type": node["type"]} if node else None


async def _turn(uid: str, sid: str, prompt: str, attachments: list[Attachment], selection: dict[str, str] | None = None):
    from google.adk.agents.run_config import RunConfig, StreamingMode
    from google.genai import types

    start = time.perf_counter()
    turn_id = f"turn-{uuid.uuid4().hex[:8]}"
    now_iso = dt.datetime.now(dt.UTC).isoformat()
    yield _sse({"type": "start", "turn_id": turn_id, "session_id": sid})

    thoughts = streamed = final_text = ""
    tool_log: list[dict[str, Any]] = []
    started: dict[str, float] = {}
    talents: list[dict[str, Any]] = []
    youtube: dict[str, Any] | None = None
    instagram: dict[str, Any] | None = None
    dossier: dict[str, Any] | None = None
    artifacts: list[dict[str, Any]] = []
    citations: list[dict[str, str]] = []
    graph_focus: dict[str, Any] | None = None
    workflow: dict[str, Any] | None = None
    try:
        persisted = await store.get(uid, sid, create=True)
        prefix = await _ensure_adk_session(uid, sid, persisted)
        if selection:
            prefix += (f"[Context UI: utilizatorul are selectat în graf {selection['label']} ({selection['type']}, id {selection['id']}). "
                       "Dacă mesajul nu numește altă entitate, la aceasta se referă.]\n\n")
        parts = [types.Part(text=f"{prefix}{prompt}")] if (prompt or prefix) else []
        for att in attachments:
            parts.extend(_attachment_parts(att.model_dump()))
        content = types.Content(role="user", parts=parts or [types.Part(text="")])
        run_config = RunConfig(streaming_mode=StreamingMode.SSE, max_llm_calls=config.MAX_LLM_CALLS)

        async for event in get_runner().run_async(user_id=uid, session_id=sid, new_message=content, run_config=run_config):
            gm = getattr(event, "grounding_metadata", None)
            for chunk in (getattr(gm, "grounding_chunks", None) or []) if gm else []:
                web = getattr(chunk, "web", None)
                if web and getattr(web, "uri", None) and all(c["url"] != web.uri for c in citations):
                    citations.append({"title": web.title or web.uri, "url": web.uri})
            if not event.content or not event.content.parts:
                continue
            for part in event.content.parts:
                if getattr(part, "thought", False) and part.text:
                    thoughts = thoughts + part.text if event.partial else (thoughts or part.text)
                    yield _sse({"type": "thought", "delta": part.text, "text": thoughts})
                    continue
                fc = getattr(part, "function_call", None)
                if fc is not None and not event.partial:
                    cid = fc.id or f"fc-{uuid.uuid4().hex[:6]}"
                    started[cid] = time.perf_counter()
                    entry = {"id": cid, "name": fc.name, **_describe(fc.name), "args": dict(fc.args or {}), "status": "running", "started_at": time.time()}
                    tool_log.append(entry)
                    yield _sse({"type": "tool_call", "tool": entry})
                    continue
                fr = getattr(part, "function_response", None)
                if fr is not None and not event.partial:
                    cid, name = fr.id or "", fr.name or "tool"
                    resp = fr.response if isinstance(fr.response, dict) else {"result": str(fr.response)}
                    is_err = resp.get("status") == "error" or bool(resp.get("error_message"))
                    t0 = started.get(cid)
                    # By id first: calls to the same tool can run in parallel and finish in any order.
                    entry = next((e for e in tool_log if cid and e["id"] == cid), None) or next(
                        (e for e in reversed(tool_log) if e["name"] == name and e["status"] == "running"), None)
                    ui_items = drain_ui(sid, cid or None)
                    turn_talents, turn_artifacts = [], []
                    for it in ui_items:
                        ui = it.get("ui") or {}
                        turn_talents += ui.get("talents") or []
                        turn_artifacts += [{**a, "created_at": now_iso} for a in ui.get("artifacts") or []]
                    touched = next((it["ui"]["graph_focus"] for it in reversed(ui_items) if (it.get("ui") or {}).get("graph_focus")), None)
                    if entry is not None:
                        if touched:  # what this step looked at, so the UI can replay it on the graph
                            entry["graph_focus"] = {k: touched.get(k) for k in ("nodes", "primary", "conflicts", "mode", "label", "notes", "stops")}
                        entry.update(
                            status="error" if is_err else "done",
                            duration_ms=int((time.perf_counter() - t0) * 1000) if t0 else None,
                            summary=_summarize(name, resp),
                            # Email and feedback text is private: it is shown in the turn, never written to the session file.
                            response_preview="[conținut privat: nesalvat]" if name in PRIVATE_TOOLS else json.dumps(resp, ensure_ascii=False, default=str)[:3000],
                        )
                    artifacts += turn_artifacts
                    yield _sse({"type": "tool_result", "id": cid, "name": name, "status": "error" if is_err else "done",
                                "duration_ms": entry.get("duration_ms") if entry else None, "summary": _summarize(name, resp),
                                "listings": [], "artifacts": turn_artifacts, "tool": entry})
                    for it in ui_items:
                        ui = it.get("ui") or {}
                        if it.get("workflow"):
                            workflow = normalize_workflow(it["workflow"])
                            yield _sse({"type": "workflow_state", "workflow": workflow})
                        if ui.get("talents"):
                            talents = ui["talents"]
                            yield _sse({"type": "talents", "talents": talents})
                        if ui.get("youtube_candidates"):
                            youtube = ui["youtube_candidates"]
                            yield _sse({"type": "youtube_candidates", "radar": youtube})
                        if ui.get("instagram_candidates"):
                            instagram = ui["instagram_candidates"]
                            yield _sse({"type": "instagram_candidates", "radar": instagram})
                        if ui.get("dossier"):
                            dossier = ui["dossier"]
                            yield _sse({"type": "dossier", "dossier": dossier})
                        if ui.get("graph_focus"):
                            graph_focus = ui["graph_focus"]
                            yield _sse({"type": "graph_focus", "focus": graph_focus})
                    continue
            text = "".join(p.text for p in event.content.parts if not getattr(p, "thought", False) and getattr(p, "text", None))
            if event.partial and text:
                streamed += text
                yield _sse({"type": "text_delta", "delta": text, "text": streamed})
            elif event.is_final_response() and text.strip():
                final_text = text.strip()
                streamed = ""
                yield _sse({"type": "text_final", "text": final_text})

        if not final_text and streamed.strip():
            final_text = streamed.strip()
        # Anything queued but not matched to a response (should not happen) still reaches the UI.
        for it in drain_ui(sid):
            if it.get("workflow"):
                workflow = normalize_workflow(it["workflow"])
        sess = await get_session_service().get_session(app_name=config.APP_NAME, user_id=uid, session_id=sid)
        if sess is not None and sess.state.get("wbt"):
            workflow = normalize_workflow(sess.state["wbt"])
        user_rec = {"id": f"{turn_id}-u", "role": "user", "text": prompt,
                    "attachments": [{"name": a.name, "mime_type": a.mime_type} for a in attachments],
                    "graph_selection": selection, "timestamp": now_iso}
        agent_rec = {
            "id": f"{turn_id}-a", "role": "assistant", "text": final_text or "Am terminat pașii solicitați.", "thoughts": thoughts,
            "tool_calls": tool_log, "listings": [], "talents": talents, "youtube_candidates": youtube, "instagram_candidates": instagram, "dossier": dossier, "artifacts": artifacts, "citations": citations,
            "graph_focus": graph_focus, "workflow": workflow, "duration_ms": int((time.perf_counter() - start) * 1000),
            "timestamp": dt.datetime.now(dt.UTC).isoformat(),
        }
        saved = await store.append_turn(uid, sid, user_rec, agent_rec, workflow=workflow, talents=talents, artifacts=artifacts)
        yield _sse({"type": "done", "session_id": sid, "session_title": saved.get("title"), "message": agent_rec, "workflow": saved["workflow"]})
    except Exception as exc:  # noqa: BLE001
        logger.exception("Turn failed for %s/%s", uid, sid)
        msg = str(exc)
        if "max_llm_calls" in msg or "LlmCallsLimitExceeded" in type(exc).__name__:
            msg = "Am atins limita de pași pentru un singur mesaj. Scrie „continuă” ca să reiau de unde am rămas."
        yield _sse({"type": "error", "error": msg})
    finally:
        drain_ui(sid)


# ── Graph & exports ─────────────────────────────────────────────────────────


@lru_cache(maxsize=1)
def _graph_bytes() -> bytes:
    return json.dumps(get_kg().ui_payload(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")


@router.get("/api/graph")
async def graph() -> Response:
    return Response(_graph_bytes(), media_type="application/json", headers={"Cache-Control": "max-age=300"})


@router.get("/api/graph/node/{node_id:path}")
async def graph_node(node_id: str) -> dict[str, Any]:
    d = get_kg().node_detail(node_id)
    if d is None:
        raise HTTPException(status_code=404, detail="Entitate necunoscută.")
    return d


_DATA_URI = re.compile(r"^data:(image/[a-z+.-]+);base64,(.+)$", re.S)


@router.get("/api/graph/pic/{node_id:path}")
async def graph_pic(node_id: str) -> Response:
    raw = get_kg().pics.get(node_id)
    m = _DATA_URI.match(raw or "")
    if not m:
        raise HTTPException(status_code=404, detail="Fără imagine.")
    return Response(base64.b64decode(m.group(2)), media_type=m.group(1), headers={"Cache-Control": "max-age=86400"})


_EMBEDDED_PIC = re.compile(r'"([^"\\]+)": ?"data:image/[a-z+.-]+;base64,[A-Za-z0-9+/=]+"')


@lru_cache(maxsize=1)
def _graph_page(path: Path, mtime_ns: int, size: int) -> tuple[bytes, bytes, str]:
    """The page as served: (html, gzipped html, etag). Keyed on mtime and size, so a rebuilt page is read again.

    The file embeds every portrait, so that it also opens from disk. Here they become links to /api/graph/pic,
    read only when shown: base64 photos hardly compress and were most of the download.
    """
    pics = get_kg().pics

    def link(m: re.Match[str]) -> str:
        node_id = m.group(1)
        return f'"{node_id}":"/api/graph/pic/{quote(node_id)}"' if node_id in pics else m.group(0)

    html = _EMBEDDED_PIC.sub(link, path.read_text(encoding="utf-8")).encode("utf-8")
    return html, gzip.compress(html, 6, mtime=0), f'W/"{hashlib.sha256(html).hexdigest()[:32]}"'


@router.get("/graph/kg", include_in_schema=False)
@router.get("/graph/kg/", include_in_schema=False)
def graph_page(request: Request) -> Response:  # not async: the first request compresses the page, off the event loop
    """The knowledge-graph page rendered by pipelines/graph/build_kg3.py, with its portraits as links."""
    page = config.GRAPH_PAGE
    if not page.is_file():
        raise HTTPException(status_code=404, detail="Pagina grafului lipsește: rulează pipelines/graph/build_kg3.py --render-only.")
    st = page.stat()
    html, zipped, etag = _graph_page(page, st.st_mtime_ns, st.st_size)
    # no-cache: the browser asks each time (304 when unchanged), so a rebuilt graph shows up on reload.
    headers = {"Cache-Control": "no-cache", "ETag": etag, "Vary": "Accept-Encoding"}
    if cached := _not_modified(request, {k.lower(): v for k, v in headers.items()}):
        return cached
    if "gzip" in request.headers.get("accept-encoding", ""):
        return Response(zipped, media_type="text/html; charset=utf-8", headers={**headers, "Content-Encoding": "gzip"})
    return Response(html, media_type="text/html; charset=utf-8", headers=headers)


@router.get("/api/dossier/asset/{key}/{name}")
async def dossier_asset(key: str, name: str) -> FileResponse:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", key) or not re.fullmatch(r"[A-Za-z0-9_.-]+\.(png|jpe?g|webp|gif)", name):
        raise HTTPException(status_code=404, detail="Fișier necunoscut.")
    path = config.CAMPAIGNS_DIR / key / "report" / "images" / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Fișier necunoscut.")
    return FileResponse(path)


@router.get("/api/dossier/{kind}/{ref:path}")
async def dossier_view(kind: str, ref: str, format: str = "json") -> Response:
    from wbt_agent import dossier

    if kind not in ("campaign", "brand"):
        raise HTTPException(status_code=404, detail="Dosar necunoscut.")
    d = dossier.campaign_dossier(ref) if kind == "campaign" else dossier.brand_dossier(ref)
    if not d:
        raise HTTPException(status_code=404, detail="Dosar necunoscut.")
    if format == "md":
        name = re.sub(r"[^a-z0-9]+", "-", d["title"].lower()).strip("-") or "dosar"
        return Response(dossier.to_markdown(d), media_type="text/markdown; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="dosar-{name}.md"'})
    return Response(json.dumps(d, ensure_ascii=False, default=str), media_type="application/json")


@router.get("/api/exports/{name}")
async def export_file(name: str) -> FileResponse:
    m = re.fullmatch(r"[a-z0-9-]+\.(md|html|deck\.json)", name)
    if not m:
        raise HTTPException(status_code=404, detail="Fișier necunoscut.")
    path = config.EXPORTS_DIR / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Fișier necunoscut.")
    if m.group(1) == "html":  # the printable report: opened in the browser, saved as PDF from there
        return FileResponse(path, media_type="text/html; charset=utf-8", headers={"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src https: data:"})
    if m.group(1) == "deck.json":
        return FileResponse(path, media_type="application/json")
    return FileResponse(path, media_type="text/markdown; charset=utf-8", filename=name)


@router.get("/healthz")
async def healthz() -> dict[str, Any]:
    return {"status": "ok", "service": "wbt-agent", "model": config.MODEL}


# ── App & UI ────────────────────────────────────────────────────────────────


def create_app() -> FastAPI:
    app = FastAPI(title="WBT Influence Room agent", docs_url="/api/docs", openapi_url="/api/openapi.json")
    # Leaves event streams alone (text/event-stream is excluded), so answers still arrive as they are written.
    app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=6)
    app.include_router(router)
    from wbt_agent.radar_routes import router as radar_router

    app.include_router(radar_router)

    @app.get("/{path:path}", include_in_schema=False)
    async def spa(path: str, request: Request) -> Response:
        if path.startswith("api/"):
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        dist = config.UI_DIST.resolve()
        target = (dist / path).resolve()
        if path and target.is_file() and dist in target.parents:
            # Vite puts a content hash in the names under assets/: a new build has new names.
            hashed = target.parent == dist / "assets"
            return _cached_file(request, target, "public, max-age=31536000, immutable" if hashed else "no-cache")
        index = dist / "index.html"
        if index.is_file():
            return _cached_file(request, index, "no-cache")
        return JSONResponse({"detail": "UI neconstruit: rulează `npm run build` în agent/ sau folosește Vite (:3001)."}, status_code=404)

    return app


app = create_app()


def main() -> None:  # pragma: no cover
    import os

    import uvicorn

    uvicorn.run("wbt_agent.app:app", host="127.0.0.1", port=int(os.environ.get("PORT", "8090")))


if __name__ == "__main__":  # pragma: no cover
    main()
