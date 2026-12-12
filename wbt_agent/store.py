"""Sessions on disk: one JSON file per session under data_sessions/. The source of truth for
messages, talents, artifacts and the workflow; ADK's in-memory session is rebuilt from it."""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import re
import uuid
from pathlib import Path
from typing import Any

from wbt_agent import config
from wbt_agent.workflow import empty_workflow, normalize_workflow

DEFAULT_TITLE = "Brief nou"
_SID = re.compile(r"^[A-Za-z0-9_-]{1,80}$")


def _now() -> str:
    return dt.datetime.now(dt.UTC).isoformat()


def new_session_id() -> str:
    return f"sess-{uuid.uuid4().hex[:12]}"


def valid_session_id(sid: str) -> bool:
    return bool(_SID.match(sid or ""))


class SessionStore:
    def __init__(self, root: Path | None = None) -> None:
        self.root = Path(root or config.SESSIONS_DIR)
        self._lock = asyncio.Lock()

    def _path(self, user_id: str, sid: str) -> Path:
        if not valid_session_id(sid) or not valid_session_id(user_id):
            raise ValueError("invalid id")
        return self.root / user_id / f"{sid}.json"

    def _blank(self, sid: str) -> dict[str, Any]:
        now = _now()
        return {
            "session_id": sid,
            "title": DEFAULT_TITLE,
            "created_at": now,
            "updated_at": now,
            "preview": "",
            "messages": [],
            "artifacts": [],
            "listings": [],
            "talents": [],
            "workflow": empty_workflow(),
        }

    def _read(self, user_id: str, sid: str) -> dict[str, Any] | None:
        p = self._path(user_id, sid)
        if not p.exists():
            return None
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        data["workflow"] = normalize_workflow(data.get("workflow"))
        data.setdefault("talents", [])
        data.setdefault("listings", [])
        return data

    def _write(self, user_id: str, data: dict[str, Any]) -> None:
        p = self._path(user_id, data["session_id"])
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        tmp.replace(p)

    async def list_sessions(self, user_id: str) -> list[dict[str, Any]]:
        async with self._lock:
            folder = self.root / user_id
            items = []
            for p in folder.glob("*.json") if folder.exists() else []:
                s = await asyncio.to_thread(self._read, user_id, p.stem)
                if not s:
                    continue
                wf = s["workflow"]
                done = sum(1 for st in wf["steps"].values() if st["status"] in ("done", "skipped"))
                items.append(
                    {
                        "session_id": s["session_id"],
                        "title": s.get("title") or DEFAULT_TITLE,
                        "created_at": s.get("created_at", ""),
                        "updated_at": s.get("updated_at", ""),
                        "message_count": len(s.get("messages", [])),
                        "artifact_count": len(s.get("artifacts", [])),
                        "listing_count": len(s.get("talents", [])),
                        "preview": s.get("preview", ""),
                        "brand": wf.get("brand"),
                        "steps_done": done,
                    }
                )
            items.sort(key=lambda x: x.get("updated_at") or "", reverse=True)
            return items

    async def create(self, user_id: str, sid: str | None = None) -> dict[str, Any]:
        async with self._lock:
            data = self._blank(sid or new_session_id())
            await asyncio.to_thread(self._write, user_id, data)
            return data

    async def get(self, user_id: str, sid: str, create: bool = False) -> dict[str, Any] | None:
        async with self._lock:
            data = await asyncio.to_thread(self._read, user_id, sid)
            if data is None and create:
                data = self._blank(sid)
                await asyncio.to_thread(self._write, user_id, data)
            return data

    async def rename(self, user_id: str, sid: str, title: str) -> dict[str, Any] | None:
        async with self._lock:
            data = await asyncio.to_thread(self._read, user_id, sid)
            if data is None:
                return None
            data["title"] = title.strip()[:120] or DEFAULT_TITLE
            data["updated_at"] = _now()
            await asyncio.to_thread(self._write, user_id, data)
            return data

    async def delete(self, user_id: str, sid: str) -> None:
        async with self._lock:
            p = self._path(user_id, sid)
            if p.exists():
                p.unlink()

    async def append_turn(
        self,
        user_id: str,
        sid: str,
        user_msg: dict[str, Any],
        agent_msg: dict[str, Any],
        *,
        workflow: dict[str, Any] | None,
        talents: list[dict[str, Any]],
        artifacts: list[dict[str, Any]],
    ) -> dict[str, Any]:
        async with self._lock:
            data = await asyncio.to_thread(self._read, user_id, sid) or self._blank(sid)
            data["messages"] += [user_msg, agent_msg]
            data["updated_at"] = _now()
            text = re.sub(r"\s+", " ", (user_msg.get("text") or "").strip())
            if workflow:
                data["workflow"] = normalize_workflow(workflow)
            brand = data["workflow"].get("brand")
            if data.get("title") in (None, "", DEFAULT_TITLE) and (brand or text):
                data["title"] = (f"{brand} · " if brand else "") + text[:56]
            data["preview"] = (agent_msg.get("text") or text)[:140]
            if talents:  # the latest proposal replaces the previous cards
                data["talents"] = talents
            seen = {a.get("url") for a in data.get("artifacts", [])}
            for a in artifacts:
                if a.get("url") and a["url"] not in seen:
                    data.setdefault("artifacts", []).insert(0, a)
                    seen.add(a["url"])
            await asyncio.to_thread(self._write, user_id, data)
            return data
