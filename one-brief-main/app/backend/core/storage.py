"""Content-addressed blob storage.

Local filesystem for dev. The interface is deliberately narrow (put/get/path) so it can
be swapped for S3/GCS without touching callers.
"""

import uuid
from pathlib import Path

from core.config import settings

_EXT_BY_MIME = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
}


def _root() -> Path:
    root = Path(settings.storage_dir)
    root.mkdir(parents=True, exist_ok=True)
    return root


def put(data: bytes, mime_type: str = "image/png") -> str:
    """Store bytes, return an asset id."""
    ext = _EXT_BY_MIME.get(mime_type, ".bin")
    asset_id = f"{uuid.uuid4().hex}{ext}"
    (_root() / asset_id).write_bytes(data)
    return asset_id


def get(asset_id: str) -> bytes:
    return path(asset_id).read_bytes()


def path(asset_id: str) -> Path:
    # Guard against traversal — asset ids are generated, never user-supplied paths.
    resolved = (_root() / asset_id).resolve()
    if not resolved.is_relative_to(_root().resolve()):
        raise ValueError(f"invalid asset id: {asset_id}")
    return resolved


def delete(asset_id: str | None) -> bool:
    """Remove a stored blob. True if there was one to remove.

    Forgiving on purpose — this is only ever called while tearing something down, and every
    way it can fail is a way of already being finished. A None id is a field that was never
    filled, a missing file is a blob already gone, and a bad id cannot name anything inside
    the store. None of those should stop a delete that is otherwise going through.
    """
    if not asset_id:
        return False
    try:
        target = path(asset_id)
    except ValueError:
        return False
    if not target.is_file():
        return False
    target.unlink()
    return True


def exists(asset_id: str) -> bool:
    try:
        return path(asset_id).is_file()
    except ValueError:
        return False


def mime_for(asset_id: str) -> str:
    suffix = Path(asset_id).suffix
    for mime, ext in _EXT_BY_MIME.items():
        if ext == suffix:
            return mime
    return "application/octet-stream"
