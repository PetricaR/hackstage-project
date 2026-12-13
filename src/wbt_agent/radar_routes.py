"""HTTP API of the YouTube radar tab: search, roster audit, weekly changes and the prospects pipeline.

The handlers are plain `def`: FastAPI runs them in its thread pool, so YouTube calls do not block the event loop.
"""
from __future__ import annotations

import asyncio
import json
import logging
import queue
import threading
from pathlib import Path
from typing import Annotated, Any, Callable, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field

from wbt_agent import config, prospects
from wbt_agent.kg import get_kg

logger = logging.getLogger(__name__)
router = APIRouter()


def _client():
    from services.youtube_discovery import YouTubeClient

    return YouTubeClient()


def _fail(exc: Exception):
    from services.youtube_discovery import MissingKey, QuotaExceeded

    code = 503 if isinstance(exc, MissingKey) else 429 if isinstance(exc, QuotaExceeded) else 400
    raise HTTPException(status_code=code, detail=str(exc))


def _with_pipeline(cands: list[dict]) -> list[dict]:
    for c in cands:
        p = prospects.get(c["channel_id"])
        c["pipeline"] = {"status": p["status"], "notes": len(p["notes"])} if p else None
    return cands


@router.get("/api/radar/meta")
def radar_meta() -> dict[str, Any]:
    from services.youtube_radar import DISCLAIMER, TIERS

    c = _client()
    bt = Path(config.SESSIONS_DIR) / "youtube_backtest.json"
    backtest = None
    if bt.is_file():
        r = json.loads(bt.read_text(encoding="utf-8"))
        backtest = {"at": r.get("at"), "auc_within_tier": r.get("auc_within_tier"), "wbt_scored": r.get("wbt_scored")}
    kg = get_kg()
    models = sorted({kg.name(t) for t in kg.wbt_roster for a in kg.accounts.get(t, []) if (a.get("platform") or "").lower() == "youtube" and a.get("platform_id")})
    return {"like_talents": models, "categories": sorted(kg.taxonomy()), "tiers": list(TIERS), "statuses": prospects.STATUSES,
            "key_configured": bool(c.key), "units_today": c.units_today(), "units_budget": c.daily_units,
            "backtest": backtest, "validation": prospects.validation(), "disclaimer": DISCLAIMER}


class RadarParams(BaseModel):
    mode: Literal["recruit", "casting"] = "recruit"
    category: Optional[str] = Field(default=None, max_length=80)
    query: Optional[str] = Field(default=None, max_length=80)
    like: Optional[str] = Field(default=None, max_length=80)
    tier: Optional[Literal["emergent", "mid", "mare"]] = None
    brand: Optional[str] = Field(default=None, max_length=80)
    source: Literal["search", "graph", "both"] = "both"
    k: int = Field(default=10, ge=1, le=20)


def _search(p: RadarParams, progress=None) -> dict[str, Any]:
    from services.youtube_radar import radar

    res = radar(get_kg(), _client(), mode=p.mode, category=p.category or None, query=p.query or None, like=p.like or None, tier=p.tier,
                brand=p.brand or None, source=p.source, k=p.k, progress=progress)
    res["candidates"] = _with_pipeline(res["candidates"])
    return res


@router.get("/api/radar/youtube")
def radar_search(p: Annotated[RadarParams, Depends()]) -> dict[str, Any]:
    from services.youtube_discovery import YouTubeError

    try:
        return _search(p)
    except YouTubeError as exc:
        _fail(exc)


def _stream(work: Callable[[Callable[[str, int, int], None]], dict[str, Any]], failed: str) -> StreamingResponse:
    """A long job as Server-Sent Events: `progress` along the way, then `result` or `error`.

    The job runs in its own thread. When the browser goes away, it stops at the next step and spends nothing more.
    """
    from services.youtube_discovery import YouTubeError
    from services.youtube_radar import Cancelled

    events: queue.Queue[dict[str, Any]] = queue.Queue()
    gone = threading.Event()

    def progress(stage: str, done: int, total: int) -> None:
        if gone.is_set():
            raise Cancelled
        events.put({"type": "progress", "stage": stage, "done": done, "total": total})

    def run() -> None:
        try:
            events.put({"type": "result", "result": work(progress)})
        except Cancelled:
            pass
        except YouTubeError as exc:
            events.put({"type": "error", "message": str(exc)})
        except Exception:  # noqa: BLE001  the stream has started: the error must travel in it
            logger.exception("radar stream")
            events.put({"type": "error", "message": failed})

    async def stream():
        threading.Thread(target=run, daemon=True).start()
        idle = 0.0
        try:
            while True:
                try:
                    evt = events.get_nowait()
                except queue.Empty:
                    await asyncio.sleep(0.1)
                    idle += 0.1
                    if idle >= 10:  # keeps proxies from closing a quiet stream
                        idle = 0.0
                        yield ": ping\n\n"
                    continue
                idle = 0.0
                yield f"data: {json.dumps(evt, ensure_ascii=False, default=str)}\n\n"
                if evt["type"] != "progress":
                    return
        finally:
            gone.set()

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.get("/api/radar/youtube/stream")
async def radar_search_stream(p: Annotated[RadarParams, Depends()]) -> StreamingResponse:
    """The same search, with progress."""
    return _stream(lambda progress: _search(p, progress), "Căutarea a eșuat din cauza unei erori interne.")


