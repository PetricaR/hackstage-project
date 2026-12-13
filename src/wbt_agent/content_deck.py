"""The professional presentation of a content analysis (services/content_analysis.py), made only when it is asked for.

The model writes the story for one audience (message, section titles, next steps). Slides, figures, sources and what an
audience may see are decided here, so a wrong sentence cannot change a number. Same formats as the campaign report:
a DeckSpec for PowerPoint or Google Slides and a printable A4 page.
"""
from __future__ import annotations

import json
import logging
import re
from datetime import UTC, datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

from services.abcd import LETTERS
from services.content_analysis import RULES, STALE_DAYS, Ask, clean_text, gemini
from services.youtube_discovery import parse_time
from services.youtube_radar import BUCHAREST, fold
from wbt_agent import config
from wbt_agent.exports import CSS, _e, _link, _Raw, _slide, _table, fmt_int, stem

logger = logging.getLogger(__name__)

Audience = Literal["echipa", "creator", "brand"]
AUDIENCES: dict[str, dict[str, Any]] = {
    "echipa": {"label": "echipa WBT", "goal": "Echipa decide dacă și cum lucrează cu creatorul și ce îi propune.",
               "sections": ("pillars", "works", "videos", "abcd", "limits", "recommendations", "ideas", "brand_fit")},
    "creator": {"label": "creator", "goal": "Creatorul află ce îi iese, ce poate îmbunătăți și ce filmează în continuare. Ton de colaborator, direct și respectuos; i te adresezi cu „tu”.",
                "sections": ("pillars", "works", "videos", "abcd", "limits", "recommendations", "ideas")},
    # A brand sees the creator's work, not the agency's notes: no fixes, no grades, no comparison with the weak videos.
    "brand": {"label": "brand", "goal": "Un brand înțelege ce conținut face creatorul și cum ar putea apărea firesc în el. Nu promiți rezultate, disponibilitate sau preț.",
              "sections": ("pillars", "videos", "brand_fit", "ideas")},
}
DEFAULT_TITLES = {
    "pillars": "Conținutul canalului are câteva teme care se repetă", "works": "Ce au în comun videoclipurile peste obișnuit", "limits": "Ce se poate îmbunătăți în construcție",
    "recommendations": "Ce merită schimbat la următoarele videoclipuri", "ideas": "Idei de videoclipuri, pornind de la ce a mers", "brand_fit": "Unde intră firesc un brand",
}
KICKERS = {"pillars": "TEMELE CANALULUI", "works": "CE FUNCȚIONEAZĂ", "limits": "DE ÎMBUNĂTĂȚIT", "recommendations": "RECOMANDĂRI", "ideas": "IDEI NOI", "brand_fit": "POTRIVIRE CU BRANDURI"}


def small_sample(a: dict[str, Any]) -> str:
    return "Observații despre un singur videoclip, nu despre tot canalul." if len(a["videos"]) == 1 else "Eșantion mic: diferențele sunt observații, nu dovezi de cauzalitate."


class Step(BaseModel):
    title: str = Field(description="Pasul, 2–5 cuvinte")
    text: str = Field(description="Ce se face concret, maximum 110 caractere")


class DeckCopy(BaseModel):
    subtitle: str = Field(description="Despre ce e prezentarea, maximum 90 de caractere, fără numele canalului (e deja titlul)")
    message: str = Field(description="Mesajul principal pentru acest public, o propoziție, maximum 105 caractere")
    pillars: str = Field(description="Titlul secțiunii de teme, ca propoziție-concluzie, maximum 80 de caractere")
    works: str = Field(description="Titlul pentru ce funcționează, la fel")
    limits: str = Field(description="Titlul pentru ce se poate îmbunătăți, la fel")
    recommendations: str = Field(description="Titlul recomandărilor, la fel")
    ideas: str = Field(description="Titlul ideilor noi, la fel")
    brand_fit: str = Field(description="Titlul pentru potrivirea cu branduri, la fel")
    closing: str = Field(description="Titlul ultimului slide, maximum 70 de caractere")
    takeaways: list[str] = Field(description="3 idei de reținut, maximum 120 de caractere fiecare")
    next_steps: list[Step] = Field(description="3 pași următori, fiecare cu cine îl face, fără date inventate")


COPY_PROMPT = """Scrii textul unei prezentări profesioniste pentru o agenție de talente, pornind de la o analiză de conținut deja făcută.
Nu adaugi nicio constatare nouă: doar formulezi ce e în analiză pentru publicul cerut. Titlurile spun concluzia („Rețetele de casă deschid cu rezultatul final”), nu eticheta („Concluzii”).
NU scrii cifre de performanță: aplicația le pune pe slide-uri. Nu spui că o trăsătură „aduce” vizualizări: lucrurile cu `sets_apart` = false apar și la clipurile slabe.
Nu ai date de retenție sau despre public. Nu scrii date calendaristice, prețuri sau nume de oameni care nu sunt în analiză.
""" + RULES


EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]")


def tidy(title: str, limit: int = 70) -> str:
    """A video title without its hashtags and emoji."""
    t = re.sub(r"\s+", " ", EMOJI_RE.sub("", re.sub(r"\s*#\S+", "", title or ""))).replace(" ,", ",").strip(" .|-") or (title or "")
    return t if len(t) <= limit else t[:limit].rsplit(" ", 1)[0].rstrip(" ,.") + "…"


def times(x: float | None) -> str:
    return "—" if x is None else f"×{x:.1f}".replace(".", ",")


def pct(x: float | None) -> str:
    return "—" if x is None else f"{x * 100:.1f}%".replace(".", ",")


def day(iso: str | None) -> str:
    t = parse_time(iso)
    return t.astimezone(BUCHAREST).strftime("%d.%m.%Y") if t else "—"


def write_copy(a: dict[str, Any], audience: str, brand: str | None = None, ask: Ask = gemini) -> dict[str, Any]:
    """The story for one audience. Without the model the presentation is still made, with plain titles."""
    keys = AUDIENCES[audience]["sections"]
    seen = {k: [{x: y for x, y in c.items() if x not in ("videos", "missing_in")} for c in a[k]] for k in keys if k not in ("videos", "abcd")}
    brief = {"public": AUDIENCES[audience]["label"], "scop": AUDIENCES[audience]["goal"], "brand": brand, "canal": a["name"], "trend": a["figures"]["trend"],
             "concluzie": a["headline"] if audience != "brand" else None, "rezumat": a["summary"] if audience != "brand" else None, "sectiuni": seen}
    try:
        raw = ask(COPY_PROMPT, json.dumps(brief, ensure_ascii=False), DeckCopy).model_dump()
    except Exception as exc:  # noqa: BLE001
        logger.warning("presentation text, plain titles instead: %s", exc)
        raw = {}
    titles = {k: clean_text(raw.get(k), 90).rstrip(".") or DEFAULT_TITLES[k] for k in DEFAULT_TITLES}
    last = "recommendations" if "recommendations" in keys else "brand_fit"
    steps = [{"title": clean_text(s["title"], 45).rstrip("."), "text": clean_text(s["text"], 130)} for s in raw.get("next_steps") or []]
    takeaways = [t for x in raw.get("takeaways") or [] if (t := clean_text(x, 140))]
    return {
        **titles, "written_by_model": bool(raw), "subtitle": clean_text(raw.get("subtitle"), 110) or "Analiză de conținut YouTube",
        "message": clean_text(raw.get("message"), 118) or (a["headline"] if audience != "brand" else DEFAULT_TITLES["pillars"]),
        "closing": clean_text(raw.get("closing"), 80).rstrip(".") or "De reținut", "takeaways": (takeaways or [c["title"] for c in a["works" if audience != "brand" else "pillars"]])[:3],
        "next_steps": ([s for s in steps if s["title"] and s["text"]] or [{"title": c["title"], "text": ""} for c in a[last]])[:3],
    }


