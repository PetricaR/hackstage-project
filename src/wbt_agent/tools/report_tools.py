"""Client-ready report exports: PDF (printable HTML), PowerPoint and Google Slides, from one facts ledger."""
from __future__ import annotations

from typing import Any, Optional

from wbt_agent import config, exports, facts
from wbt_agent.workflow import get_workflow


def export_report(campaign: Optional[str] = None, tool_context=None) -> dict[str, Any]:
    """Exportă raportul unei campanii pentru client: PDF (pagină A4 de tipărit / salvat ca PDF) și o
    prezentare care se deschide ca PowerPoint sau direct în Google Slides. Toate formatele au aceleași cifre
    ca în chat (același set de fapte). Dacă verdictul e blocat, raportul scrie „Dovezi insuficiente”.

    Args:
        campaign: Cheia sau numele unei campanii cercetate (ex. MMB26-LIDL-COOK). Lipsă = campania din sesiune.

    Returns:
        {"status", "pdf_url", "deck_url", "verdict"}. Dă utilizatorului linkurile; cardurile apar și în chat.
    """
    f = facts.researched_campaign(campaign) if campaign else (facts.session_campaign(get_workflow(tool_context)) if tool_context is not None else None)
    if not f:
        return {"status": "not_found" if campaign else "error", "campaign": campaign,
                "error_message": None if campaign else "Nu există o campanie în sesiune: dă cheia unei campanii cercetate."}
    urls = exports.write(f)
    title = f"Raport · {f['name']}"
    return {
        "status": "success", "pdf_url": urls["html"], "deck_url": urls["deck"], "verdict": f["verdict"]["status"],
        "_ui": {"artifacts": [
            {"title": f"{title} (PDF)", "url": urls["html"], "kind": "pdf", "tool": "export_report"},
            {"title": f"{title} (prezentare)", "url": urls["deck"], "kind": "deck", "tool": "export_report",
             "google_client_id": config.GOOGLE_CLIENT_ID or None},
        ]},
    }


def open_dossier(campaign: Optional[str] = None, brand: Optional[str] = None, tool_context=None) -> dict[str, Any]:
    """Deschide în panoul din dreapta dosarul unei campanii (rezumat, eficiență, cercetarea Deep Research,
    echipa, premii, feedback confirmat, lipsuri, surse) sau al unui brand (campanii, agenții, talente,
    competitori, conflicte, feedback, briefuri din sesiuni). Din dosar, un click pe o entitate o arată în graf.

    Args:
        campaign: Cheia sau numele campaniei (ex. MMB26-LIDL-COOK).
        brand: Brandul, pentru dosarul de brand.

    Returns:
        {"status", "kind", "id", "title", "chapters": [titluri]}.
    """
    from wbt_agent import dossier

    d = dossier.campaign_dossier(campaign) if campaign else dossier.brand_dossier(brand) if brand else None
    if not d:
        return {"status": "not_found", "campaign": campaign, "brand": brand}
    ref = {"kind": d["kind"], "id": d["id"], "title": d["title"]}
    from wbt_agent.kg import get_kg
    from wbt_agent.workflow import focus

    return {"status": "success", **ref, "chapters": [c["title"] for c in d["chapters"]],
            "_ui": {"dossier": ref, "graph_focus": focus([d["node_id"]], mode="brand", label=f"Dosar · {d['title']}", primary=[d["node_id"]])}
            if d["node_id"] in get_kg().nodes else {"dossier": ref}}
