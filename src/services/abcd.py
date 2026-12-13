"""Google's ABCD framework for video (Attention, Branding, Connection, Direction), checked on what Gemini saw.

The criteria follow the open-source ABCD Detector (google-marketing-solutions/abcds-detector, Apache-2.0; not an official
Google product): its universal set, plus the partnership-ads and spoken call-to-action ones, which fit creator content.
The model only reports what it saw and when. Whether a criterion is met ("in the first 5 seconds", "in two different
ways", "at least 3 times") is decided here, so the same observations always get the same answer.

ABCD was made for ads. On a creator's ordinary video it is a guide, and the Branding part does not apply at all.
"""
from __future__ import annotations

import re
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

FIRST_S = 5  # "the first 5 seconds (up to 4.99s)"
LETTERS = {"A": "Atenție", "B": "Branding", "C": "Conexiune", "D": "Direcție"}


class Check(BaseModel):
    met: bool
    at: Optional[str] = Field(None, description="Primul moment în care se vede sau se aude, MM:SS; null dacă nu e îndeplinit")
    evidence: str = Field(description="Ce ai văzut sau auzit exact, ori ce lipsește, maximum 100 de caractere")


class BrandElement(BaseModel):
    kind: Literal["logo sau nume pe ecran", "nume rostit", "produs sau ambalaj", "jingle"]
    at: str = Field(description="Momentul apariției, MM:SS")


class AbcdSeen(BaseModel):
    early_message: Check = Field(description="Mesajul, o scenă puternică sau rezultatul apare în primele 5 secunde")
    tight_framing: Check = Field(description="Măcar un cadru strâns: o față, un produs sau un obiect ocupă cel puțin 30% din ecran")
    sound: Check = Field(description="Are sunet intenționat: voce, dialog, muzică sau efecte")
    on_screen_text: Check = Field(description="Are text suprapus, adăugat la montaj (nu etichete sau afișe filmate)")
    text_matches_speech: Check = Field(description="Textul suprapus repetă sau completează ce se aude în același moment")
    people: Check = Field(description="Apar oameni")
    early_face: Check = Field(description="O față se vede clar în primele 5 secunde")
    casual_language: Check = Field(description="Limbaj de zi cu zi, fără jargon")
    product_used: Check = Field(description="Cineva ține sau folosește produsul brandului promovat; false dacă nu e niciun brand promovat")
    visual_cta: Check = Field(description="Un îndemn la acțiune scris pe ecran (ex. „Abonează-te”, „Comandă acum”)")
    spoken_cta: Check = Field(description="Un îndemn la acțiune rostit")
    promoted_brand: Optional[str] = Field(None, description="Brandul promovat sau prezentat INTENȚIONAT. Null dacă nu e niciunul sau dacă un logo apare întâmplător")
    brand_elements: list[BrandElement] = Field(default_factory=list, description="Aparițiile distincte ale brandului promovat, în ordine, maximum 8")


# (letter, key, label). `early`: must happen in the first 5 seconds. `whole`: true of the whole video, so no moment is needed.
SEEN = [
    ("A", "early_message", "Mesaj sau scenă puternică în primele 5 secunde", "early"),
    ("A", "tight_framing", "Cadre strânse", ""),
    ("A", "sound", "Sunet intenționat", "whole"),
    ("A", "on_screen_text", "Text pe ecran", ""),
    ("A", "text_matches_speech", "Textul susține ce se aude", ""),
    ("C", "people", "Apar oameni", ""),
    ("C", "early_face", "O față în primele 5 secunde", "early"),
    ("C", "casual_language", "Limbaj de zi cu zi", "whole"),
    ("C", "product_used", "Produsul e folosit de cineva", "brand"),
    ("D", "visual_cta", "Îndemn scris pe ecran", ""),
    ("D", "spoken_cta", "Îndemn rostit", ""),
]


def seconds(at: str | None) -> int | None:
    m = re.fullmatch(r"\s*(?:(\d{1,2}):)?(\d{1,3}):(\d{2})(?:\.\d+)?\s*", at or "")
    return int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) if m else None


def clock(s: int) -> str:
    return f"{s // 60}:{s % 60:02d}"