def stale(f: dict[str, Any]) -> str | None:
    """A channel that stopped posting: said before anything else about it."""
    return f"Ultima încărcare: {day(f['last_upload'])}" if (f["last_upload_days"] or 0) > STALE_DAYS else None


def _subtitle(copy: dict[str, Any], brand: str | None) -> str:
    return copy["subtitle"] if not brand or brand.lower() in copy["subtitle"].lower() else f"Pentru {brand}. {copy['subtitle']}"


def _figures_title(f: dict[str, Any]) -> str:
    trend = {"în creștere": "iar ultimele încărcări merg mai bine ca înainte", "în scădere": "iar ultimele încărcări merg mai slab ca înainte", "stabil": "la un nivel stabil"}.get(f["trend"])
    n = f["views_median"]
    if stale(f):
        trend = f"dar ultima încărcare e din {day(f['last_upload'])}"
    what = "Un videoclip" if len(f["formats"]) < 2 else "Un Short" if f["main_format"] == "Shorts" else "Un videoclip long-form"
    return "Cifrele canalului" if n is None else f"{what} obișnuit strânge {fmt_int(n)} {'de ' if n % 100 >= 20 or n % 100 == 0 else ''}vizualizări" + (f", {trend}" if trend else "")


ABCD_NOTE = ("ABCD (Atenție, Branding, Conexiune, Direcție) e cadrul Google pentru reclame video; la conținut obișnuit e un ghid, nu o notă. "
             "Criterii adaptate din proiectul open-source ABCD Detector, verificate de WBT, nu un scor oficial Google.")


def abcd_title(rows: list[dict]) -> str:
    """What the criteria say about the two groups, in words the counts support."""
    top = max((r for r in rows if r["gap"] is not None), key=lambda r: r["gap"], default=None)
    if top and top["gap"] >= 0.5:
        return f"ABCD: „{top['label']}” apare mai des la clipurile peste obișnuit"
    if top:
        return "ABCD: clipurile bune și cele slabe bifează cam aceleași criterii"
    return "Criteriile ABCD ale Google, pe videoclipurile comparate"


def abcd_line(e: dict[str, Any]) -> str:
    return " · ".join(f"{x['label']} {x['met']}/{x['of']}" if x["of"] else f"{x['label']} nu se aplică" for x in e["letters"])


def abcd_rows(a: dict[str, Any], limit: int = 20) -> list[list[str]]:
    def share(x: list[int]) -> str:
        return f"{x[0]} din {x[1]}" if x[1] else "—"
    return [[LETTERS[r["letter"]], r["label"], share(r["good"]), share(r["weak"])] for r in a["abcd"][:limit]]


def abcd_table(a: dict[str, Any], limit: int = 20) -> tuple[str, list[str], list[list[str]]] | None:
    """Title, columns and rows: the good videos against the weak ones or, for a single video, what it has and when."""
    if len(a["videos"]) == 1:
        e = a["videos"][0]["reading"]["abcd"]
        rows = sorted(e["criteria"], key=lambda c: c["met"] is True)  # what is missing comes first
        return "ABCD: ce are videoclipul și ce îi lipsește", ["Literă", "Criteriu", "Îndeplinit", "Moment"], [
            [LETTERS[c["letter"]], c["label"], {True: "da", False: "nu"}.get(c["met"], "neverificabil"), c["at"] or "—"] for c in rows[:limit]]
    return (abcd_title(a["abcd"]), ["Literă", "Criteriu", "Peste obișnuit", "Sub obișnuit"], abcd_rows(a, limit)) if a["abcd"] else None


def watched(n: int) -> str:
    return "Un videoclip urmărit" if n == 1 else f"{n} videoclipuri urmărite"


def _proof(c: dict, videos: dict[str, dict], n: int = 2) -> str:
    return ", ".join(f"„{tidy(videos[i]['title'], 42)}”" for i in c["videos"][:n] if i in videos)


def build_deck(a: dict[str, Any], audience: str, copy: dict[str, Any], brand: str | None = None) -> dict[str, Any]:
    """A DeckSpec (src/web/src/deck-export/deck.ts). One message per slide, the figures from the analysis, the proof in the notes."""
    f, vids, by_id = a["figures"], a["videos"], {v["id"]: v for v in a["videos"]}
    slides: list[dict[str, Any]] = []
    sections = AUDIENCES[audience]["sections"]
    src_yt = f"YouTube Data API, citit la {day(a['read_at'])}. Trend și raportări la mediană: calcule WBT."
    src_ai = f"{watched(len(vids))} de {a['model']} la {day(a['analyzed_at'])}. {small_sample(a)}"

    def add(layout: str, title: str, **kw) -> None:
        slides.append(_slide(len(slides) + 1, layout, title, **kw))

    def cards(key: str) -> None:
        pts = []
        for c in a[key][:4]:
            text = f"„{c['hook']}” {c['text']}" if key == "ideas" and len(c["hook"]) + len(c["text"]) < 210 else f"Primele secunde: {c['hook']}" if key == "ideas" else c["text"]
            if key == "works" and not c["sets_apart"]:
                text += " Apare și la clipurile mai slabe." if any(v["role"] == "weak" for v in vids) else ""
            pts.append({"title": c["title"][:70] + (f" ({c['format']})" if key == "ideas" else ""), "text": text})
        if pts:
            notes = "\n".join(f"{c['title']}. {c['text']} Pe baza: {_proof(c, by_id, 8)}." for c in a[key][:4])
            add("points", copy[key], kicker=KICKERS[key], points=pts, notes=notes, source=src_ai)

    add("title", a["name"], kicker="Propunere de conținut" if audience == "brand" else "Analiză de conținut · YouTube",
        subtitle=_subtitle(copy, brand))
    add("statement", copy["message"], kicker="Pe scurt", subtitle=f"{watched(len(vids))} și {f['videos_read']} {'de ' if f['videos_read'] % 100 >= 20 else ''}încărcări citite.", source=src_ai, notes=a["summary"] if audience != "brand" else None)
    mix = (f"Publică doar {f['formats'][0]['label']}" if len(f["formats"]) == 1 else
           " · ".join(f"{x['label']}: {x['n']} din {f['videos_read']}, de obicei {fmt_int(x['views_usual'])} vizualizări" for x in f["formats"]))
    if stale(f):
        mix += f". {stale(f)}: cifrele descriu conținutul de până atunci."
    elif f["cadence"] is not None:
        mix += f". Ritm: cam {max(1, round(f['cadence']))} {'încărcare' if f['cadence'] < 1.5 else 'încărcări'} pe lună."
    trend = {"în creștere": "up", "în scădere": "down", "stabil": "flat"}.get(f["trend"])
    add("kpis", _figures_title(f), kicker="Canalul în cifre", source=src_yt, takeaways=[mix], metrics=[
        {"label": "Abonați", "value": fmt_int(f["subs"]) if f["subs"] is not None else "ascunși"},
        {"label": "Vizualizări obișnuite", "value": fmt_int(f["views_median"]), "note": f"mediana ultimelor încărcări {f['main_format']}"},
        {"label": "Trend", "value": times(f["growth_ratio"]), "note": "față de încărcările dinainte", **({"delta": f["trend"], "trend": trend} if trend else {})},
        {"label": "Engagement", "value": pct(f["engagement"]), "note": "like-uri și comentarii / vizualizări"}])
    for key in sections:
        if key == "abcd":
            if t := abcd_table(a, 8):
                add("table", t[0], kicker="Cadrul ABCD al Google", columns=t[1], rows=t[2], source=src_ai, notes=ABCD_NOTE)
            continue
        if key != "videos":
            cards(key)
            continue
        ranked = sorted([v for v in vids if v["views"] is not None], key=lambda v: -v["views"])
        shown = ranked[:5] if audience == "brand" else ranked
        which = f"Cele mai văzute {len(shown)} din {len(ranked)} analizate" if len(shown) < len(ranked) else "Videoclipurile analizate"
        rated = [v for v in shown if v["lift"] is not None]
        best = max(rated, key=lambda v: v["lift"], default=None)
        tk = [f"„{tidy(best['title'], 50)}” a strâns de {times(best['lift'])[1:]} ori cât e obișnuit pe canal pentru formatul lui."] if best and best["lift"] > 1 else []
        if best and best["reading"]["hook"]:
            tk.append("Începe așa: " + clean_text(best["reading"]["hook"], 150))
        if len(ranked) > 1:  # one bar compares nothing
            add("chart", f"„{tidy(ranked[0]['title'], 60)}” conduce videoclipurile analizate", kicker=which, source=src_yt, takeaways=tk,
                chart={"type": "bar", "categories": [tidy(v["title"], 34) for v in shown], "series": [{"name": "Vizualizări", "values": [v["views"] for v in shown]}], "highlight": 0})
        graded = audience != "brand"
        add("table", "Cum începe fiecare videoclip" if len(vids) > 1 else "Cum începe videoclipul", kicker="Primele cinci secunde", source=src_ai,
            columns=["Videoclip", *(["Față de obișnuit"] if graded else ["Vizualizări"]), "Deschidere", *(["Forța ei"] if graded else []), "Ton"],
            rows=[[tidy(v["title"], 48), (times(v["lift"]) if v["lift"] is not None else "prea nou") if graded else fmt_int(v["views"]), v["reading"]["hook_type"],
                   *([v["reading"]["hook_strength"]] if graded else []), clean_text(v["reading"]["tone"], 40)] for v in shown],
            notes="\n".join(f"{tidy(v['title'])}: {v['reading']['hook']} https://youtu.be/{v['id']}" for v in shown))
    marked = [c for c in a["collabs"] if c["brands"]]
    if audience == "brand" and marked:
        names = list(dict.fromkeys(b for c in marked for b in c["brands"]))[:6]
        add("table", "Creatorul a mai lucrat cu " + ", ".join(names[:3]), kicker="Colaborări vizibile pe YouTube", columns=["Videoclip", "Brand", "Publicat", "Vizualizări"], source=src_yt,
            rows=[[tidy(c["title"], 55), ", ".join(c["brands"]), day(c["published"]), fmt_int(c["views"])] for c in marked[:6]])
    add("closing", copy["closing"], kicker="Concluzii", takeaways=copy["takeaways"], points=copy["next_steps"])
    return {"title": f"{a['name']} · {'propunere de conținut' if audience == 'brand' else 'analiză de conținut'}", "theme": "wbt", "author": "WBT Influence Room",
            "date": datetime.now(BUCHAREST).strftime("%d.%m.%Y"), "slides": slides}


