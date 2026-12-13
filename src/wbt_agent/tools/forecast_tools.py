"""Pre-launch views estimate for the campaign's deliverables (step Campanie)."""
from __future__ import annotations

from typing import Any, Optional

from wbt_agent import forecast as fc
from wbt_agent.tools.plan_tools import Deliverable
from wbt_agent.workflow import get_workflow, set_step


def forecast_campaign(deliverables: Optional[list[Deliverable]] = None, tool_context=None) -> dict[str, Any]:
    """Estimează vizualizările livrabilelor înainte de lansare, din istoricul fiecărui creator.

    Args:
        deliverables: Livrabilele de estimat; fără ele, cele din planul campaniei din sesiune.

    Returns:
        {"status", "items": [{talent, platform, format, posts, p25, estimate, p75, n}], "skipped", "total",
         "method", "evaluation"}. Cifrele sunt pentru tot livrabilul (estimarea × numărul de postări).
    """
    wf = get_workflow(tool_context) if tool_context is not None else None
    if deliverables:
        items = [d.model_dump() if hasattr(d, "model_dump") else dict(d) for d in deliverables]
    else:
        items = ((wf or {}).get("steps", {}).get("campaign", {}).get("data") or {}).get("deliverables") or []
    if not items:
        return {"status": "error", "error_message": "Nu am livrabile de estimat: salvează întâi planul campaniei sau dă livrabilele."}
    f = fc.forecast(items)
    if wf is not None:
        rep = dict(wf["steps"]["report"].get("data") or {})
        rep["forecast"] = f
        set_step(tool_context, "report", data=rep, merge=False)
    ev = f["evaluation"]
    cmp = f["model_comparison"]
    return {
        "status": "success" if f["items"] else "no_estimate",
        "items": [{k: x[k] for k in ("talent", "platform", "format", "posts", "p25", "estimate", "p75", "n")} for x in f["items"]],
        "skipped": f["skipped"],
        "total": f["total"],
        "method": f["method"],
        "evaluation": (f"Verificat pe {ev['n']} postări nevăzute de la {ev['creators']} creatori: {ev['in_range'] * 100:.0f}% au căzut în interval, "
                       f"eroarea mediană {ev['median_abs_pct_error'] * 100:.0f}%." if ev.get("n") else "Metoda nu a putut fi verificată pe date."),
        "model_comparison": cmp["summary"] if cmp else None,
        "note": "Totalul P25–P75 e suma intervalelor pe livrabile, nu un interval statistic al totalului.",
    }
