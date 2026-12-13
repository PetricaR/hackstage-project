"""Client-ready exports built from one facts ledger (wbt_agent/facts.py): a printable A4 report (HTML that
the browser saves as PDF) and a deck (DeckSpec JSON, turned into PowerPoint or Google Slides in the browser
by agent/src/deck-export, copied from the Voice-to-Whiteboard studio).

The HTML layout follows stage-proof's dossier (backend/stageproof/report/dossier.py): answer first, figures
in tables, sources at the end, CSS paged media for A4. Both formats read the same dictionary, so their
numbers are the chat's numbers. A locked verdict prints "Dovezi insuficiente", never a conclusion.
"""
from __future__ import annotations

import html
import json
import re
from datetime import UTC, datetime
from typing import Any

from wbt_agent import config

MAX_ROWS = 8


def fmt_int(v: Any) -> str:
    if v is None or v == "":
        return "—"
    try:
        return f"{int(round(float(v))):,}".replace(",", ".")
    except (TypeError, ValueError):
        return str(v)


def fmt_lift(v: Any) -> str:
    return "—" if v is None else f"{float(v):.2f}×".replace(".", ",")


def _safe_url(u: str | None) -> str | None:
    return u if u and re.match(r"^https?://", u) else None


def _e(v: Any) -> str:
    return html.escape("" if v is None else str(v))


# ── deck ───────────────────────────────────────────────────────────────────


def _slide(i: int, layout: str, title: str, **kw) -> dict[str, Any]:
    return {"id": f"s{i}", "layout": layout, "title": title[:120], **{k: v for k, v in kw.items() if v not in (None, [], "")}}


SENTIMENTS = (("pozitiv", "pozitive"), ("neutru", "neutre"), ("negativ", "negative"))
SUBJECTS = (("brand sau campanie", "Despre brand sau campanie"), ("artist sau piesă", "Despre artist sau piesă"), ("altceva", "Altceva"))


def reaction_summary(r: dict[str, Any] | None) -> dict[str, Any] | None:
    """One wording of the audience reaction for chat, PDF, deck and dossier."""
    if not r:
        return None
    n, status = int(r.get("n_comments") or 0), r.get("status")
    src = r.get("source") or "postările campaniei"
    if status == "ok":
        sh = r.get("shares") or {}
        head = f"{n} comentarii {src}: " + ", ".join(f"{sh[k] * 100:.0f}% {lbl}" for k, lbl in SENTIMENTS if k in sh) + "."
    elif status == "date_insuficiente":
        head = f"Date insuficiente: {'un comentariu clar' if n == 1 else f'{n} comentarii clare'} {src}, minimum {r.get('min') or 30}."
    else:
        head = "Comentariile nu au fost clasificate încă."
    subjects = []
    for k, lbl in SUBJECTS:
        c = (r.get("by_subject") or {}).get(k) or {}
        if sum(c.values()):
            subjects.append({"subject": lbl, "n": sum(c.values()), **{s: int(c.get(s, 0)) for s, _ in SENTIMENTS}})
    d = r.get("dropped") or {}
    notes = []
    if d.get("template"):
        notes.append(f"{d['template']} comentarii scrise după șablon (concurs sau campanie de comentarii) au fost scoase")
    if d.get("same_person") or d.get("same_text"):
        notes.append(f"{int(d.get('same_person', 0)) + int(d.get('same_text', 0))} repetări ale aceleiași persoane sau ale aceluiași text au fost scoase")
    if r.get("unclear"):
        notes.append(f"{r['unclear']} comentarii neclare nu intră în procente")
    closed = [v for v in r.get("videos") or [] if v.get("disabled")]
    if closed:
        notes.append(f"{len(closed)} din {len(r.get('videos') or [])} videoclipuri au comentariile închise")
    if r.get("unavailable"):
        notes.append(f"{len(r['unavailable'])} videoclipuri au comentariile închise sau indisponibile")
    notes.append("reacția din comentarii nu e o dovadă a eficienței: arată tonul celor care au comentat, nu al întregului public")
    return {"status": status, "headline": head, "subjects": subjects, "notes": notes, "method": r.get("method"), "as_of": r.get("as_of")}


def deck_from_facts(f: dict[str, Any]) -> dict[str, Any]:
    """A DeckSpec (agent/src/deck-export/deck.ts) for a campaign's facts."""
    slides: list[dict[str, Any]] = []
    n = lambda: len(slides) + 1  # noqa: E731
    brands = ", ".join(b["name"] for b in f.get("brands", []) if b.get("name")) or None
    v = f.get("verdict") or {}
    c = f.get("content") or {}
    slides.append(_slide(n(), "title", f["name"], subtitle=" · ".join(x for x in [brands, str(f.get("year") or "")] if x) or None))
    metrics = []
    if f["kind"] == "researched":
        metrics = [
            {"label": "Vizualizări măsurate", "value": fmt_int(c.get("reach_total")), "note": f"{c.get('n_with_views', 0)} postări cu cifre"},
            {"label": "Postări ale campaniei", "value": str(c.get("n_confirmed", 0)), "note": f"+{c['n_inferred']} deduse" if c.get("n_inferred") else None},
            {"label": "Față de normalul creatorului", "value": fmt_lift(c.get("median_lift")), "note": f"{c.get('n_with_baseline', 0)} postări cu reper"},
            {"label": "Premii", "value": str(len(f.get("awards", [])))},
        ]
        slides.append(_slide(n(), "kpis", "Ce am măsurat", kicker="PE SCURT", metrics=[{k: x for k, x in m.items() if x is not None} for m in metrics]))
    slides.append(_slide(n(), "statement", v.get("text") or "", kicker="DOVEZI INSUFICIENTE" if v.get("locked") else "VERDICT",
                         notes="Verdictul e blocat: fără țintă comparabilă și fără postări cu reper nu se trage o concluzie." if v.get("locked") else None))
    targets = (f.get("kpis") or {}).get("targets") or []
    if targets:
        rows = []
        for t in targets[:MAX_ROWS]:
            actual = t.get("actual") or ((t.get("actuals") or [{}])[0].get("value") if t.get("status") == "comparabil" else None)
            rows.append([str(t.get("kpi") or "")[:60], str(t.get("value") or "de stabilit")[:60], str(actual or "—")[:60],
                         f"{t['ratio'] * 100:.0f}%" if t.get("ratio") is not None else {"partial": "parțial", "fara_realizat": "fără realizat", "fara_tinta": "fără țintă"}.get(t.get("status"), "—")])
        slides.append(_slide(n(), "table", "Țintă față de realizat", kicker="KPI", columns=["KPI", "Țintă", "Realizat", "Atins"], rows=rows))
    posts = [p for p in c.get("posts", []) if p.get("views") is not None and not p.get("unverified_views")]
    if posts:
        top = sorted(posts, key=lambda p: -p["views"])[:8]
        slides.append(_slide(n(), "chart", "Vizualizări pe postare", kicker="CONȚINUT",
                             chart={"type": "bar", "categories": [f"{p['platform']} · {(p.get('creator') or '').split(':')[-1]}"[:40] for p in top],
                                    "series": [{"name": "Vizualizări", "values": [p["views"] for p in top]}]},
                             takeaways=[f"Mediana față de normalul creatorilor: {fmt_lift(c.get('median_lift'))}"] if c.get("median_lift") is not None else
                             ["Postările nu au reper: creatorii au sub 5 postări în afara campaniei."],
                             source="graph3 · vizualizări citite la data din raport"))
        rows = [[p["platform"], (p.get("creator") or "").split(":")[-1][:40], fmt_int(p["views"]), fmt_lift(p.get("lift")), p.get("link") or ""] for p in top]
        slides.append(_slide(n(), "table", "Postările campaniei", kicker="CONȚINUT", columns=["Platformă", "Creator", "Vizualizări", "Față de normal", "Legătură"], rows=rows))
    if f.get("deliverables"):
        rows = [[str(d.get("talent") or ""), str(d.get("content") or "")[:60], str(d.get("channel") or ""), str(d.get("timing") or "")] for d in f["deliverables"][:MAX_ROWS]]
        slides.append(_slide(n(), "table", "Livrabile", kicker="CAMPANIE", columns=["Talent", "Conținut", "Canal", "Când"], rows=rows))
    fc = f.get("forecast") or {}
    if fc.get("items"):
        rows = [[str(x.get("talent") or ""), str(x.get("platform") or ""), fmt_int(x.get("p25")), fmt_int(x.get("estimate")), fmt_int(x.get("p75"))] for x in fc["items"][:MAX_ROWS]]
        slides.append(_slide(n(), "table", "Estimare înainte de lansare", kicker="ESTIMARE", columns=["Talent", "Platformă", "P25", "Estimare", "P75"], rows=rows,
                             source=f"Metoda: {fc.get('method')}"))
    rs = reaction_summary(f.get("reaction"))
    if rs and rs["status"] == "ok":
        if rs["subjects"]:
            slides.append(_slide(n(), "chart", "Reacția publicului", kicker="COMENTARII",
                                 chart={"type": "bar", "categories": [x["subject"] for x in rs["subjects"]],
                                        "series": [{"name": lbl.capitalize(), "values": [x[k] for x in rs["subjects"]]} for k, lbl in SENTIMENTS]},
                                 takeaways=[rs["headline"], *rs["notes"][:2]], source=f"Metoda: {rs.get('method') or ''}"[:200],
                                 notes=rs["notes"][-1]))
        else:
            slides.append(_slide(n(), "statement", rs["headline"], kicker="REACȚIA PUBLICULUI", notes="; ".join(rs["notes"])))
    if f.get("awards"):
        slides.append(_slide(n(), "points", "Recunoaștere", kicker="PREMII",
                             points=[{"title": f"{a.get('award_show') or ''} {a.get('year') or ''}".strip()[:70], "text": " · ".join(x for x in [a.get("category"), a.get("level"), a.get("result")] if x)[:220]} for a in f["awards"][:4]]))
    if f.get("feedback"):
        pts = []
        for fb in f["feedback"][:4]:
            txt = " · ".join(x for x in [fb.get("what_worked") and f"A mers: {fb['what_worked']}", fb.get("what_did_not") and f"Nu: {fb['what_did_not']}",
                                         fb.get("requests") and f"Cere: {fb['requests']}"] if x)
            pts.append({"title": (fb.get("author_role") or "Brandul")[:70], "text": txt[:220]})
        slides.append(_slide(n(), "points", "Ce a spus brandul", kicker="FEEDBACK CONFIRMAT", points=pts))
    gaps = f.get("gaps") or []
    slides.append(_slide(n(), "closing", "Ce lipsește pentru o măsurare completă",
                         takeaways=[str(g.get("gap") or "")[:160] for g in gaps[:4]] or ["Bugete și vânzări: fără ele, ROI nu se poate calcula."]))
    return {"title": f["name"], "subtitle": brands, "theme": "wbt", "author": "WBT Influence Room",
            "date": datetime.now(UTC).strftime("%d.%m.%Y"), "slides": slides}