PAGE_CSS = CSS + """
.video { display: grid; grid-template-columns: 42mm 1fr; gap: 4mm; padding: 3mm 0; border-bottom: 1px solid #e5e7eb; break-inside: avoid; }
.video img { width: 42mm; border-radius: 1.5mm; display: block; }
.video h3, .claim h3 { font-size: 10.5pt; margin: 0 0 1mm; color: #1f2a4d; }
.video p, .claim p { margin: 0 0 1mm; }
.claim { break-inside: avoid; margin: 0 0 3.5mm; }
"""


def build_page(a: dict[str, Any], audience: str, copy: dict[str, Any], brand: str | None = None) -> str:
    """The same analysis as an A4 document, with every video and the moments it was judged on."""
    f, vids, by_id = a["figures"], a["videos"], {v["id"]: v for v in a["videos"]}
    sections = AUDIENCES[audience]["sections"]

    def link(i: str, s: int | None = None, text: str | None = None) -> str:
        return _link(f"https://www.youtube.com/watch?v={i}" + (f"&t={s}s" if s else ""), text or tidy(by_id[i]["title"], 60))

    parts = [f"<h1>{_e(a['name'])}</h1>",
             f'<div class="meta">{_e(_subtitle(copy, brand))}<br>WBT Influence Room · {_e(datetime.now(BUCHAREST).strftime("%d.%m.%Y"))} · {_link(a["url"], "canalul pe YouTube")}</div>',
             f'<div class="verdict"><b>Pe scurt</b><br>{_e(copy["message"])}</div>', f"<p>{_e(a['summary'])}</p>" if audience != "brand" else "",
             f"<p><b>{_e(stale(f))}.</b> Cifrele și observațiile descriu conținutul de până atunci.</p>" if stale(f) else "",
             '<div class="kpis">' + "".join(f'<div class="kpi"><b>{_e(v)}</b><span>{_e(k)}</span></div>' for v, k in [
                 (fmt_int(f["subs"]) if f["subs"] is not None else "ascunși", "abonați"), (fmt_int(f["views_median"]), "vizualizări obișnuite (mediana)"),
                 (times(f["growth_ratio"]), f"trend: {f['trend']}"), (pct(f["engagement"]), "engagement")]) + "</div>"]
    for key in sections:
        if key == "videos":
            graded = audience != "brand"
            shown = vids if graded else sorted((v for v in vids if v["views"] is not None), key=lambda v: -v["views"])[:5]
            parts.append(f"<h2>{'Videoclipul urmărit' if len(vids) == 1 else 'Videoclipurile urmărite' if graded else f'Cele mai văzute {len(shown)} din {len(vids)} videoclipuri analizate'}</h2>")
            for v in shown:
                r = v["reading"]
                cut = f" · urmărit până la {v['watched_s'] // 60}:{v['watched_s'] % 60:02d}" if v["watched_s"] < (v["duration_s"] or 0) else ""
                notes = [("Bine făcut", r["strengths"])] + ([("De îmbunătățit", r["weaknesses"])] if "limits" in sections else [])
                moments = "".join(f"<p><b>{label}:</b> " + "; ".join(f"{link(v['id'], m['s'], m['at'])} {_e(m['text'].rstrip('.'))}" for m in ms) + ".</p>" for label, ms in notes if ms)
                lift = f"{times(v['lift'])} față de obișnuit" if v["lift"] is not None else "prea nou ca să fie comparat"
                parts.append(f'<div class="video"><img src="https://i.ytimg.com/vi/{_e(v["id"])}/mqdefault.jpg" alt=""><div><h3>{link(v["id"])}</h3>'
                             f'<p class="small">{_e(v["role_label"]) + " · " if graded else ""}{fmt_int(v["views"])} vizualizări{" · " + _e(lift) if graded else ""} · {day(v["published"])}{_e(cut)}</p>'
                             f'<p><b>Deschidere{" (" + _e(r["hook_strength"]) + ")" if graded else ""}:</b> {_e(r["hook"])}</p>{moments}'
                             + (f'<p class="small">ABCD: {_e(abcd_line(r["abcd"]))}</p>' if graded else "") + "</div></div>")
            continue
        if key == "abcd":
            if t := abcd_table(a):
                parts += [f"<h2>{_e(t[0])}</h2>", _table(t[1], t[2]), f'<p class="small">{_e(ABCD_NOTE)}</p>']
            continue
        if not a[key]:
            continue
        parts.append(f"<h2>{_e(copy[key])}</h2>")
        for c in a[key]:
            extra = f"<p><b>Primele secunde:</b> {_e(c['hook'])} ({_e(c['format'])})</p>" if key == "ideas" else ""
            if key == "works" and not c["sets_apart"] and any(v["role"] == "weak" for v in vids):
                extra = '<p class="small">Apare și la clipurile mai slabe: e stilul canalului, nu o explicație pentru rezultate.</p>'
            parts.append(f'<div class="claim"><h3>{_e(c["title"])}</h3><p>{_e(c["text"])}</p>{extra}<p class="small">Pe baza: {", ".join(link(i) for i in c["videos"][:4])}</p></div>')
    if audience == "brand" and any(c["brands"] for c in a["collabs"]):
        parts += ["<h2>Colaborări vizibile pe YouTube</h2>", _table(["Videoclip", "Brand", "Publicat", "Vizualizări"], [
            [_link(f"https://www.youtube.com/watch?v={c['id']}", tidy(c["title"], 60)), ", ".join(c["brands"]), day(c["published"]), _Raw(fmt_int(c["views"]))] for c in a["collabs"] if c["brands"]])]
    parts += ["<h2>Pașii următori</h2>", "<ul>" + "".join(f"<li><b>{_e(s['title'])}</b>{': ' + _e(s['text']) if s['text'] else ''}</li>" for s in copy["next_steps"]) + "</ul>",
              "<h2>Cum a fost făcută analiza</h2>", f'<p class="small">Cifrele: YouTube Data API, citite la {day(a["read_at"])}; trendul și comparațiile cu mediana sunt calculate de WBT, nu de YouTube. '
              f'{watched(len(vids))} de {_e(a["model"])} la {day(a["analyzed_at"])}. {small_sample(a)} Observațiile sunt generate automat{": verifică-le înainte de a le trimite mai departe" if audience == "echipa" else ""}.</p>']
    return ('<!DOCTYPE html><html lang="ro"><head><meta charset="utf-8"><title>' + _e(a["name"]) + " · analiză de conținut</title><style>" + PAGE_CSS + "</style></head><body>"
            '<div class="noprint"><button onclick="window.print()">Salvează ca PDF</button></div><div class="wrap">' + "".join(parts) + "</div></body></html>")


