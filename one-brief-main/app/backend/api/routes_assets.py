"""Serving stored images back to the frontend."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from core import storage

router = APIRouter(prefix="/assets", tags=["assets"])


@router.get("/{asset_id}")
async def get_asset(asset_id: str) -> FileResponse:
    if not storage.exists(asset_id):
        raise HTTPException(404, "asset not found")
    return FileResponse(
        storage.path(asset_id),
        media_type=storage.mime_for(asset_id),
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )
