"""Dossiers: everything known about one campaign or one brand, as chapters of Markdown.

A campaign dossier puts the facts ledger (facts.py) next to the Deep Research report (report/report.md),
the team, awards, confirmed feedback, gaps and sources. A brand dossier gathers its campaigns, agencies,
talents, competitors, exclusivity conflicts, feedback and the briefs of past sessions.

Entities are links of the form [Name](#node=<id>): the UI's dossier panel turns them into graph focus.
Feedback is private, so a dossier that contains it is served only by the local API (never written to git).
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

from wbt_agent import config, exports, facts
from wbt_agent.kg import get_kg


def _node(nid: str | None, name: str | None = None) -> str:
    kg = get_kg()
    label = (name or (kg.name(nid) if nid else "") or "").replace("[", "(").replace("]", ")")
    return f"[{label}](#node={nid})" if nid and nid in kg.nodes else label


def _md_table(cols: list[str], rows: list[list[Any]]) -> str:
    def cell(v: Any) -> str:
        return str("" if v is None else v).replace("|", "\\|").replace("\n", " ")

    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols), *("| " + " | ".join(cell(x) for x in r) + " |" for r in rows)])


def _research(key: str | None) -> str | None:
    """The Deep Research report, with its title dropped and its headings moved one level down."""
    if not key:
        return None
    p = config.CAMPAIGNS_DIR / key / "report" / "report.md"
    if not p.exists():
        return None
    text = p.read_text(encoding="utf-8")
    text = re.sub(r"\A#\s+[^\n]*\n", "", text)
    text = re.sub(r"^(#{1,4})\s", lambda m: "#" * min(6, len(m.group(1)) + 2) + " ", text, flags=re.M)
    # Images are served next to the dossier; anything else that looks like a local path is left as text.
    text = re.sub(r"!\[([^\]]*)\]\((?:\./)?images/([^)\s]+)\)", lambda m: f"![{m.group(1)}](/api/dossier/asset/{key}/{m.group(2)})", text)
    return text.strip()


def _sources(key: str | None, limit: int = 40) -> list[list[str]]:
    if not key:
        return []
    p = config.CAMPAIGNS_DIR / key / "data" / "sources.csv"
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows[:limit]:
        url = r.get("url") or ""
        title = (r.get("title") or url).replace("[", "(").replace("]", ")")
        out.append([f"[{title}]({url})" if url.startswith("http") else title, r.get("publisher") or "", r.get("publication_date") or "", r.get("confidence") or ""])
    return out


def campaign_dossier(campaign: str) -> dict[str, Any] | None:
    f = facts.researched_campaign(campaign)
    if not f:
        return None
    kg = get_kg()
    cid, key = f["campaign_id"], f.get("campaign_key")
    c, k, v = f["content"], f["kpis"], f["verdict"]
    chapters: list[dict[str, str]] = []

    summary = [f"**{'Dovezi insuficiente' if v.get('locked') else 'Verdict'}:** {v.get('text')}", "",
               _md_table(["Indicator", "Valoare"], [
                   ["Vizualizări măsurate", f"{exports.fmt_int(c.get('reach_total'))} ({c.get('n_with_views', 0)} postări)"],
                   ["Postări confirmate", f"{c.get('n_confirmed', 0)}" + (f" (+{c['n_inferred']} deduse)" if c.get("n_inferred") else "")],
                   ["Față de normalul creatorului", f"{exports.fmt_lift(c.get('median_lift'))} ({c.get('n_with_baseline', 0)} postări cu reper)"],
                   ["Premii", len(f.get("awards", []))],
                   ["Perioada", f"{c['period'].get('start') or '?'} – {c['period'].get('end') or '?'}" + ("" if c["period"].get("exact") else f" ({c['period'].get('why_not_exact')})")],
               ])]
    chapters.append({"id": "rezumat", "title": "Rezumat", "markdown": "\n".join(summary)})

    team = [f"**Brand:** {', '.join(_node(b['id'], b['name']) for b in f['brands']) or '—'}"]
    agencies = [e["s"] for e in kg.inn.get(cid, []) if e["pred"] == "CREDITED_ON"]
    talents = [e["s"] for e in kg.inn.get(cid, []) if e["pred"] == "PARTICIPATED_IN"]
    team.append(f"**Agenții și companii creditate:** {', '.join(_node(a) for a in agencies) or '—'}")
    team.append(f"**Talente:** {', '.join(_node(t) for t in talents) or '—'}")
    chapters.append({"id": "echipa", "title": "Echipa", "markdown": "\n\n".join(team)})

    eff = []
    if k["targets"]:
        eff += ["#### Țintă față de realizat", _md_table(["KPI", "Țintă", "Realizat", "Atins"], [
            [t["kpi"], f"{t['value']} {t.get('unit') or ''}".strip(),
             (t.get("actuals") or [{}])[0].get("value") if t["status"] == "comparabil" else "—",
             (f"{t['ratio'] * 100:.0f}%" if t.get("ratio") is not None else t["status"]) + (" · în curs" if t.get("in_progress") else "")] for t in k["targets"]]), ""]
    if k["rules"]:
        eff += ["#### Reguli și mărimi de program (nu sunt ținte)", *[f"- {r['kpi']}: {r['value']} {r.get('unit') or ''}" for r in k["rules"]], ""]
    if k["actuals"]:
        eff += ["#### Rezultate raportate", _md_table(["Indicator", "Valoare", "Perioadă"], [[a["kpi"], f"{a['value']} {a.get('unit') or ''}".strip(), a.get("period") or ""] for a in k["actuals"]]), ""]
    if c["posts"]:
        eff += ["#### Postările campaniei", _md_table(["Postare", "Creator", "Format", "Vizualizări", "Față de normal", "Legătură"], [
            [f"[{p['platform']}]({p['url']})" if (p.get("url") or "").startswith("http") else p["platform"], _node(p.get("creator")), p.get("format"),
             "neverificat" if p.get("unverified_views") else exports.fmt_int(p.get("views")), exports.fmt_lift(p.get("lift")), p.get("link")] for p in c["posts"]]),
                "", f"_{f['method']['lift']}_", ""]
    rs = exports.reaction_summary(f.get("reaction"))
    if rs:
        eff += ["#### Reacția publicului", rs["headline"], ""]
        if rs["subjects"]:
            eff += [_md_table(["Despre ce", "Comentarii", "Pozitive", "Neutre", "Negative"],
                              [[x["subject"], x["n"], x["pozitiv"], x["neutru"], x["negativ"]] for x in rs["subjects"]]), ""]
        eff += [*[f"- {x}" for x in rs["notes"]], ""]
        if rs.get("method"):
            eff += [f"_Metoda: {rs['method']} · citit la {rs.get('as_of') or ''}_", ""]
    if k["unverified"]:
        eff += ["#### Nefolosite în calcule", *[f"- {u['kpi']}: {u['value']} ({u['confidence']})" for u in k["unverified"]]]
    chapters.append({"id": "eficienta", "title": "Eficiență", "markdown": "\n".join(eff) or "Fără KPI sau postări cu cifre în cercetare."})

    research = _research(key)
    if research:
        chapters.append({"id": "cercetare", "title": "Cercetarea campaniei", "markdown": research})
    if f.get("awards"):
        chapters.append({"id": "premii", "title": "Premii", "markdown": _md_table(["Gală", "An", "Categorie", "Nivel", "Rezultat"],
                                                                                   [[a.get("award_show"), a.get("year"), a.get("category"), a.get("level"), a.get("result")] for a in f["awards"]])})
    if f.get("feedback"):
        chapters.append({"id": "feedback", "title": "Feedback confirmat", "markdown": _feedback_md(f["feedback"])})
    if f.get("gaps"):
        chapters.append({"id": "lipsuri", "title": "Ce lipsește", "markdown": _md_table(["Lipsă", "De ce contează", "De unde se ia"],
                                                                                        [[g.get("gap"), g.get("why_it_matters"), g.get("suggested_source")] for g in f["gaps"]])})
    src = _sources(key)
    if src:
        chapters.append({"id": "surse", "title": "Surse", "markdown": _md_table(["Sursă", "Publicație", "Data", "Încredere"], src)})
    return {"kind": "campaign", "id": key or cid, "node_id": cid, "title": f["name"], "subtitle": ", ".join(b["name"] for b in f["brands"]),
            "chapters": chapters, "facts": {"verdict": v, "reach_total": c.get("reach_total")}, "as_of": f.get("as_of")}


def _feedback_md(items: list[dict[str, Any]]) -> str:
    out = []
    for fb in items:
        bits = [("A mers", fb.get("what_worked")), ("Nu a mers", fb.get("what_did_not")), ("Cere", fb.get("requests")),
                ("Ar repeta", fb.get("would_repeat")), ("Notă", fb.get("rating"))]
        out.append(f"- **{fb.get('author_role') or 'Brandul'}** ({fb.get('date') or fb.get('confirmed_at', '')[:10]}): "
                   + "; ".join(f"{k}: {v}" for k, v in bits if v))
        out += [f"  - „{q}”" for q in fb.get("quotes", [])]
    return "\n".join(out)


def _session_briefs(brand_id: str) -> list[dict[str, Any]]:
    root = Path(config.SESSIONS_DIR) / config.LOCAL_USER
    out = []
    for p in sorted(root.glob("*.json")) if root.exists() else []:
        try:
            s = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        wf = s.get("workflow") or {}
        if wf.get("brand_id") != brand_id:
            continue
        ext = ((wf.get("steps") or {}).get("brief", {}).get("data") or {}).get("extraction") or {}
        out.append({"title": s.get("title"), "updated_at": (s.get("updated_at") or "")[:10], "objective": ext.get("objective") or ext.get("objectives"),
                    "period": ext.get("period"), "budget": ext.get("budget"),
                    "steps_done": sum(1 for st in (wf.get("steps") or {}).values() if st.get("status") == "done")})
    return out


def brand_dossier(brand: str) -> dict[str, Any] | None:
    kg = get_kg()
    bid = kg.resolve(brand, "brand")
    if not bid:
        return None
    a = kg.audit_brand(bid)
    if a.get("status") != "success":
        return None
    chapters = []
    over = [f"**Categorie:** {a.get('category') or '—'} / {a.get('subcategory') or '—'}", f"**Grup:** {a.get('group') or '—'}",
            f"**Branduri din grup:** {', '.join(_node(b) if isinstance(b, str) else _node(b.get('brand_id') or b.get('id'), b.get('name')) for b in a.get('sibling_brands', [])) or '—'}",
            f"**Ultima activitate în date:** {a.get('last_activity_year') or '—'}"]
    chapters.append({"id": "rezumat", "title": "Rezumat", "markdown": "\n\n".join(over)})
    rows = []
    for camp in a.get("campaigns", []):
        verdict = "—"
        if camp.get("campaign_key") and (cf := facts.researched_campaign(camp["campaign_key"])):
            verdict = "dovezi insuficiente" if cf["verdict"]["locked"] else cf["verdict"]["text"][:120]
        rows.append([_node(camp["campaign_id"], camp["name"]), camp.get("year") or "", camp.get("recognition") or "", verdict])
    if rows:
        chapters.append({"id": "campanii", "title": "Campanii", "markdown": _md_table(["Campanie", "An", "Recunoaștere", "Eficiență"], rows)})
    if a.get("agencies"):
        chapters.append({"id": "agentii", "title": "Agenții", "markdown": "\n".join(f"- {_node(x['id'], x['name'])}: {', '.join(x.get('on', []))}" for x in a["agencies"])})
    if a.get("talents"):
        chapters.append({"id": "talente", "title": "Talente", "markdown": _md_table(["Talent", "Ani", "WBT"], [
            [_node(t["talent_id"], t["name"]), "–".join(str(y) for y in (t.get("years") or []) if y), "da" if t.get("wbt") else ""] for t in a["talents"][:40]])})
    if a.get("competitors"):
        chapters.append({"id": "competitori", "title": "Competitori", "markdown": "\n".join(
            f"- {_node(c2.get('brand_id'), c2.get('name'))}" + (f": {', '.join(t if isinstance(t, str) else t.get('name', '') for t in c2.get('talents', [])[:6])}" if c2.get("talents") else "")
            for c2 in a["competitors"])})
    conflicts = [c3 for c3 in kg.conflicts if bid in (c3.get("brand_1_id"), c3.get("brand_2_id"))]
    if conflicts:
        chapters.append({"id": "conflicte", "title": "Conflicte de exclusivitate", "markdown": _md_table(["Talent", "Branduri", "Perioade"], [
            [_node(c3["talent_id"], c3["talent"]), f"{c3['brand_1']} / {c3['brand_2']}", f"{c3.get('from_1', '')}–{c3.get('to_1', '')} · {c3.get('from_2', '')}–{c3.get('to_2', '')}"] for c3 in conflicts])})
    from wbt_agent import feedback

    fb = feedback.confirmed(brand_ids=[bid])
    if fb:
        chapters.append({"id": "feedback", "title": "Feedback confirmat", "markdown": _feedback_md(fb)})
    briefs = _session_briefs(bid)
    if briefs:
        chapters.append({"id": "briefuri", "title": "Briefuri din sesiuni", "markdown": _md_table(["Sesiune", "Actualizată", "Obiectiv", "Perioadă", "Buget", "Pași încheiați"],
                                                                                              [[b["title"], b["updated_at"], b["objective"] or "", b["period"] or "", b["budget"] or "", b["steps_done"]] for b in briefs])})
    return {"kind": "brand", "id": bid, "node_id": bid, "title": a["brand"], "subtitle": a.get("category"), "chapters": chapters, "as_of": str(kg.meta.get("as_of") or "")}


def to_markdown(d: dict[str, Any]) -> str:
    md = [f"# {d['title']}", f"_{d.get('subtitle') or ''} · dosar WBT Influence Room · date din {d.get('as_of') or '—'}_", ""]
    for ch in d["chapters"]:
        # Graph links mean nothing outside the app: keep their text.
        md += [f"## {ch['title']}", "", re.sub(r"\[([^\]]+)\]\(#node=[^)]+\)", r"\1", ch["markdown"]), ""]
    return "\n".join(md)
