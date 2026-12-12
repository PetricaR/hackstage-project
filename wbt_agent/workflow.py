"""The Influence Room workflow: seven steps, their state, and what tools hand to the UI.

The workflow lives in the ADK session state under "wbt" and, between turns, in the session
file (store.py), which is the source of truth: an ADK session lost on restart is rebuilt from it.

Tools return `_ui` payloads (graph focus, talent cards). `after_tool` takes them out of the
response before the model sees it and queues them per function call for the SSE stream.
"""
from __future__ import annotations

import copy
from collections import defaultdict
from typing import Any

STEPS: list[tuple[str, str, str]] = [
    ("brief", "Brief", "Brief structurat"),
    ("audit", "Audit", "Communication Auditing"),
    ("influence_map", "Hartă de influență", "Influence Map Model"),
    ("talents", "Talente", "Influencer Mapping"),
    ("strategy", "Strategie", "Communication & Influencer Marketing Strategy"),
    ("campaign", "Campanie", "Campaign setup · Content · PR"),
    ("report", "Raport", "Management, optimizare & raportare"),
]
STEP_IDS = [s[0] for s in STEPS]
STATUSES = {"todo", "running", "needs_input", "done", "skipped"}


def empty_workflow() -> dict[str, Any]:
    return {
        "brand": None,
        "brand_id": None,
        "steps": {
            sid: {"id": sid, "title": title, "module": module, "status": "todo", "summary": "", "data": None, "open_questions": [], "notes": ""}
            for sid, title, module in STEPS
        },
    }


def normalize_workflow(wf: dict | None) -> dict[str, Any]:
    base = empty_workflow()
    if not isinstance(wf, dict):
        return base
    base["brand"], base["brand_id"] = wf.get("brand"), wf.get("brand_id")
    for sid in STEP_IDS:
        base["steps"][sid].update((wf.get("steps") or {}).get(sid) or {})
    return base


def get_workflow(tool_context) -> dict[str, Any]:
    return normalize_workflow(copy.deepcopy(tool_context.state.get("wbt")))


def save_workflow(tool_context, wf: dict[str, Any]) -> None:
    # Reassigning the key is what records the change in the event's state delta.
    tool_context.state["wbt"] = wf


def set_step(
    tool_context,
    step: str,
    *,
    status: str | None = None,
    summary: str | None = None,
    data: Any = None,
    merge: bool = True,
    open_questions: list[str] | None = None,
    notes: str | None = None,
) -> dict[str, Any]:
    wf = get_workflow(tool_context)
    st = wf["steps"][step]
    if status:
        st["status"] = status
    if summary is not None:
        st["summary"] = summary
    if data is not None:
        st["data"] = {**(st.get("data") or {}), **data} if merge and isinstance(data, dict) else data
    if open_questions is not None:
        st["open_questions"] = open_questions
    if notes is not None:
        st["notes"] = notes
    save_workflow(tool_context, wf)
    return wf


def next_step(wf: dict[str, Any]) -> str | None:
    for sid in STEP_IDS:
        if wf["steps"][sid]["status"] in ("todo", "running", "needs_input"):
            return sid
    return None


def progress_line(wf: dict[str, Any]) -> str:
    """A compact recap of the workflow, for the model at the start of a turn."""
    parts = []
    for sid, title, _ in STEPS:
        st = wf["steps"][sid]
        q = f" ({len(st['open_questions'])} întrebări deschise)" if st.get("open_questions") else ""
        s = f"- {title} [{sid}]: {st['status']}{q}"
        if st.get("summary"):
            s += f" — {st['summary'][:300]}"
        parts.append(s)
    head = f"Brand activ: {wf.get('brand') or 'nestabilit'}" + (f" ({wf['brand_id']})" if wf.get("brand_id") else "")
    nxt = next_step(wf)
    return head + "\n" + "\n".join(parts) + (f"\nUrmătorul pas: {nxt}" if nxt else "\nToți pașii sunt încheiați.")


# ── UI side channel ─────────────────────────────────────────────────────────

_UI_QUEUE: dict[str, list[dict[str, Any]]] = defaultdict(list)


def _session_id(tool_context) -> str:
    try:
        return tool_context.session.id
    except Exception:  # noqa: BLE001
        return "_"


def after_tool(tool, args, tool_context, tool_response):
    """ADK after_tool_callback: strip `_ui`, queue it with a workflow snapshot."""
    if not isinstance(tool_response, dict):
        return None
    ui = tool_response.pop("_ui", None)
    wf = tool_context.state.get("wbt")
    _UI_QUEUE[_session_id(tool_context)].append(
        {"call_id": tool_context.function_call_id, "tool": getattr(tool, "name", ""), "ui": ui or {}, "workflow": copy.deepcopy(wf) if wf else None}
    )
    return tool_response


def drain_ui(session_id: str, call_id: str | None = None) -> list[dict[str, Any]]:
    q = _UI_QUEUE.get(session_id) or []
    if call_id is None:
        items, _UI_QUEUE[session_id] = q, []
        return items
    taken = [x for x in q if x["call_id"] == call_id]
    _UI_QUEUE[session_id] = [x for x in q if x["call_id"] != call_id]
    return taken


def focus(nodes: list[str], edges: list[dict] | None = None, *, mode: str, label: str, conflicts: list[dict] | None = None, primary: list[str] | None = None,
          notes: dict[str, Any] | None = None) -> dict[str, Any]:
    """`notes` comes from wbt_agent.notes: what was found at each node, and where the replay pauses."""
    seen, ordered = set(), []
    for n in nodes:
        if n and n not in seen:
            seen.add(n)
            ordered.append(n)
    return {"nodes": ordered, "edges": edges or [], "conflicts": conflicts or [], "mode": mode, "label": label, "primary": primary or [], **(notes or {})}