# ── printable report ───────────────────────────────────────────────────────

CSS = """
@page { size: A4; margin: 18mm 16mm 20mm; @bottom-right { content: counter(page); font: 9pt Arial, sans-serif; color: #6b7280; } }
* { box-sizing: border-box; }
body { font: 10.5pt/1.5 Arial, Helvetica, sans-serif; color: #1f2430; margin: 0; }
.wrap { max-width: 180mm; margin: 0 auto; padding: 12mm 0; }
h1 { font-size: 22pt; margin: 0 0 2mm; color: #1f2a4d; }
h2 { font-size: 13pt; margin: 9mm 0 3mm; color: #1f2a4d; border-bottom: 1px solid #dde1e8; padding-bottom: 1.5mm; break-after: avoid; }
.meta { color: #5e6577; font-size: 9.5pt; }
.verdict { margin: 6mm 0; padding: 4mm 5mm; border-left: 4px solid #1f2a4d; background: #f1f3f9; }
.verdict.locked { border-color: #e5484d; background: #fdf1f1; }
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; margin: 4mm 0; }
.kpi { border: 1px solid #dde1e8; border-radius: 2mm; padding: 3mm; }
.kpi b { display: block; font-size: 15pt; color: #1f2a4d; }
.kpi span { font-size: 8.5pt; color: #5e6577; }
table { width: 100%; border-collapse: collapse; margin: 2mm 0 4mm; font-size: 9.5pt; break-inside: auto; }
th, td { text-align: left; padding: 1.6mm 2mm; border-bottom: 1px solid #e5e7eb; vertical-align: top; }
th { background: #f1f3f9; font-weight: 600; }
td.n { text-align: right; white-space: nowrap; }
tr { break-inside: avoid; }
ul { margin: 1mm 0 3mm; padding-left: 5mm; }
.small { font-size: 8.5pt; color: #5e6577; }
.bar { display: inline-block; height: 2.6mm; background: #4b6cc1; vertical-align: middle; }
a { color: #1f2a4d; }
.noprint { position: fixed; top: 4mm; right: 4mm; }
.noprint button { font: 600 10pt Arial; padding: 2.5mm 4mm; border-radius: 2mm; border: 0; background: #1f2a4d; color: #fff; cursor: pointer; }
@media print { .noprint { display: none; } .wrap { padding: 0; } a { text-decoration: none; } }
"""


