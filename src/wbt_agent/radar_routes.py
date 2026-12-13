"""HTTP API of the radar tabs (YouTube, Instagram): search, roster audit, weekly changes and the prospects pipeline.

`platform` picks the radar; without it a route answers for YouTube.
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


Platform = Literal["youtube", "instagram"]


def _client():
    from services.youtube_discovery import YouTubeClient

    return YouTubeClient()


def _ig_client():
    from services.instagram_discovery import InstagramClient

    return InstagramClient()


def _errors() -> tuple[type[Exception], ...]:
    """What a radar says in plain words: the user can act on it."""
    from services.instagram_discovery import InstagramError
    from services.youtube_discovery import YouTubeError

    return YouTubeError, InstagramError


def _fail(exc: Exception):
    from services.instagram_discovery import MissingToken, RateLimited, TokenExpired
    from services.youtube_discovery import MissingKey, QuotaExceeded

    code = 503 if isinstance(exc, (MissingKey, MissingToken, TokenExpired)) else 429 if isinstance(exc, (QuotaExceeded, RateLimited)) else 400
    raise HTTPException(status_code=code, detail=str(exc))


def _with_pipeline(cands: list[dict], platform: str = "youtube") -> list[dict]:
    for c in cands:
        p = prospects.get(c["channel_id"], platform)
        c["pipeline"] = {"status": p["status"], "notes": len(p["notes"])} if p else None
    return cands


def _backtest(platform: str) -> dict[str, Any] | None:
    bt = Path(config.SESSIONS_DIR) / f"{platform}_backtest.json"
    if not bt.is_file():
        return None
    r = json.loads(bt.read_text(encoding="utf-8"))
    return {"at": r.get("at"), "auc_within_tier": r.get("auc_within_tier"), "wbt_scored": r.get("wbt_scored")}


def _brands(kg) -> list[dict[str, Any]]:
    """The graph's brands a conflict can be checked against: those with a subcategory (competitors are in the same one)."""
    return sorted(({"id": n["id"], "name": n.get("name") or n["id"], "subcategory": (n.get("p") or {}).get("subcategory")}
                   for n in kg.nodes.values() if n["type"] == "brand" and (n.get("p") or {}).get("subcategory")), key=lambda b: b["name"].lower())


@router.get("/api/radar/meta")
def radar_meta(platform: Platform = "youtube") -> dict[str, Any]:
    from services.youtube_radar import DISCLAIMER, TIERS

    if platform == "instagram":
        from services.instagram_radar import DISCLAIMER as IG_DISCLAIMER
        from services.instagram_radar import roster_accounts
        from services.youtube_radar import GraphIndex

        ig, kg = _ig_client(), get_kg()
        return {"like_talents": sorted({kg.name(t) for t in roster_accounts(kg, GraphIndex(kg)).values()}), "categories": sorted(kg.taxonomy()),
                "tiers": list(TIERS), "statuses": prospects.STATUSES, "key_configured": bool(ig.token), "units_today": ig.usage() or 0, "units_budget": 100,
                "backtest": _backtest(platform), "validation": prospects.validation(platform), "brands": _brands(kg), "disclaimer": IG_DISCLAIMER}
    c = _client()
    kg = get_kg()
    models = sorted({kg.name(t) for t in kg.wbt_roster for a in kg.accounts.get(t, []) if (a.get("platform") or "").lower() == "youtube" and a.get("platform_id")})
    return {"like_talents": models, "categories": sorted(kg.taxonomy()), "tiers": list(TIERS), "statuses": prospects.STATUSES,
            "key_configured": bool(c.key), "units_today": c.units_today(), "units_budget": c.daily_units,
            "backtest": _backtest(platform), "validation": prospects.validation(), "brands": _brands(kg), "disclaimer": DISCLAIMER}


class RadarParams(BaseModel):
    mode: Literal["recruit", "casting"] = "recruit"
    category: Optional[str] = Field(default=None, max_length=80)
    query: Optional[str] = Field(default=None, max_length=80)
    like: Optional[str] = Field(default=None, max_length=80)
    tier: Optional[Literal["emergent", "mid", "mare"]] = None
    brand: Optional[str] = Field(default=None, max_length=80)
    source: Literal["search", "graph", "both"] = "both"
    k: int = Field(default=10, ge=1, le=200)
    prefilter: bool = True