ChannelId = Annotated[str, Query(pattern=r"^UC[\w-]{22}$")]


@router.get("/api/radar/content")
def radar_content(channel: ChannelId) -> dict[str, Any]:
    """The last content analysis of a channel, if there is one."""
    from services.content_analysis import saved

    return {"analysis": saved(_client(), channel)}


@router.get("/api/radar/content/stream")
async def radar_content_stream(channel: ChannelId) -> StreamingResponse:
    """Gemini watches a sample of the channel's videos (services/content_analysis.py), with progress."""
    from services.content_analysis import analyze_content

    return _stream(lambda progress: analyze_content(get_kg(), channel, _client(), progress=progress), "Analiza a eșuat din cauza unei erori interne.")


class PresentationBody(BaseModel):
    channel: str = Field(pattern=r"^UC[\w-]{22}$")
    audience: Literal["echipa", "creator", "brand"] = "echipa"
    brand: Optional[str] = Field(default=None, max_length=60)


@router.post("/api/radar/content/presentation")
def radar_content_presentation(body: PresentationBody) -> dict[str, Any]:
    """A presentation of the saved analysis, for one audience."""
    from services.content_analysis import saved
    from wbt_agent.content_deck import present

    a = saved(_client(), body.channel)
    if a is None:
        raise HTTPException(status_code=404, detail="Nu există o analiză a conținutului pentru acest canal. Fă întâi analiza.")
    return present(get_kg(), a, body.audience, body.brand if body.audience == "brand" else None)


@router.get("/api/radar/channel")
def radar_channel(ref: str = Query(min_length=3, max_length=200), mode: Literal["recruit", "casting"] = "recruit",
                  category: Optional[str] = Query(default=None, max_length=80), brand: Optional[str] = Query(default=None, max_length=80)) -> dict[str, Any]:
    """One channel in depth, from a link, an @handle or a channel id."""
    from services.youtube_discovery import YouTubeError
    from services.youtube_radar import analyze_channel

    try:
        res = analyze_channel(get_kg(), ref, _client(), mode=mode, category=category or None, brand=brand or None)
    except YouTubeError as exc:
        _fail(exc)
    _with_pipeline([res["candidate"]])
    p = prospects.get(res["candidate"]["channel_id"])
    res["prospect"] = {"status": p["status"], "notes": p["notes"], "history": p["history"]} if p else None
    return res


@router.get("/api/radar/roster-audit")
def radar_roster_audit() -> dict[str, Any]:
    from services.youtube_discovery import YouTubeError
    from services.youtube_radar import roster_audit

    try:
        return roster_audit(get_kg(), _client())
    except YouTubeError as exc:
        _fail(exc)


@router.get("/api/radar/changes")
def radar_changes() -> dict[str, Any]:
    return {"changes": prospects.changes()}


@router.post("/api/radar/weekly")
def radar_weekly() -> dict[str, Any]:
    from services.youtube_discovery import YouTubeError
    from services.youtube_radar import weekly

    try:
        return weekly(get_kg(), _client())
    except YouTubeError as exc:
        _fail(exc)


class LastRead(BaseModel):
    """The figures on the card when the channel was saved."""

    subs: Optional[int] = None
    agency: Optional[str] = None
    unmarked: Optional[int] = None
    growth: Optional[float] = None
    views_median: Optional[int] = None
    engagement: Optional[float] = None
    cadence: Optional[float] = None
    last_upload_days: Optional[int] = None


class ProspectBody(BaseModel):
    status: Optional[str] = None
    note: Optional[str] = Field(default=None, max_length=2000)
    mode: Optional[Literal["recruit", "casting"]] = None
    snapshot: Optional[dict[str, Any]] = None  # what the radar card showed: name, handle, avatar, recommendation, score, read_at
    last_read: Optional[LastRead] = None


@router.get("/api/prospects")
def list_prospects() -> dict[str, Any]:
    return {"prospects": prospects.list_all(), "statuses": prospects.STATUSES, "validation": prospects.validation()}


@router.get("/api/prospects/export.csv")
def export_prospects() -> Response:
    return Response("﻿" + prospects.export_csv(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="prospecti-youtube.csv"'})


@router.put("/api/prospects/{channel_id}")
def put_prospect(channel_id: str, body: ProspectBody) -> dict[str, Any]:
    snap = {k: v for k, v in (body.snapshot or {}).items() if k in ("name", "handle", "avatar", "recommendation", "score", "read_at")}
    if snap and body.last_read:
        snap["last_read"] = body.last_read.model_dump()
    try:
        return prospects.upsert(channel_id, status=body.status, note=body.note, mode=body.mode, snapshot=snap or None)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