def conflicts(kg, a: dict[str, Any], brand: str | None) -> list[str]:
    """Competitors of `brand` the creator has worked with, from the collaborations the radar could see."""
    bid = kg.resolve(brand, "brand") if brand else None
    rivals = set(kg.competitors(bid)) if bid else set()
    return [b["name"] for b in a["brands"] if b["id"] in rivals]


def present(kg, a: dict[str, Any], audience: str = "echipa", brand: Optional[str] = None, ask: Ask = gemini) -> dict[str, Any]:
    """Write the presentation and the page. Returns their links, as artifact cards."""
    if audience not in AUDIENCES:
        raise ValueError(f"Public necunoscut: {audience}. Alege: {', '.join(AUDIENCES)}.")
    brand = re.sub(r"\s+", " ", brand or "").strip()[:60] or None
    copy = write_copy(a, audience, brand, ask)
    deck, page = build_deck(a, audience, copy, brand), build_page(a, audience, copy, brand)
    config.EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    base = f"{stem(fold(a['name']))}-continut-{audience}-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}"
    (config.EXPORTS_DIR / f"{base}.html").write_text(page, encoding="utf-8")
    (config.EXPORTS_DIR / f"{base}.deck.json").write_text(json.dumps(deck, ensure_ascii=False), encoding="utf-8")
    title = f"{a['name']} · pentru {AUDIENCES[audience]['label']}"
    hit = conflicts(kg, a, brand)
    return {
        "status": "success", "audience": audience, "brand": brand, "slides": [s["title"] for s in deck["slides"]], "written_by_model": copy["written_by_model"],
        "warning": f"Creatorul a lucrat cu {', '.join(hit)}, concurent pentru {brand}: verifică exclusivitatea înainte de a trimite prezentarea." if hit else None,
        "deck_url": f"/api/exports/{base}.deck.json", "pdf_url": f"/api/exports/{base}.html",
        "artifacts": [
            {"title": f"{title} (prezentare)", "url": f"/api/exports/{base}.deck.json", "kind": "deck", "tool": "content_presentation", "google_client_id": config.GOOGLE_CLIENT_ID or None},
            {"title": f"{title} (PDF)", "url": f"/api/exports/{base}.html", "kind": "pdf", "tool": "content_presentation"},
        ],
    }
