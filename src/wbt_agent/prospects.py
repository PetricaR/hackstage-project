"""Scouting pipeline: one JSON per YouTube channel or Instagram account in var/prospects/ (private, in .gitignore).

Every function takes the platform; a YouTube channel is the default. An Instagram account is kept as ig_<username>.json.
The agency's own data (status, notes, who moved it) is kept. What came from the platform's API (name, handle,
avatar, last read, the graph brands seen in the posts and the graph talent the account matched) is refreshed by the weekly run and blanked once it is older than 30 days
(YouTube API Services Developer Policies III.E.4; the same rule is kept for Instagram).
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
API_FIELDS = ("name", "handle", "avatar", "last_read", "brand_ties", "graph_talent")
MAX_TIES = 30
CHANNEL_RE = re.compile(r"^UC[\w-]{22}$")
IG_HANDLE_RE = re.compile(r"^[a-z0-9._]{1,30}\Z")  # as Instagram writes usernames; it is part of a file name
PATTERNS = {"youtube": "UC*.json", "instagram": "ig_*.json"}


def _dir() -> Path:
    d = Path(config.PROSPECTS_DIR)
    d.mkdir(parents=True, exist_ok=True)
    return d


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _path(cid: str, platform: str = "youtube") -> Path:
    if platform == "instagram":
        if not IG_HANDLE_RE.match(cid or ""):
            raise ValueError(f"Username Instagram invalid: {cid!r}")
        return _dir() / f"ig_{cid}.json"
    if platform != "youtube":
        raise ValueError(f"Platformă necunoscută: {platform!r}")
    if not CHANNEL_RE.match(cid or ""):
        raise ValueError(f"Id de canal YouTube invalid: {cid!r}")
    return _dir() / f"{cid}.json"


def get(cid: str, platform: str = "youtube") -> dict[str, Any] | None:
    p = _path(cid, platform)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def list_all(platform: str = "youtube") -> list[dict[str, Any]]:
    out = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(_dir().glob(PATTERNS[platform]))]
    return sorted(out, key=lambda p: p.get("updated_at", ""), reverse=True)


def _write(p: dict[str, Any]) -> dict[str, Any]:
    _path(p["channel_id"], p.get("platform", "youtube")).write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def upsert(cid: str, status: str | None = None, note: str | None = None, by: str = "local", mode: str | None = None,
           snapshot: dict[str, Any] | None = None, platform: str = "youtube") -> dict[str, Any]:
    """Add the channel to the pipeline, or move it. `snapshot` = what the radar showed (name, handle, avatar)."""
    if status is not None and status not in STATUSES:
        raise ValueError(f"Status necunoscut: {status}. Variante: {', '.join(STATUSES)}")
    now = _now().isoformat()
    url = f"https://www.instagram.com/{cid}/" if platform == "instagram" else f"https://www.youtube.com/channel/{cid}"
    p = get(cid, platform) or {"channel_id": cid, "platform": platform, "url": url, "status": "nou", "notes": [], "history": [],
                     "added_at": now, "added_by": by, "mode": mode or "recruit"}
    if snapshot:
        p.update({k: snapshot.get(k) for k in ("name", "handle", "avatar") if snapshot.get(k)})
        p["api_read_at"] = snapshot.get("read_at") or now
        if snapshot.get("last_read"):  # the figures on the card: the first weekly run compares with them
            p["last_read"] = {"at": p["api_read_at"], **snapshot["last_read"]}
        if "brand_ties" in snapshot:
            p["brand_ties"] = snapshot["brand_ties"]
        if "graph_talent" in snapshot:
            p["graph_talent"] = snapshot["graph_talent"]
        if snapshot.get("recommendation"):
            p["radar"] = {"recommendation": snapshot["recommendation"], "score": snapshot.get("score"), "at": snapshot.get("read_at") or now}
    if status and status != p["status"] or not p["history"]:
        p["history"].append({"status": status or p["status"], "at": now, "by": by})
        p["status"] = status or p["status"]
    if note and note.strip():
        p["notes"].append({"text": note.strip()[:2000], "at": now, "by": by})
    p["updated_at"] = now
    return _write(p)


def brand_ties(brand_years: list[dict] | None) -> list[dict[str, Any]]:
    """The disclosure check's brand_years, as kept on a prospect: graph brand, year, number of posts."""
    out = []
    for t in brand_years or []:
        if isinstance(t.get("brand_id"), str) and isinstance(t.get("year"), int):
            out.append({"brand_id": t["brand_id"], "year": t["year"], "videos": int(t.get("videos") or 1)})
    return out[:MAX_TIES]


def refresh(cid: str, api: dict[str, Any], platform: str = "youtube") -> dict[str, Any] | None:
    p = get(cid, platform)
    if not p:
        return None
    p.update({k: v for k, v in api.items() if k in API_FIELDS})
    p["api_read_at"] = _now().isoformat()
    return _write(p)


def purge_stale(now: datetime | None = None) -> int:
    """Blank platform data not refreshed in 30 days; the agency's notes and status stay."""
    now = now or _now()
    n = 0
    for p in [p for platform in PATTERNS for p in list_all(platform)]:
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


def _changes_path(platform: str) -> Path:
    return _dir() / ("changes.json" if platform == "youtube" else f"changes_{platform}.json")


def save_changes(changes: list[dict[str, Any]], now: datetime | None = None, platform: str = "youtube") -> None:
    now = now or _now()
    path = _changes_path(platform)
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    keep = [c for c in old if now - datetime.fromisoformat(c["at"]) <= timedelta(days=30)]
    keep = [{**c, "at": now.isoformat()} for c in changes] + keep
    path.write_text(json.dumps(keep, ensure_ascii=False, indent=2), encoding="utf-8")


def changes(platform: str = "youtube") -> list[dict[str, Any]]:
    path = _changes_path(platform)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def export_csv(platform: str = "youtube") -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["cont" if platform == "instagram" else "canal", "nume", "handle", "status", "mod", "recomandare radar", "scor radar (calculat de WBT)", "urmăritori" if platform == "instagram" else "abonați", "vizualizări tipice", "trend", "adăugat", "actualizat", "note"])
    for p in list_all(platform):
        r, lr = p.get("radar") or {}, p.get("last_read") or {}
        w.writerow([p["url"], p.get("name", ""), p.get("handle", ""), p["status"], p.get("mode", ""),
                    (r.get("recommendation") or {}).get("decision", ""), r.get("score", ""), lr.get("subs") or "", lr.get("views_median") or "", lr.get("growth") or "", p["added_at"][:10], p["updated_at"][:10],
                    " | ".join(n["text"] for n in p["notes"])])
    return buf.getvalue()


ADVANCED = {"contactat", "în discuții", "semnat"}


def validation(platform: str = "youtube") -> dict[str, Any]:
    """Prospective proof of the radar: what agents did with its recommendations."""
    rows: dict[str, dict[str, int]] = {}
    for p in list_all(platform):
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