def evaluate(seen: AbcdSeen, length_s: int) -> dict[str, Any]:
    """The criteria of one video. `met` is None when the model claims something without a moment that can be checked."""
    def moment(at: str | None) -> int | None:
        s = seconds(at)
        return s if s is not None and s <= length_s + 1 else None

    brand = (seen.promoted_brand or "").strip() or None
    out = []

    def add(letter: str, key: str, label: str, met: bool | None, s: int | None, evidence: str) -> None:
        out.append({"letter": letter, "key": key, "label": label, "met": met, "s": s if met else None, "at": clock(s) if met and s is not None else None, "evidence": evidence})

    for letter, key, label, rule in SEEN:
        c: Check = getattr(seen, key)
        if (rule == "brand" and not brand) or (key == "text_matches_speech" and not seen.on_screen_text.met):
            continue  # nothing to check: a missing caption is already counted once
        s = moment(c.at)
        met: bool | None = c.met
        if c.met and rule != "whole" and s is None:
            met = None
        elif c.met and rule == "early" and s >= FIRST_S:
            met = False
        add(letter, key, label, met, s, re.sub(r"\s+", " ", c.evidence).strip()[:160])
    if brand:
        els = sorted(((s, e.kind) for e in seen.brand_elements if (s := moment(e.at)) is not None))
        first = els[0][0] if els else None
        spoken = next((s for s, k in els if k in ("nume rostit", "jingle")), None)
        visual: list[int] = []
        for s in sorted({s for s, k in els if k not in ("nume rostit", "jingle")}):
            if not visual or s - visual[-1] >= 2:  # the same shot listed twice is one appearance
                visual.append(s)
        kinds = list(dict.fromkeys(k for _, k in els))
        early = next((s for s in visual if s < FIRST_S), None)
        add("B", "early_brand", "Brandul se vede în primele 5 secunde", early is not None, early,
            f"{brand}: se vede prima dată la {clock(visual[0])}" if visual else f"{brand} nu se vede pe ecran")
        add("B", "spoken_brand", "Brandul e rostit", spoken is not None, spoken, f"{brand}, rostit" if spoken is not None else f"{brand} nu e rostit")
        add("B", "two_ways", "Brandul apare în cel puțin 2 feluri", len(kinds) >= 2, first, ", ".join(kinds) or "niciun element găsit")
        add("B", "three_times", "Brandul se vede de cel puțin 3 ori", len(visual) >= 3, visual[0] if visual else None,
            f"{len(visual)} apariții vizuale" if len(visual) != 1 else "o apariție vizuală")
    out.sort(key=lambda c: "ABCD".index(c["letter"]))
    return {"brand": brand, "criteria": out, "letters": letters(out)}


def letters(criteria: list[dict]) -> list[dict]:
    """Met out of checked, by letter. Branding has no figure when nothing is promoted: that is not a zero."""
    rows = []
    for k, label in LETTERS.items():
        mine = [c for c in criteria if c["letter"] == k and c["met"] is not None]
        rows.append({"letter": k, "label": label, "met": sum(c["met"] for c in mine), "of": len(mine)})
    return rows


def compare(good: list[dict], weak: list[dict]) -> list[dict]:
    """Each criterion, in the videos above and under what is usual. Widest gap first: that is what tells them apart."""
    def count(evals: list[dict], key: str) -> tuple[int, int]:
        got = [c["met"] for e in evals for c in e["criteria"] if c["key"] == key and c["met"] is not None]
        return sum(got), len(got)

    rows = []
    for e in [*good, *weak]:
        for c in e["criteria"]:
            if any(r["key"] == c["key"] for r in rows):
                continue
            (gm, gn), (wm, wn) = count(good, c["key"]), count(weak, c["key"])
            gap = round(gm / gn - wm / wn, 2) if gn >= 2 and wn >= 2 else None  # one video on a side compares nothing
            rows.append({"letter": c["letter"], "key": c["key"], "label": c["label"], "good": [gm, gn], "weak": [wm, wn], "gap": gap})
    return sorted(rows, key=lambda r: (-abs(r["gap"] or 0), "ABCD".index(r["letter"])))