def _table(cols: list[str], rows: list[list[str]], numeric: set[int] = frozenset()) -> str:
    head = "".join(f"<th>{_e(c)}</th>" for c in cols)
    body = "".join("<tr>" + "".join(f'<td class="n">{_e(x)}</td>' if i in numeric else f"<td>{x if isinstance(x, _Raw) else _e(x)}</td>"
                                     for i, x in enumerate(r)) + "</tr>" for r in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


class _Raw(str):
    """Already escaped HTML for a table cell."""


def _link(url: str | None, text: str) -> str:
    u = _safe_url(url)
    return _Raw(f'<a href="{_e(u)}">{_e(text)}</a>') if u else _Raw(_e(text))


def html_from_facts(f: dict[str, Any]) -> str:
    v = f.get("verdict") or {}
    c = f.get("content") or {}
    k = f.get("kpis") or {}
    brands = ", ".join(b["name"] for b in f.get("brands", []) if b.get("name"))
    parts = [f"<h1>{_e(f['name'])}</h1>",
             f'<div class="meta">{_e(brands)}{" · " + _e(f.get("year")) if f.get("year") else ""} · WBT Influence Room · '
             f'generat {_e(datetime.now(UTC).strftime("%d.%m.%Y %H:%M"))} UTC{" · date din " + _e(f.get("as_of")) if f.get("as_of") else ""}</div>',
             f'<div class="verdict{" locked" if v.get("locked") else ""}"><b>{"Dovezi insuficiente" if v.get("locked") else "Verdict"}</b><br>{_e(v.get("text"))}</div>']
    if f["kind"] == "researched":
        parts.append('<div class="kpis">' + "".join(
            f'<div class="kpi"><b>{_e(val)}</b><span>{_e(lbl)}</span></div>' for val, lbl in [
                (fmt_int(c.get("reach_total")), f"vizualizări măsurate ({c.get('n_with_views', 0)} postări)"),
                (c.get("n_confirmed", 0), "postări confirmate" + (f" (+{c['n_inferred']} deduse)" if c.get("n_inferred") else "")),
                (fmt_lift(c.get("median_lift")), f"față de normalul creatorului ({c.get('n_with_baseline', 0)} cu reper)"),
                (len(f.get("awards", [])), "premii")]) + "</div>")
    if k.get("targets"):
        rows = []
        for t in k["targets"]:
            actual = t.get("actual") or ((t.get("actuals") or [{}])[0].get("value") if t.get("status") == "comparabil" else None)
            status = f"{t['ratio'] * 100:.0f}%" if t.get("ratio") is not None else {"partial": "parțial (măsurători pe canale)", "fara_realizat": "fără realizat comparabil", "fara_tinta": "fără țintă"}.get(t.get("status"), "—")
            if t.get("in_progress"):
                status += " · în curs"
            rows.append([t.get("kpi"), f"{t.get('value') or 'de stabilit'} {t.get('unit') or ''}".strip(), actual or "—", status])
        parts += ["<h2>Țintă față de realizat</h2>", _table(["KPI", "Țintă", "Realizat", "Atins"], rows)]
    if k.get("rules"):
        parts += ["<h2>Reguli și mărimi de program (nu sunt ținte)</h2>", "<ul>" + "".join(f"<li>{_e(r['kpi'])}: {_e(r['value'])} {_e(r.get('unit'))}</li>" for r in k["rules"]) + "</ul>"]
    if k.get("actuals"):
        parts += ["<h2>Rezultate raportate</h2>", _table(["Indicator", "Valoare", "Perioadă"], [[a["kpi"], f"{a['value']} {a.get('unit') or ''}".strip(), a.get("period") or ""] for a in k["actuals"][:15]])]
    posts = c.get("posts") or []
    if posts:
        vmax = max((p["views"] for p in posts if p.get("views") and not p.get("unverified_views")), default=0) or 1
        rows = []
        for p in posts:
            bar = _Raw(f'<span class="bar" style="width:{max(1, int(30 * (p["views"] or 0) / vmax))}mm"></span>') if p.get("views") and not p.get("unverified_views") else _Raw("")
            note = "cifră neverificată" if p.get("unverified_views") else (p.get("baseline_note") or "")
            rows.append([_link(p.get("url"), f"{p['platform']} · {(p.get('creator') or '').split(':')[-1]}"), p.get("format") or "", p.get("published") or "",
                         fmt_int(p.get("views")), bar, fmt_lift(p.get("lift")), p.get("link") or "", note])
        parts += ["<h2>Conținutul campaniei</h2>", _table(["Postare", "Format", "Publicată", "Vizualizări", "", "Față de normal", "Legătură", "Notă"], rows, numeric={3, 5}),
                  f'<p class="small">{_e((f.get("method") or {}).get("lift"))}</p>']
    if f.get("deliverables"):
        parts += ["<h2>Livrabile</h2>", _table(["Talent", "Conținut", "Canal", "Când"], [[d.get("talent"), d.get("content"), d.get("channel"), d.get("timing") or ""] for d in f["deliverables"]])]
    fc = f.get("forecast") or {}
    if fc.get("items"):
        parts += ["<h2>Estimare înainte de lansare</h2>", _table(["Talent", "Platformă", "P25", "Estimare", "P75", "Postări folosite"],
                                                                 [[x.get("talent"), x.get("platform"), fmt_int(x.get("p25")), fmt_int(x.get("estimate")), fmt_int(x.get("p75")), x.get("n") or ""] for x in fc["items"]], numeric={2, 3, 4}),
                  f'<p class="small">Metoda: {_e(fc.get("method"))}</p>']
    rs = reaction_summary(f.get("reaction"))
    if rs:
        parts += ["<h2>Reacția publicului</h2>", f"<p>{_e(rs['headline'])}</p>"]
        if rs["subjects"]:
            parts.append(_table(["Despre ce", "Comentarii", "Pozitive", "Neutre", "Negative"],
                                [[x["subject"], x["n"], x["pozitiv"], x["neutru"], x["negativ"]] for x in rs["subjects"]], numeric={1, 2, 3, 4}))
        parts.append('<ul class="small">' + "".join(f"<li>{_e(x)}</li>" for x in rs["notes"]) + "</ul>")
        if rs.get("method"):
            parts.append(f'<p class="small">Metoda: {_e(rs["method"])} · citit la {_e(rs.get("as_of") or "")}</p>')
    if f.get("awards"):
        parts += ["<h2>Premii</h2>", _table(["Gală", "An", "Categorie", "Nivel", "Rezultat"],
                                            [[_link(a.get("source_url"), a.get("award_show") or ""), a.get("year") or "", a.get("category") or "", a.get("level") or "", a.get("result") or ""] for a in f["awards"]])]
    if f.get("feedback"):
        items = []
        for fb in f["feedback"]:
            bits = [f"<b>A mers:</b> {_e(fb['what_worked'])}" if fb.get("what_worked") else "", f"<b>Nu a mers:</b> {_e(fb['what_did_not'])}" if fb.get("what_did_not") else "",
                    f"<b>Cere:</b> {_e(fb['requests'])}" if fb.get("requests") else "", f"<b>Ar repeta:</b> {_e(fb['would_repeat'])}" if fb.get("would_repeat") else "",
                    f"<b>Notă:</b> {_e(fb['rating'])}" if fb.get("rating") else ""]
            quotes = "".join(f"<li>„{_e(q)}”</li>" for q in fb.get("quotes", []))
            items.append(f"<li>{' · '.join(b for b in bits if b)}{f'<ul>{quotes}</ul>' if quotes else ''}</li>")
        parts += ["<h2>Feedback confirmat de la brand</h2>", f"<ul>{''.join(items)}</ul>"]
    if k.get("unverified"):
        parts += ["<h2>Nefolosite în calcule</h2>", "<ul>" + "".join(f"<li>{_e(u['kpi'])}: {_e(u['value'])} ({_e(u['confidence'])})</li>" for u in k["unverified"]) + "</ul>"]
    if f.get("gaps"):
        parts += ["<h2>Ce lipsește</h2>", _table(["Lipsă", "De ce contează", "De unde se ia"], [[g.get("gap"), g.get("why_it_matters"), g.get("suggested_source")] for g in f["gaps"]])]
    if f.get("method"):
        parts += ["<h2>Metodă</h2>", "<ul>" + "".join(f"<li>{_e(x)}</li>" for x in f["method"].values()) + "</ul>"]
    return ("<!DOCTYPE html><html lang=\"ro\"><head><meta charset=\"utf-8\"><title>" + _e(f["name"]) + " · raport</title><style>" + CSS + "</style></head><body>"
            '<div class="noprint"><button onclick="window.print()">Salvează ca PDF</button></div><div class="wrap">' + "".join(parts) + "</div></body></html>")


# ── files ──────────────────────────────────────────────────────────────────


def stem(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (name or "raport").lower()).strip("-")[:60] or "raport"


def write(f: dict[str, Any]) -> dict[str, str]:
    """Write the report (.html) and the deck (.deck.json); return their URLs."""
    config.EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    base = f"{stem(f['name'])}-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}"
    (config.EXPORTS_DIR / f"{base}.html").write_text(html_from_facts(f), encoding="utf-8")
    (config.EXPORTS_DIR / f"{base}.deck.json").write_text(json.dumps(deck_from_facts(f), ensure_ascii=False), encoding="utf-8")
    return {"html": f"/api/exports/{base}.html", "deck": f"/api/exports/{base}.deck.json"}