def _search(p: RadarParams, progress=None, platform: str = "youtube") -> dict[str, Any]:
    if platform == "instagram":
        from services.instagram_radar import radar
    else:
        from services.youtube_radar import radar

    res = radar(get_kg(), _ig_client() if platform == "instagram" else _client(), mode=p.mode, category=p.category or None, query=p.query or None, like=p.like or None, tier=p.tier,
                brand=p.brand or None, source=p.source, k=p.k, progress=progress,
                prefilter_fn="auto" if p.prefilter else None)
    res["candidates"] = _with_pipeline(res["candidates"], platform)
    return res


@router.get("/api/radar/youtube")
def radar_search(p: Annotated[RadarParams, Depends()]) -> dict[str, Any]:
    try:
        return _search(p)
    except _errors() as exc:
        _fail(exc)


@router.get("/api/radar/instagram")
def radar_search_instagram(p: Annotated[RadarParams, Depends()]) -> dict[str, Any]:
    try:
        return _search(p, platform="instagram")
    except _errors() as exc:
        _fail(exc)


def _stream(work: Callable[[Callable[[str, int, int], None]], dict[str, Any]], failed: str) -> StreamingResponse:
    """A long job as Server-Sent Events: `progress` along the way, then `result` or `error`.

    The job runs in its own thread. When the browser goes away, it stops at the next step and spends nothing more.
    """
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
        except _errors() as exc:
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


@router.get("/api/radar/instagram/stream")
async def radar_search_instagram_stream(p: Annotated[RadarParams, Depends()]) -> StreamingResponse:
    return _stream(lambda progress: _search(p, progress, "instagram"), "Căutarea a eșuat din cauza unei erori interne.")


ChannelId = Annotated[str, Query(pattern=r"^UC[\w-]{22}$")]


@router.get("/api/radar/content")
def radar_content(channel: ChannelId) -> dict[str, Any]:
    """The last content analysis of a channel, if there is one."""
    from services.content_analysis import saved

    return {"analysis": saved(_client(), channel)}


@router.get("/api/radar/content/stream")
async def radar_content_stream(channel: ChannelId, videos: Annotated[Optional[str], Query(pattern=r"^[\w-]{11}(,[\w-]{11})*$", max_length=200)] = None) -> StreamingResponse:
    """Gemini watches a sample of the channel's videos, or the ones in `videos` (services/content_analysis.py), with progress."""
    from services.content_analysis import analyze_content

    return _stream(lambda progress: analyze_content(get_kg(), channel, _client(), progress=progress, chosen=videos.split(",") if videos else None), "Analiza a eșuat din cauza unei erori interne.")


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
                  category: Optional[str] = Query(default=None, max_length=80), brand: Optional[str] = Query(default=None, max_length=80), platform: Platform = "youtube") -> dict[str, Any]:
    """One channel or account in depth, from a link, an @handle or an id."""
    from services.instagram_radar import analyze_account
    from services.youtube_radar import analyze_channel

    try:
        if platform == "instagram":
            res = analyze_account(get_kg(), ref, _ig_client(), mode=mode, category=category or None, brand=brand or None)
        else:
            res = analyze_channel(get_kg(), ref, _client(), mode=mode, category=category or None, brand=brand or None)
    except _errors() as exc:
        _fail(exc)
    _with_pipeline([res["candidate"]], platform)
    p = prospects.get(res["candidate"]["channel_id"], platform)
    res["prospect"] = {"status": p["status"], "notes": p["notes"], "history": p["history"]} if p else None
    return res


@router.get("/api/radar/roster-audit")
def radar_roster_audit(platform: Platform = "youtube") -> dict[str, Any]:
    from services import instagram_radar, youtube_radar

    try:
        if platform == "instagram":
            return instagram_radar.roster_audit(get_kg(), _ig_client())
        return youtube_radar.roster_audit(get_kg(), _client())
    except _errors() as exc:
        _fail(exc)


@router.get("/api/radar/changes")
def radar_changes(platform: Platform = "youtube") -> dict[str, Any]:
    return {"changes": prospects.changes(platform)}


@router.post("/api/radar/weekly")
def radar_weekly(platform: Platform = "youtube") -> dict[str, Any]:
    from services import instagram_radar, youtube_radar

    try:
        if platform == "instagram":
            return instagram_radar.weekly(get_kg(), _ig_client())
        return youtube_radar.weekly(get_kg(), _client())
    except _errors() as exc:
        _fail(exc)


