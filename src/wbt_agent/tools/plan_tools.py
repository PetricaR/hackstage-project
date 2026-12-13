"""Steps 5–7 — Strategy, Campaign setup (content + PR), Management & reporting, and the export."""
from __future__ import annotations

import csv
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field

from wbt_agent import config
from wbt_agent.kg import get_kg
from wbt_agent.workflow import STEPS, get_workflow, set_step

UNKNOWN = {"", "unknown", "n/a", "none", "null"}
EXCLUSIVITY_LABEL = {"ok": "fără conflict în graf", "warning": "atenție: istoric mai vechi", "unverified": "neverificat", "conflict": "conflict"}


def _dump(items) -> list[dict]:
    return [i.model_dump() if isinstance(i, BaseModel) else dict(i) for i in (items or [])]


# ── 5. Strategy ─────────────────────────────────────────────────────────────


class Pillar(BaseModel):
    name: str = Field(description="Numele pilonului de comunicare")
    message: str = Field(description="Mesajul-cheie al pilonului")
    proof: Optional[str] = Field(None, description="Pe ce se sprijină (fapt din brief/graf), dacă există")


class ChannelChoice(BaseModel):
    channel: str = Field(description="Canalul: Instagram, TikTok, YouTube, evenimente, PR/media, OOH, retail etc.")
    in_scope: bool = Field(description="True dacă îl folosim, False dacă alegem conștient să NU-l folosim")
    role: str = Field(description="Rolul canalului în mix (sau motivul excluderii)")


class RoadmapItem(BaseModel):
    period: str = Field(description="Perioada (ex. „iunie 2027” sau „T3 2027”)")
    focus: str = Field(description="Ce urmărim în perioada asta")
    actions: list[str] = Field(default_factory=list, description="Acțiuni concrete")


def save_strategy(
    objectives: list[str],
    strategic_platform: str,
    pillars: list[Pillar],
    influencer_voice: str,
    channel_mix: list[ChannelChoice],
    roadmap: list[RoadmapItem],
    tool_context=None,
) -> dict[str, Any]:
    """Pas 5 (Communication & Influencer Marketing Strategy). Salvează strategia: obiective, platforma
    strategică, piloni, vocea brandului în influencer marketing, mixul MODULAR de canale (ce facem și ce nu)
    și roadmap-ul. Sprijină-te pe brief, audit, hartă și shortlist; nu inventa cifre.

    Args:
        objectives: Obiectivele de comunicare, măsurabile unde brief-ul permite.
        strategic_platform: Ideea/platforma strategică, într-o frază sau două.
        pillars: 2–4 piloni de comunicare.
        influencer_voice: Cum vorbește brandul prin creatori (ton, ce face și ce evită).
        channel_mix: Canalele alese și cele excluse conștient, cu rolul/motivul.
        roadmap: Etapele în timp.

    Returns:
        {"status", "step_status"}.
    """
    data = {
        "objectives": objectives,
        "strategic_platform": strategic_platform,
        "pillars": _dump(pillars),
        "influencer_voice": influencer_voice,
        "channel_mix": _dump(channel_mix),
        "roadmap": _dump(roadmap),
    }
    in_scope = [c["channel"] for c in data["channel_mix"] if c.get("in_scope")]
    set_step(tool_context, "strategy", status="done", summary=f"{len(data['pillars'])} piloni · canale: {', '.join(in_scope) or '—'}", data=data, merge=False)
    return {"status": "success", "step_status": "done"}


# ── 6. Campaign ─────────────────────────────────────────────────────────────


class Kpi(BaseModel):
    name: str = Field(description="KPI-ul (ex. reach, engagement rate, participanți, coduri introduse)")
    target: Optional[str] = Field(None, description="Ținta, doar dacă reiese din brief sau e marcată ca propunere")
    source: str = Field(description="Cum se măsoară (platformă, raport intern etc.)")


class Deliverable(BaseModel):
    talent: str = Field(description="Talentul (nume din shortlist) sau „brand”")
    content: str = Field(description="Ce livrează (ex. 2 reels + 3 stories, concert, piesă)")
    channel: str = Field(description="Canalul")
    timing: Optional[str] = Field(None, description="Când")


class PrAction(BaseModel):
    action: str = Field(description="Acțiunea PR/media (comunicat, eveniment de presă, parteneriat media, CSR)")
    target: str = Field(description="Cui se adresează")
    timing: Optional[str] = Field(None, description="Când")


