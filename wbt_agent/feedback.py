"""Brand feedback: extracted from a Gmail thread or pasted text, confirmed by the user, then reported.

Private: one JSON file per feedback in data_feedback/ (in .gitignore), never in the graph (graph3 is in git).

Checks done in code, not left to the model:
- every quote must occur in the source text (whitespace and case aside), or it is dropped;
- the source text itself is not stored, only the quotes and where they came from;
- a draft can only be confirmed in a later user message than the one it was extracted in, so the agent
  cannot extract and confirm in one go;
- only confirmed feedback reaches facts, reports and dossiers.
"""
from __future__ import annotations

import hashlib
import json
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from wbt_agent import config

FIELDS = ("what_worked", "what_did_not", "requests", "would_repeat", "rating", "author_role", "date", "talents_mentioned")


def _dir() -> Path:
    d = Path(config.FEEDBACK_DIR)
    d.mkdir(parents=True, exist_ok=True)
    return d


def _norm(s: str) -> str:
    s = s.replace("’", "'").replace("„", '"').replace("”", '"').replace("“", '"')
    return re.sub(r"\s+", " ", s).strip().lower()


def check_quotes(quotes: list[str], source: str) -> tuple[list[str], list[str]]:
    """(kept, dropped): a quote is kept only if it is in the source."""
    src = _norm(source)
    kept, dropped = [], []
    for q in quotes or []:
        (kept if q and _norm(q) and _norm(q) in src else dropped).append(q)
    return kept, dropped


def _path(fid: str) -> Path:
    if not re.fullmatch(r"fb-[0-9a-f]{12}", fid or ""):
        raise ValueError("id de feedback invalid")
    return _dir() / f"{fid}.json"


def get(fid: str) -> dict[str, Any] | None:
    try:
        p = _path(fid)
    except ValueError:
        return None
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _write(fb: dict[str, Any]) -> dict[str, Any]:
    _path(fb["id"]).write_text(json.dumps(fb, ensure_ascii=False, indent=2), encoding="utf-8")
    return fb


def create_draft(*, source_text: str, source_kind: str, source_ref: str | None, brand_id: str | None, brand_name: str | None,
                 campaign_id: str | None, fields: dict[str, Any], quotes: list[str], turn_id: str | None, user: str = config.LOCAL_USER) -> dict[str, Any]:
    kept, dropped = check_quotes(quotes, source_text)
    rating = fields.get("rating")
    # A rating only if the brand gave one in so many words: a number that is in the source.
    if rating not in (None, "") and _norm(str(rating)) not in _norm(source_text):
        rating = None
    fb = {
        "id": f"fb-{uuid.uuid4().hex[:12]}",
        "status": "draft",
        "brand_id": brand_id,
        "brand": brand_name,
        "campaign_id": campaign_id,
        "source": {"kind": source_kind, "ref": source_ref, "sha256": hashlib.sha256(source_text.encode("utf-8")).hexdigest(), "chars": len(source_text)},
        **{k: fields.get(k) for k in FIELDS if k != "rating"},
        "rating": rating,
        "quotes": kept,
        "dropped_quotes": len(dropped),
        "extracted_turn": turn_id,
        "created_by": user,
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    return _write(fb)


def confirm(fid: str, corrections: dict[str, Any] | None, turn_id: str | None) -> dict[str, Any]:
    fb = get(fid)
    if not fb:
        return {"status": "not_found", "id": fid}
    if fb["status"] == "confirmed":
        return {"status": "already_confirmed", "feedback": fb}
    if turn_id is None or turn_id == fb.get("extracted_turn"):
        return {"status": "error", "error_message": "Confirmarea trebuie să vină de la utilizator, într-un mesaj ulterior extragerii. Arată-i extragerea și întreabă-l."}
    for k, v in (corrections or {}).items():
        if k in FIELDS and k != "rating":
            fb[k] = v
        elif k == "rating":
            fb["rating"] = v  # the user's own correction
    fb.update(status="confirmed", confirmed_turn=turn_id, confirmed_at=datetime.now(UTC).isoformat(timespec="seconds"))
    return {"status": "success", "feedback": _write(fb)}


def list_all() -> list[dict[str, Any]]:
    return sorted((json.loads(p.read_text(encoding="utf-8")) for p in _dir().glob("fb-*.json")), key=lambda f: f.get("created_at") or "")


def confirmed(brand_ids: list[str] | None = None, campaign_id: str | None = None) -> list[dict[str, Any]]:
    if not Path(config.FEEDBACK_DIR).exists():
        return []
    out = []
    for fb in list_all():
        if fb.get("status") != "confirmed":
            continue
        if campaign_id and fb.get("campaign_id") == campaign_id:
            out.append(fb)
        elif brand_ids and fb.get("brand_id") in brand_ids and (not campaign_id or not fb.get("campaign_id")):
            out.append(fb)
        elif not brand_ids and not campaign_id:
            out.append(fb)
    return out