class LastRead(BaseModel):
    """The figures on the card when the channel was saved."""

    subs: Optional[int] = None
    agency: Optional[str] = None
    unmarked: Optional[int] = None
    growth: Optional[float] = None
    views_median: Optional[int] = None
    interactions_median: Optional[int] = None  # Instagram accounts judged on feed posts
    engagement: Optional[float] = None
    cadence: Optional[float] = None
    last_upload_days: Optional[int] = None


class BrandTie(BaseModel):
    """A graph brand seen in the posts the radar read (its disclosure check's brand_years)."""

    brand_id: str = Field(max_length=120)
    year: int = Field(ge=2000, le=2100)
    videos: int = Field(default=1, ge=1, le=1000)


def _graph_ties(ties: list[BrandTie]) -> list[dict[str, Any]]:
    kg = get_kg()
    return prospects.brand_ties([t.model_dump() for t in ties if kg.nodes.get(t.brand_id, {}).get("type") == "brand"])


class ProspectBody(BaseModel):
    status: Optional[str] = None
    note: Optional[str] = Field(default=None, max_length=2000)
    mode: Optional[Literal["recruit", "casting"]] = None
    snapshot: Optional[dict[str, Any]] = None  # what the radar card showed: name, handle, avatar, recommendation, score, read_at
    last_read: Optional[LastRead] = None
    brand_ties: Optional[list[BrandTie]] = Field(default=None, max_length=prospects.MAX_TIES)
    graph_talent: Optional[str] = Field(default=None, max_length=120)


@router.get("/api/prospects")
def list_prospects(platform: Platform = "youtube") -> dict[str, Any]:
    return {"prospects": prospects.list_all(platform), "statuses": prospects.STATUSES, "validation": prospects.validation(platform)}


@router.get("/api/prospects/export.csv")
def export_prospects(platform: Platform = "youtube") -> Response:
    return Response("﻿" + prospects.export_csv(platform), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="prospecti-{platform}.csv"'})


@router.put("/api/prospects/{channel_id}")
def put_prospect(channel_id: str, body: ProspectBody, platform: Platform = "youtube") -> dict[str, Any]:
    snap = {k: v for k, v in (body.snapshot or {}).items() if k in ("name", "handle", "avatar", "recommendation", "score", "read_at")}
    if snap and body.last_read:
        snap["last_read"] = body.last_read.model_dump()
    if snap and body.brand_ties is not None:
        snap["brand_ties"] = _graph_ties(body.brand_ties)
    if snap and "graph_talent" in body.model_fields_set:
        tid = body.graph_talent
        snap["graph_talent"] = tid if tid and get_kg().nodes.get(tid, {}).get("type") == "talent" else None
    try:
        return prospects.upsert(channel_id, status=body.status, note=body.note, mode=body.mode, snapshot=snap or None, platform=platform)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class AllConflictsBody(BaseModel):
    brand_ties: list[BrandTie] = Field(default_factory=list, max_length=prospects.MAX_TIES)
    talent_id: Optional[str] = Field(default=None, max_length=120)
    window_years: int = Field(default=1, ge=0, le=5)


class ConflictBody(AllConflictsBody):
    brand: str = Field(min_length=1, max_length=120)


@router.post("/api/radar/conflicts")
def radar_conflicts(body: AllConflictsBody) -> dict[str, Any]:
    """The check of /api/radar/conflict against every graph brand at once. Reads nothing from YouTube or Instagram either."""
    return get_kg().check_creator_all([t.model_dump() for t in body.brand_ties], body.talent_id, body.window_years)


@router.post("/api/radar/conflict")
def radar_conflict(body: ConflictBody) -> dict[str, Any]:
    """Would this creator clash with a brand: competitors in the posts the radar read, and in the graph when it knows them.
    Reads nothing from YouTube or Instagram: the brands come from the channel page already open."""
    res = get_kg().check_creator(body.brand, [t.model_dump() for t in body.brand_ties], body.talent_id, body.window_years)
    if res["status"] == "not_found":
        raise HTTPException(status_code=404, detail=f"Brandul „{body.brand}” nu e în graf.")
    return res


@router.get("/api/graph/prospects")
def graph_prospects() -> dict[str, Any]:
    """The pipeline of both radars as a layer over the graph. Drawn by the UI, never written into the graph."""
    rows = [p for platform in prospects.PATTERNS for p in prospects.list_all(platform)]
    return get_kg().prospect_layer(rows)