def save_campaign_plan(
    campaign_name: str,
    kpis: list[Kpi],
    deliverables: list[Deliverable],
    content_types: list[str],
    calendar: list[RoadmapItem],
    pr_actions: Optional[list[PrAction]] = None,
    budget_split: Optional[str] = None,
    tool_context=None,
) -> dict[str, Any]:
    """Pas 6 (Target oriented campaign setup + Content creation + PR). Salvează planul campaniei.

    Args:
        campaign_name: Numele de lucru al campaniei.
        kpis: KPI-urile cu ținte (ținta lipsă = de stabilit cu brandul; nu inventa cifre).
        deliverables: Livrabilele pe talent din shortlist.
        content_types: Tipurile de conținut.
        calendar: Calendarul pe etape.
        pr_actions: Acțiunile PR/media, dacă sunt în mix.
        budget_split: Împărțirea bugetului, doar dacă bugetul e cunoscut din brief.

    Returns:
        {"status", "step_status"}.
    """
    data = {
        "campaign_name": campaign_name,
        "kpis": _dump(kpis),
        "deliverables": _dump(deliverables),
        "content_types": content_types,
        "calendar": _dump(calendar),
        "pr_actions": _dump(pr_actions),
        "budget_split": budget_split,
    }
    missing = [k["name"] for k in data["kpis"] if not k.get("target")]
    set_step(
        tool_context,
        "campaign",
        status="done",
        summary=f"{campaign_name} · {len(data['kpis'])} KPI · {len(data['deliverables'])} livrabile" + (f" · {len(missing)} ținte de stabilit" if missing else ""),
        data=data,
        merge=False,
    )
    # The report starts as the campaign's KPI targets with empty actuals.
    wf = get_workflow(tool_context)
    rep = dict(wf["steps"]["report"].get("data") or {})
    rep["tracking"] = [{"kpi": k["name"], "target": k.get("target"), "actual": None, "source": k.get("source")} for k in data["kpis"]]
    set_step(tool_context, "report", status="todo" if wf["steps"]["report"]["status"] == "todo" else None, data=rep, merge=False)
    return {"status": "success", "step_status": "done", "kpis_without_target": missing}


# ── 7. Management & report ─────────────────────────────────────────────────


def _read_csv(path: Path, limit: int = 40) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return [{k: v for k, v in r.items() if v and v.strip().lower() not in UNKNOWN} for r in rows[:limit]]


def _campaign_dir(key: str) -> Path | None:
    d = config.CAMPAIGNS_DIR / key
    return d if d.is_dir() and re.fullmatch(r"[A-Za-z0-9_-]+", key) else None


def campaign_report(campaign: Optional[str] = None, tool_context=None) -> dict[str, Any]:
    """Pas 7 (Management, optimizare & raportare).

    - Cu `campaign` = o campanie existentă (cheie ca MMB26-COKE-TOUR sau numele ei din graf): citește KPI-urile,
      conținutul și cronologia cercetate în data/campaigns/, plus talentele și agențiile din graf.
    - Fără `campaign`: raportul campaniei planificate în sesiune: ținte KPI și coloana „realizat” (goală până
      la log_result).

    Args:
        campaign: Cheia sau numele unei campanii existente. Lipsă = campania din sesiune.

    Returns:
        {"status", "kind": "existing"|"planned", ...}.
    """
    kg = get_kg()
    if not campaign:
        wf = get_workflow(tool_context)
        rep = wf["steps"]["report"].get("data") or {}
        tracking = rep.get("tracking") or []
        if not tracking:
            return {"status": "error", "error_message": "Nu există încă un plan de campanie cu KPI-uri (pasul 6)."}
        done = sum(1 for t in tracking if t.get("actual") not in (None, ""))
        set_step(tool_context, "report", status="done" if done else "running", summary=f"{done}/{len(tracking)} KPI raportați")
        return {"status": "success", "kind": "planned", "tracking": tracking, "log": rep.get("log", []), "available_campaigns": _available()}

    key = campaign if _campaign_dir(campaign) else None
    cid = None
    if not key:
        cid = kg.resolve(campaign, "campaign")
        key = kg.props(cid).get("campaign_key") if cid else None
    else:
        cid = next((n for n in kg.nodes if kg.props(n).get("campaign_key") == key), None)
    d = _campaign_dir(key) if key else None
    out: dict[str, Any] = {"status": "success", "kind": "existing", "campaign_key": key, "campaign_id": cid, "name": kg.name(cid) if cid else campaign}
    if cid:
        out["graph"] = {
            "brands": [kg.name(e["o"]) for e in kg.out[cid] if e["pred"] == "FOR_BRAND"],
            "talents": [kg.name(e["s"]) for e in kg.inn[cid] if e["pred"] == "PARTICIPATED_IN"],
            "credits": [kg.name(e["s"]) for e in kg.inn[cid] if e["pred"] == "CREDITED_ON"],
            "festivals": [kg.name(e["o"]) for e in kg.out[cid] if e["pred"] == "ACTIVATED_AT"],
            "recognition": kg.props(cid).get("recognition"),
            "year": kg.props(cid).get("year"),
        }
    if d:
        data = d / "data"
        content = _read_csv(data / "content.csv", 200)
        out["kpis"] = _read_csv(data / "kpis.csv")
        out["timeline"] = _read_csv(data / "timeline.csv")
        out["content"] = {
            "n_items": len(content),
            "by_platform": _count(content, "platform"),
            "with_views": sum(1 for c in content if c.get("views")),
            "items": [{k: c.get(k) for k in ("platform", "creator_id", "format", "publication_date", "content_url", "views", "likes")} for c in content[:15]],
        }
        out["gaps"] = _read_csv(data / "gaps.csv", 15)
        rep_md = d / "report" / "report.md"
        out["research_report"] = str(rep_md.relative_to(config.ROOT)) if rep_md.exists() else None
    elif not cid:
        return {"status": "not_found", "campaign": campaign, "available_campaigns": _available()}
    else:
        out["note"] = "Campania e în graf, dar nu are cercetare în data/campaigns/: raportul are doar ce știe graful."
    if tool_context is not None:
        set_step(tool_context, "report", status="done", summary=f"Raport {out['name']}", data={"existing": {k: v for k, v in out.items() if k != 'status'}})
    if cid:
        nodes = [cid, *[e["o"] for e in kg.out[cid]], *[e["s"] for e in kg.inn[cid]]]
        from wbt_agent.notes import campaign_notes
        from wbt_agent.workflow import focus

        out["_ui"] = {"graph_focus": focus(nodes, kg.subgraph_edges(nodes), mode="brand", label=f"Campanie · {out['name']}", primary=[cid],
                                             notes=campaign_notes(kg, cid))}
    return out


