"""HTTP API of the YouTube radar tab: search, roster audit, weekly changes and the prospects pipeline.

The handlers are plain `def`: FastAPI runs them in its thread pool, so YouTube calls do not block the event loop.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from wbt_agent import config, prospects
from wbt_agent.kg import get_kg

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
    return {"categories": sorted(get_kg().taxonomy()), "tiers": list(TIERS), "statuses": prospects.STATUSES,
            "key_configured": bool(c.key), "units_today": c.units_today(), "units_budget": c.daily_units,
            "backtest": backtest, "validation": prospects.validation(), "disclaimer": DISCLAIMER}


@router.get("/api/radar/youtube")
def radar_search(
    mode: Literal["recruit", "casting"] = "recruit",
    category: Optional[str] = None,
    query: Optional[str] = Query(default=None, max_length=80),
    like: Optional[str] = Query(default=None, max_length=80),
    tier: Optional[Literal["emergent", "mid", "mare"]] = None,
    brand: Optional[str] = Query(default=None, max_length=80),
    source: Literal["search", "graph", "both"] = "both",
    k: int = Query(default=10, ge=1, le=20),
) -> dict[str, Any]:
    from services.youtube_discovery import YouTubeError
    from services.youtube_radar import radar

    try:
        res = radar(get_kg(), _client(), mode=mode, category=category or None, query=query or None, like=like or None, tier=tier,
                    brand=brand or None, source=source, k=k)
    except YouTubeError as exc:
        _fail(exc)
    res["candidates"] = _with_pipeline(res["candidates"])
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


class ProspectBody(BaseModel):
    status: Optional[str] = None
    note: Optional[str] = Field(default=None, max_length=2000)
    mode: Optional[Literal["recruit", "casting"]] = None
    snapshot: Optional[dict[str, Any]] = None  # what the radar card showed: name, handle, avatar, recommendation, score, read_at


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
    try:
        return prospects.upsert(channel_id, status=body.status, note=body.note, mode=body.mode, snapshot=snap or None)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
