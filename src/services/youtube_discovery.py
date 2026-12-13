"""YouTube Data API v3 client for talent scouting: search, channels, uploads, videos, comments.

Every answer is cached on disk (7 days) and every call is counted against a daily unit budget, so a scouting
run cannot exhaust the project's 10,000-unit quota. Cache files older than 30 days are deleted (YouTube API
Services Developer Policies, III.E.4: non-authorized data and statistics are refreshed or deleted within 30 days).
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable
from zoneinfo import ZoneInfo

import requests

from services.youtube_check import VIDEO_RE, video_id  # noqa: F401  (re-exported for callers)

logger = logging.getLogger(__name__)

API = "https://www.googleapis.com/youtube/v3"
# Units per call (developers.google.com/youtube/v3/determine_quota_cost).
COST = {"search": 100, "channels": 1, "playlistItems": 1, "videos": 1, "commentThreads": 1, "channelSections": 1}
CACHE_DAYS = 7
KEEP_DAYS = 30
PACIFIC = ZoneInfo("America/Los_Angeles")  # the daily quota resets at midnight Pacific time

CHANNEL_RE = re.compile(r"youtube\.com/channel/(UC[\w-]{22})", re.I)
HANDLE_RE = re.compile(r"(?:youtube\.com/|(?<![\w.@]))@([A-Za-z0-9._-]{3,30})(?![\w@])")


class YouTubeError(RuntimeError):
    """A clear, user-facing reason a YouTube call did not run."""


class MissingKey(YouTubeError):
    pass


class QuotaExceeded(YouTubeError):
    pass


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def parse_time(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def iso_duration_s(d: str | None) -> int | None:
    """ISO-8601 duration (PT1H2M3S) to seconds."""
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    if not m:
        return None
    days, h, mi, s = (int(x or 0) for x in m.groups())
    return ((days * 24 + h) * 60 + mi) * 60 + s


class _Reading:
    """When the data of one block was really fetched: a cached answer can be up to 7 days old."""

    def __init__(self, client: "YouTubeClient"):
        self._client, self._oldest = client, None

    def __enter__(self) -> "_Reading":
        self._client._readings.append(self)
        return self

    def __exit__(self, *_exc) -> None:
        self._client._readings.remove(self)

    def note(self, t: datetime) -> None:
        self._oldest = min(self._oldest or t, t)

    def at(self, default: datetime) -> str:
        return (self._oldest or default).isoformat()


class YouTubeClient:
    def __init__(
        self,
        key: str | None = None,
        cache_dir: Path | None = None,
        daily_units: int | None = None,
        session: requests.Session | None = None,
        clock: Callable[[], datetime] = now_utc,
    ):
        from wbt_agent import config

        self.key = key if key is not None else os.environ.get("YOUTUBE_API_KEY", "")
        self.cache_dir = Path(cache_dir or config.YT_CACHE_DIR)
        self.daily_units = daily_units if daily_units is not None else config.YT_DAILY_UNITS
        self.session = session or requests.Session()
        self.clock = clock
        self.spent = 0  # units spent by this client (this run)
        self.calls = 0
        self._readings: list[_Reading] = []

    def reading(self) -> _Reading:
        return _Reading(self)

    # ------------------------------------------------------------------------------ plumbing

    def _quota_path(self) -> Path:
        day = self.clock().astimezone(PACIFIC).date().isoformat()
        return self.cache_dir / "quota" / f"{day}.json"

    def units_today(self) -> int:
        p = self._quota_path()
        return json.loads(p.read_text())["units"] if p.exists() else 0

    def _charge(self, units: int) -> None:
        used = self.units_today()
        if used + units > self.daily_units:
            raise QuotaExceeded(
                f"Bugetul zilnic YouTube e atins ({used} din {self.daily_units} unități). Se resetează la miezul nopții, ora Pacificului."
            )
        p = self._quota_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"units": used + units}))
        self.spent += units

    def _get(self, endpoint: str, params: dict[str, Any]) -> dict[str, Any]:
        if not self.key:
            raise MissingKey("Lipsește YOUTUBE_API_KEY în .env: Talent Scouting YouTube nu poate citi canale.")
        clean = {k: v for k, v in sorted(params.items()) if v not in (None, "")}
        h = hashlib.sha256(json.dumps([endpoint, clean], sort_keys=True).encode()).hexdigest()[:24]
        path = self.cache_dir / "api" / endpoint / f"{h}.json"
        if path.exists():
            hit = json.loads(path.read_text(encoding="utf-8"))
            fetched = parse_time(hit.get("fetched_at"))
            if fetched and self.clock() - fetched < timedelta(days=CACHE_DAYS):
                for r in self._readings:
                    r.note(fetched)
                return hit["data"]
        self._charge(COST[endpoint])
        self.calls += 1
        for attempt in range(3):
            r = self.session.get(f"{API}/{endpoint}", params={**clean, "key": self.key}, timeout=30)
            if r.status_code in (500, 502, 503) and attempt < 2:
                time.sleep(1.5 * (attempt + 1))
                continue
            break
        if r.status_code == 403 and "commentsDisabled" in r.text:
            data: dict[str, Any] = {"items": [], "comments_disabled": True}
        elif r.status_code == 403 and "quotaExceeded" in r.text:
            raise QuotaExceeded("Google a refuzat cererea: cota zilnică a proiectului YouTube e epuizată.")
        elif r.status_code == 404:
            data = {"items": []}
        elif not r.ok:
            msg = (r.json().get("error") or {}).get("message", r.text[:200]) if r.headers.get("content-type", "").startswith("application/json") else r.text[:200]
            raise YouTubeError(f"YouTube API {endpoint}: {r.status_code} {msg}")
        else:
            data = r.json()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"fetched_at": self.clock().isoformat(), "data": data}, ensure_ascii=False), encoding="utf-8")
        return data

    def purge(self) -> int:
        """Delete cached API data older than 30 days. Returns how many files went."""
        from wbt_agent import config

        if not config.CACHE_PURGE:
            return 0
        cutoff = self.clock() - timedelta(days=KEEP_DAYS)
        n = 0
        for p in (self.cache_dir / "api").rglob("*.json") if (self.cache_dir / "api").exists() else []:
            try:
                fetched = parse_time(json.loads(p.read_text(encoding="utf-8")).get("fetched_at"))
            except (OSError, json.JSONDecodeError):
                fetched = None
            if fetched is None or fetched < cutoff:
                p.unlink(missing_ok=True)
                n += 1
        return n

    # ------------------------------------------------------------------------------ calls

    def search_videos(self, q: str, days: int = 30, max_results: int = 50, region: str = "RO", lang: str = "ro", order: str = "viewCount") -> list[dict]:
        """Recent videos for `q` in Romania, most viewed first: who is growing now, not who has the biggest name.

        `order="relevance"` reaches smaller channels that the most viewed list leaves out."""
        # Rounded to the day, so the same search on the same day is answered from the cache.
        after = (self.clock() - timedelta(days=days)).strftime("%Y-%m-%dT00:00:00Z")
        data = self._get("search", {"part": "snippet", "type": "video", "q": q, "regionCode": region, "relevanceLanguage": lang,
                                    "publishedAfter": after, "order": order, "maxResults": max_results})
        out = []
        for it in data.get("items", []):
            sn = it.get("snippet") or {}
            vid = (it.get("id") or {}).get("videoId")
            if vid and sn.get("channelId"):
                out.append({"video_id": vid, "channel_id": sn["channelId"], "channel_title": sn.get("channelTitle", ""),
                            "title": sn.get("title", ""), "published": sn.get("publishedAt", "")})
        return out

    def channels(self, ids: Iterable[str]) -> dict[str, dict]:
        ids = [i for i in dict.fromkeys(ids) if i]
        out: dict[str, dict] = {}
        for i in range(0, len(ids), 50):
            data = self._get("channels", {"part": "snippet,statistics,topicDetails,brandingSettings,contentDetails", "id": ",".join(ids[i:i + 50]), "maxResults": 50})
            for it in data.get("items", []):
                out[it["id"]] = it
        return out

    def channel_by_handle(self, handle: str) -> dict | None:
        h = handle if handle.startswith("@") else f"@{handle}"
        data = self._get("channels", {"part": "snippet,statistics,topicDetails,brandingSettings,contentDetails", "forHandle": h})
        items = data.get("items") or []
        return items[0] if items else None

    def upload_ids(self, channel: dict, n: int = 30) -> list[str]:
        pl = ((channel.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads") or ("UU" + channel["id"][2:])
        data = self._get("playlistItems", {"part": "contentDetails", "playlistId": pl, "maxResults": min(n, 50)})
        return [it["contentDetails"]["videoId"] for it in data.get("items", []) if (it.get("contentDetails") or {}).get("videoId")][:n]

    def videos(self, ids: Iterable[str]) -> list[dict]:
        ids = [i for i in dict.fromkeys(ids) if i]
        out: list[dict] = []
        for i in range(0, len(ids), 50):
            data = self._get("videos", {"part": "snippet,statistics,contentDetails,paidProductPlacementDetails", "id": ",".join(ids[i:i + 50]), "maxResults": 50})
            out += data.get("items", [])
        return out

    def comments(self, vid: str, n: int = 50) -> list[str]:
        data = self._get("commentThreads", {"part": "snippet", "videoId": vid, "maxResults": min(n, 100), "order": "relevance", "textFormat": "plainText"})
        out = []
        for it in data.get("items", []):
            top = ((it.get("snippet") or {}).get("topLevelComment") or {}).get("snippet") or {}
            if top.get("textOriginal") or top.get("textDisplay"):
                out.append(top.get("textOriginal") or top.get("textDisplay"))
        return out

    def featured_channels(self, channel_id: str) -> list[str]:
        data = self._get("channelSections", {"part": "contentDetails", "channelId": channel_id})
        return [c for it in data.get("items", []) for c in ((it.get("contentDetails") or {}).get("channels") or [])]


def mentioned_channels(text: str) -> tuple[set[str], set[str]]:
    """Channel ids and @handles a title or description points to (collaborations, shout-outs)."""
    ids = set(CHANNEL_RE.findall(text or ""))
    handles = {h.rstrip(".").lower() for h in HANDLE_RE.findall(text or "") if not h.lower().endswith((".com", ".ro"))}
    return ids, handles
