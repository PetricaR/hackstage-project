"""
Read public YouTube watch pages for the videos cited in a campaign's raw tables.

The result is cached in research_run/youtube_check.json, so rebuilding data/ is repeatable and offline.
kg_postprocess applies the facts: real publish date, views, owner channel, and videos that do not exist.
"""
import json
import logging
import re
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path
from typing import Dict, Iterable, Optional

logger = logging.getLogger(__name__)

CACHE_NAME = "youtube_check.json"
VIDEO_RE = re.compile(r"(?:youtube\.com/(?:watch\?(?:[^\s\"']*&)?v=|shorts/|embed/|live/)|youtu\.be/)([\w-]{11})(?![\w-])", re.I)
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/130 Safari/537.36"


def video_id(url: Optional[str]) -> Optional[str]:
    m = VIDEO_RE.search(url or "")
    return m.group(1) if m else None


def _field(page: str, key: str) -> str:
    m = re.search(r'"%s":("(?:[^"\\]|\\.)*")' % key, page)
    return json.loads(m.group(1)) if m else ""


def parse_page(page: str) -> Dict[str, str]:
    """status: ok | missing | unreadable (consent page, rate limit, layout change)."""
    details = page.find('"videoDetails":{')
    if details >= 0:
        block = page[details:]
        views = _field(block, "viewCount")
        # A partial page (cloud IPs get these) has the channelId but no author/date: not a successful read.
        if _field(block, "channelId") and _field(block, "author") and _field(page, "publishDate"):
            return {"status": "ok", "title": _field(block, "title"), "channel": _field(block, "author"),
                    "channel_id": _field(block, "channelId"), "published": _field(page, "publishDate")[:10],
                    "views": views if views.isdigit() else "", "description": _field(block, "shortDescription")[:3000]}
    if re.search(r'"playabilityStatus":\{"status":"ERROR"', page):
        return {"status": "missing"}
    return {"status": "unreadable"}


def fetch(vid: str, tries: int = 3) -> Dict[str, str]:
    req = urllib.request.Request(f"https://www.youtube.com/watch?v={vid}", headers={"User-Agent": UA, "Accept-Language": "en"})
    out = {"status": "unreadable"}
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                out = parse_page(resp.read().decode("utf-8", "replace"))
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            logger.info(f"YouTube {vid}: {e}")
        if out["status"] != "unreadable":
            break
        time.sleep(2 * (i + 1))
    return out


def check_videos(texts: Iterable[str], run_dir: Path) -> Dict[str, Dict[str, str]]:
    """Check every video cited in `texts`; videos already read stay as cached."""
    path = run_dir / CACHE_NAME
    cache = load_cache(run_dir)
    for vid in sorted({v for t in texts for v in VIDEO_RE.findall(t)}):
        seen = cache.get(vid, {})
        if seen.get("status") == "missing" or (seen.get("status") == "ok" and seen.get("channel") and seen.get("published")):
            continue
        cache[vid] = fetch(vid) | {"checked": date.today().isoformat()}
        time.sleep(1)
    path.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")
    return cache


def load_cache(run_dir: Path) -> Dict[str, Dict[str, str]]:
    path = run_dir / CACHE_NAME
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
