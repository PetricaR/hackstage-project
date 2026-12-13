"""Scouting pipeline: one JSON per YouTube channel in var/prospects/ (private, in .gitignore).

The agency's own data (status, notes, who moved it) is kept. What came from the YouTube API (name, handle,
avatar, last read) is refreshed by the weekly run and blanked once it is older than 30 days
(YouTube API Services Developer Policies III.E.4).
"""
from __future__ import annotations

import csv
import io
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from wbt_agent import config

STATUSES = ["nou", "de urmărit", "contactat", "în discuții", "semnat", "nu încă", "refuzat"]
API_FIELDS = ("name", "handle", "avatar", "last_read")
CHANNEL_RE = re.compile(r"^UC[\w-]{22}$")


def _dir() -> Path:
    d = Path(config.PROSPECTS_DIR)
    d.mkdir(parents=True, exist_ok=True)
    return d


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _path(cid: str) -> Path:
    if not CHANNEL_RE.match(cid or ""):
        raise ValueError(f"Id de canal YouTube invalid: {cid!r}")
    return _dir() / f"{cid}.json"


def get(cid: str) -> dict[str, Any] | None:
    p = _path(cid)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def list_all() -> list[dict[str, Any]]:
    out = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(_dir().glob("UC*.json"))]
    return sorted(out, key=lambda p: p.get("updated_at", ""), reverse=True)


def _write(p: dict[str, Any]) -> dict[str, Any]:
    _path(p["channel_id"]).write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def upsert(cid: str, status: str | None = None, note: str | None = None, by: str = "local", mode: str | None = None,
           snapshot: dict[str, Any] | None = None) -> dict[str, Any]:
    """Add the channel to the pipeline, or move it. `snapshot` = what the radar showed (name, handle, avatar)."""
    if status is not None and status not in STATUSES:
        raise ValueError(f"Status necunoscut: {status}. Variante: {', '.join(STATUSES)}")
    now = _now().isoformat()
    p = get(cid) or {"channel_id": cid, "url": f"https://www.youtube.com/channel/{cid}", "status": "nou", "notes": [], "history": [],
                     "added_at": now, "added_by": by, "mode": mode or "recruit"}
    if snapshot:
        p.update({k: snapshot.get(k) for k in ("name", "handle", "avatar") if snapshot.get(k)})
        p["api_read_at"] = snapshot.get("read_at") or now
        if snapshot.get("last_read"):  # the figures on the card: the first weekly run compares with them
            p["last_read"] = {"at": p["api_read_at"], **snapshot["last_read"]}
        if snapshot.get("recommendation"):
            p["radar"] = {"recommendation": snapshot["recommendation"], "score": snapshot.get("score"), "at": snapshot.get("read_at") or now}
    if status and status != p["status"] or not p["history"]:
        p["history"].append({"status": status or p["status"], "at": now, "by": by})
        p["status"] = status or p["status"]
    if note and note.strip():
        p["notes"].append({"text": note.strip()[:2000], "at": now, "by": by})
    p["updated_at"] = now
    return _write(p)


def refresh(cid: str, api: dict[str, Any]) -> dict[str, Any] | None:
    p = get(cid)
    if not p:
        return None
    p.update({k: v for k, v in api.items() if k in API_FIELDS})
    p["api_read_at"] = _now().isoformat()
    return _write(p)


def purge_stale(now: datetime | None = None) -> int:
    """Blank YouTube data not refreshed in 30 days; the agency's notes and status stay."""
    now = now or _now()
    n = 0
    for p in list_all():
        at = p.get("api_read_at")
        try:
            stale = not at or now - datetime.fromisoformat(at) > timedelta(days=30)
        except ValueError:
            stale = True
        if stale and any(p.get(k) for k in API_FIELDS):
            for k in API_FIELDS:
                p.pop(k, None)
            _write(p)
            n += 1
    return n


def save_changes(changes: list[dict[str, Any]], now: datetime | None = None) -> None:
    now = now or _now()
    path = _dir() / "changes.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    keep = [c for c in old if now - datetime.fromisoformat(c["at"]) <= timedelta(days=30)]
    keep = [{**c, "at": now.isoformat()} for c in changes] + keep
    path.write_text(json.dumps(keep, ensure_ascii=False, indent=2), encoding="utf-8")


def changes() -> list[dict[str, Any]]:
    path = _dir() / "changes.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def export_csv() -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["canal", "nume", "handle", "status", "mod", "recomandare radar", "scor radar (calculat de WBT)", "abonați", "vizualizări tipice", "trend", "adăugat", "actualizat", "note"])
    for p in list_all():
        r, lr = p.get("radar") or {}, p.get("last_read") or {}
        w.writerow([p["url"], p.get("name", ""), p.get("handle", ""), p["status"], p.get("mode", ""),
                    (r.get("recommendation") or {}).get("decision", ""), r.get("score", ""), lr.get("subs") or "", lr.get("views_median") or "", lr.get("growth") or "", p["added_at"][:10], p["updated_at"][:10],
                    " | ".join(n["text"] for n in p["notes"])])
    return buf.getvalue()


ADVANCED = {"contactat", "în discuții", "semnat"}


def validation() -> dict[str, Any]:
    """Prospective proof of the radar: what agents did with its recommendations."""
    rows: dict[str, dict[str, int]] = {}
    for p in list_all():
        rec = ((p.get("radar") or {}).get("recommendation") or {}).get("decision")
        if not rec or p["status"] in ("nou", "de urmărit"):
            continue  # no human decision yet
        r = rows.setdefault(rec, {"advanced": 0, "refused": 0, "not_yet": 0})
        if p["status"] in ADVANCED:
            r["advanced"] += 1
        elif p["status"] == "refuzat":
            r["refused"] += 1
        else:
            r["not_yet"] += 1
    pos = [rows.get(k) for k in ("Semnează", "Propune") if rows.get(k)]
    adv = sum(r["advanced"] for r in pos)
    decided = sum(r["advanced"] + r["refused"] for r in pos)
    return {"by_recommendation": rows, "precision": round(adv / decided, 2) if decided else None, "decided": decided,
            "note": "Precizie = recomandări „Semnează”/„Propune” duse de agenți la contactat sau mai departe, din cele decise."}