def _count(rows: list[dict], key: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for r in rows:
        out[r.get(key) or "?"] = out.get(r.get(key) or "?", 0) + 1
    return out


def _available() -> list[dict[str, str]]:
    path = config.CAMPAIGNS_DIR / "campaigns.csv"
    rows = _read_csv(path) if path.exists() else []
    keys = {p.name for p in config.CAMPAIGNS_DIR.iterdir() if p.is_dir()} if config.CAMPAIGNS_DIR.exists() else set()
    return [{"key": r.get("campaign_id", ""), "title": r.get("campaign_title", ""), "brand": r.get("brand", ""), "researched": r.get("campaign_id") in keys} for r in rows]


def log_result(kpi: str, actual: str, source: str, note: Optional[str] = None, tool_context=None) -> dict[str, Any]:
    """Înregistrează o valoare realizată pentru un KPI al campaniei din sesiune (raportată de utilizator).

    Args:
        kpi: Numele KPI-ului (ca în planul de campanie).
        actual: Valoarea realizată, exact cum a dat-o utilizatorul.
        source: De unde vine cifra (ex. „Instagram Insights, 15 iulie”).
        note: Observație sau optimizare propusă.

    Returns:
        {"status", "tracking"}.
    """
    wf = get_workflow(tool_context)
    rep = dict(wf["steps"]["report"].get("data") or {})
    tracking = list(rep.get("tracking") or [])
    row = next((t for t in tracking if t["kpi"].strip().lower() == kpi.strip().lower()), None)
    if row is None:
        row = {"kpi": kpi, "target": None, "actual": None, "source": None}
        tracking.append(row)
    row.update({"actual": actual, "source": source})
    rep["tracking"] = tracking
    rep.setdefault("log", []).append({"kpi": kpi, "actual": actual, "source": source, "note": note, "at": datetime.now(UTC).isoformat(timespec="seconds")})
    done = sum(1 for t in tracking if t.get("actual") not in (None, ""))
    set_step(tool_context, "report", status="done" if done == len(tracking) else "running", summary=f"{done}/{len(tracking)} KPI raportați", data=rep, merge=False)
    return {"status": "success", "tracking": tracking}


# ── Export ─────────────────────────────────────────────────────────────────


def _md_value(v: Any, indent: int = 0) -> str:
    pad = "  " * indent
    if isinstance(v, dict):
        return "\n".join(f"{pad}- **{k}**: {_md_value(x, indent + 1).lstrip() if not isinstance(x, (dict, list)) else chr(10) + _md_value(x, indent + 1)}" for k, x in v.items() if x not in (None, "", [], {}))
    if isinstance(v, list):
        return "\n".join(f"{pad}- {_md_value(x, indent + 1).lstrip()}" if not isinstance(x, (dict, list)) else _md_value(x, indent) for x in v)
    return f"{pad}{v}"


def render_markdown(wf: dict[str, Any]) -> str:
    kg = get_kg()
    lines = [f"# Plan Influence Room · {wf.get('brand') or 'brand'}", "", f"_Generat {datetime.now(UTC).strftime('%Y-%m-%d %H:%M')} UTC · WBT Influence Room_", ""]
    for sid, title, module in STEPS:
        st = wf["steps"][sid]
        lines += [f"## {title}", f"_{module} · {st['status']}_", ""]
        if st.get("summary"):
            lines += [st["summary"], ""]
        data = st.get("data") or {}
        if sid == "brief" and data.get("extraction"):
            ext = {k: v for k, v in data["extraction"].items() if k not in ("open_questions", "brand_in_graph", "brand_id")}
            lines += [_md_value(ext), ""]
        elif sid == "audit" and data.get("kg"):
            a = data["kg"]
            lines += [
                f"- Categorie: {a.get('category')} / {a.get('subcategory')}",
                *(["- Client WBT: apare în graf, de confirmat intern"] if a.get("wbt_client") else []),
                f"- Campanii: {', '.join(c['name'] for c in a.get('campaigns', [])) or '—'}",
                f"- Talente: {', '.join(t['name'] for t in a.get('talents', [])[:10]) or '—'}",
                f"- Agenții: {', '.join(x['name'] for x in a.get('agencies', [])) or '—'}",
                f"- Competitori activi: {', '.join(c['name'] for c in a.get('competitors', [])) or '—'}",
                "",
            ]
        elif sid == "talents" and (data.get("cards") or data.get("shortlist")):
            if data.get("cards"):
                lines += ["| Talent | Scor | Branduri | Exclusivitate |", "|---|---|---|---|"]
            for c in data.get("cards", []):
                ex = c.get("exclusivity", {})
                lines.append(f"| {c['name']} | {c.get('score')} | {', '.join(c.get('brands', [])[:4])} | {EXCLUSIVITY_LABEL.get(ex.get('status'), ex.get('status'))} |")
            for c in data.get("excluded", []):
                lines.append(f"| ~~{c['name']}~~ | {c.get('score')} | {', '.join(c.get('brands', []))} | conflict |")
            if data.get("shortlist"):
                ext = data.get("external") or {}
                where = {i: "Instagram" if i.startswith("instagram:") else "YouTube" for i in ext}
                lines += ["", f"**Shortlist:** {', '.join(ext[i]['name'] + f' ({where[i]}, din afara rosterului, de contactat)' if i in ext else kg.name(i) for i in data['shortlist'])}"]
                if ext:
                    for site in sorted(set(where.values()), reverse=True):
                        lines += ["", f"_Talente externe găsite cu Talent Scouting {site}: scoruri calculate de WBT din date publice {site}, nu de {site}._"]
                    lines += [*[f"- [{x['name']}]({x['url']})" for x in ext.values()]]
            lines.append("")
        elif data and sid != "report":
            lines += [_md_value({k: v for k, v in data.items() if k not in ("kg",)}), ""]
        elif sid == "report" and data.get("tracking"):
            lines += ["| KPI | Țintă | Realizat | Sursă |", "|---|---|---|---|"]
            lines += [f"| {t['kpi']} | {t.get('target') or 'de stabilit'} | {t.get('actual') or '—'} | {t.get('source') or ''} |" for t in data["tracking"]]
            lines.append("")
        if st.get("open_questions"):
            lines += ["**De clarificat:**", *[f"- {q}" for q in st["open_questions"]], ""]
        if st.get("notes"):
            lines += [st["notes"], ""]
    return "\n".join(lines)


def export_deliverable(tool_context=None) -> dict[str, Any]:
    """Exportă tot planul (toți pașii) ca document Markdown descărcabil. Dă utilizatorului linkul.

    Returns:
        {"status", "url", "title"}.
    """
    wf = get_workflow(tool_context)
    md = render_markdown(wf)
    config.EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    sid = getattr(getattr(tool_context, "session", None), "id", "local")
    stem = re.sub(r"[^a-z0-9]+", "-", (wf.get("brand") or "plan").lower()).strip("-") or "plan"
    name = f"{stem}-{sid[-8:]}-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}.md"
    (config.EXPORTS_DIR / name).write_text(md, encoding="utf-8")
    url = f"/api/exports/{name}"
    return {
        "status": "success",
        "url": url,
        "title": f"Plan Influence Room · {wf.get('brand') or ''}".strip(" ·"),
        "_ui": {"artifacts": [{"title": f"Plan Influence Room · {wf.get('brand') or 'brand'} (.md)", "url": url, "kind": "file", "tool": "export_deliverable"}]},
    }
