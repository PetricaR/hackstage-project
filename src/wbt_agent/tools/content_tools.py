"""Content analysis of a YouTube channel, and the presentation made from it when the user asks."""
from __future__ import annotations

import asyncio
import re
from typing import Any, Optional

from services.content_analysis import STALE_DAYS
from wbt_agent.kg import get_kg
from wbt_agent.tools.discovery_tools import EXTERNAL_PREFIX


def _model_view(a: dict[str, Any]) -> dict[str, Any]:
    """What the agent talks about; every idea keeps the titles of its videos."""
    vids = {v["id"]: v for v in a["videos"]}

    def claims(key: str) -> list[dict]:
        return [{**{k: v for k, v in c.items() if k not in ("videos", "missing_in")},
                 "videos": [{"title": vids[i]["title"], "url": f"https://www.youtube.com/watch?v={i}"} for i in c["videos"][:3]]} for c in a[key]]

    return {
        "status": "success", "id": EXTERNAL_PREFIX + a["channel_id"], "name": a["name"], "url": a["url"], "analyzed_at": a["analyzed_at"], "read_at": a["read_at"],
        "figures": a["figures"], "inactive_days": a["figures"]["last_upload_days"] if (a["figures"]["last_upload_days"] or 0) > STALE_DAYS else None, "headline": a["headline"], "summary": a["summary"],
        **{k: claims(k) for k in ("pillars", "works", "limits", "recommendations", "ideas", "brand_fit")},
        "videos": [{"title": v["title"], "role": v["role_label"], "views": v["views"], "lift": v["lift"], "hook": v["reading"]["hook"], "hook_strength": v["reading"]["hook_strength"],
                    "abcd": v["reading"]["abcd"]["letters"], "watched_s": v["watched_s"], "duration_s": v["duration_s"]} for v in a["videos"]],
        "abcd": a["abcd"], "chosen_by_user": a.get("chosen", False),
        "not_watched": [x["title"] for x in a["failed"]], "note": "Un singur videoclip urmărit: observații despre el, nu despre canal." if len(a["videos"]) == 1 else f"{len(a['videos'])} videoclipuri urmărite: observații, nu dovezi de cauzalitate.",
    }


async def analyze_content(channel: str, refresh: bool = False, videos: Optional[list[str]] = None) -> dict[str, Any]:
    """Analizează CONȚINUTUL unui canal YouTube: Gemini urmărește până la 8 videoclipuri (peste, la și sub obișnuitul
    canalului) și spune temele, ce deosebește videoclipurile bune, ce se poate îmbunătăți, recomandări, idei noi și
    potrivirea cu branduri, fiecare cu videoclipurile pe care se bazează. Durează 1–2 minute. NU face prezentarea.

    Args:
        channel: Link de canal sau de videoclip, @handle sau id-ul dintr-un rezultat youtube_radar ("youtube:UC…").
            Pentru un link de videoclip, acel videoclip intră sigur în analiză.
        refresh: True doar dacă utilizatorul cere o analiză nouă; altfel se refolosește cea din ultimele 7 zile.
        videos: 1–12 linkuri de videoclipuri de pe același canal, doar când utilizatorul le alege el. Atunci sunt
            urmărite exact acelea, nu eșantionul automat.

    Returns:
        {"status", "headline", "works", "limits", "recommendations", "ideas", "brand_fit", "videos", "figures", ...}.
    """
    from services.content_analysis import analyze_content as run
    from services.content_analysis import latest_or_new
    from services.youtube_check import video_id
    from services.youtube_discovery import YouTubeError

    ref = channel.removeprefix(EXTERNAL_PREFIX).strip()
    ids = [video_id(v) or v.strip() for v in videos or []]
    if bad := [v for v in ids if not re.fullmatch(r"[\w-]{11}", v)]:
        return {"status": "error", "error_message": f"Nu recunosc videoclipurile: {', '.join(bad)}. E nevoie de linkuri YouTube de videoclip."}
    fresh = refresh or bool(video_id(ref))  # a video link asks about that video, which the saved analysis may not have
    try:
        if ids:
            return _model_view(await asyncio.to_thread(run, get_kg(), ref, chosen=ids))
        return _model_view(await asyncio.to_thread(run if fresh else latest_or_new, get_kg(), ref))
    except YouTubeError as exc:
        return {"status": "error", "error_message": str(exc)}


async def check_video_abcd(video: str, brand: Optional[str] = None) -> dict[str, Any]:
    """Verifică UN videoclip YouTube după cadrul ABCD al Google pentru reclame (Atenție, Branding, Conexiune, Direcție):
    ce criterii îndeplinește, la ce moment și ce lipsește. Potrivit pentru o reclamă sau o colaborare. 30–90 de secunde.

    Args:
        video: Link YouTube de videoclip (public).
        brand: Brandul promovat, dacă utilizatorul îl spune. Fără el, Gemini îl recunoaște dacă e promovat vizibil.

    Returns:
        {"status", "title", "brand", "letters": [{letter, label, met, of}], "criteria": [{label, met, at, evidence}], ...}.
        `of` = 0 la Branding: nu se promovează nimic. `met` = null: neverificabil.
    """
    from services.content_analysis import check_video
    from services.youtube_discovery import YouTubeError

    try:
        res = await asyncio.to_thread(check_video, video, brand)
    except YouTubeError as exc:
        return {"status": "error", "error_message": str(exc)}
    r = res.pop("reading")
    return res | r["abcd"] | {"summary": r["summary"], "hook": r["hook"], "strengths": r["strengths"], "weaknesses": r["weaknesses"],
                              "note": "Evaluare WBT cu Gemini după criteriile ABCD, nu un scor oficial Google."}


async def content_presentation(channel: str, audience: str = "echipa", brand: Optional[str] = None) -> dict[str, Any]:
    """Face o prezentare profesionistă (PowerPoint sau Google Slides, plus PDF) din analiza de conținut a unui canal YouTube.
    Se apelează DOAR când utilizatorul cere o prezentare. Refolosește analiza din ultimele 7 zile sau o face acum.

    Args:
        channel: Link de canal, @handle sau "youtube:UC…".
        audience: "echipa" (intern, tot ce s-a găsit), "creator" (ce îi iese, ce îmbunătățește, ce filmează) sau
            "brand" (prezintă creatorul unui brand; fără note, critici sau comparația cu videoclipurile slabe).
        brand: Numele brandului căruia i se prezintă (opțional, doar pentru audience="brand").

    Returns:
        {"status", "slides": [titluri], "pdf_url", "warning"}. PowerPoint și Google Slides se deschid din cardul de sub răspuns, nu dintr-un link. `warning` = posibil conflict de exclusivitate: spune-l utilizatorului.
    """
    from services.content_analysis import latest_or_new
    from services.youtube_discovery import YouTubeError
    from wbt_agent import content_deck

    def work() -> dict[str, Any]:
        kg = get_kg()
        return content_deck.present(kg, latest_or_new(kg, channel), audience, brand if audience == "brand" else None)

    try:
        res = await asyncio.to_thread(work)
    except (YouTubeError, ValueError) as exc:
        return {"status": "error", "error_message": str(exc)}
    return {k: v for k, v in res.items() if k not in ("artifacts", "deck_url")} | {"_ui": {"artifacts": res["artifacts"]}}
