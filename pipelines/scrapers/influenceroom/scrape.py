#!/usr/bin/env python3
"""Scrape the Influence Room roster (https://influenceroom.ro/influencers/).

The site is built with Readymag. Every page of the project, including one page
per influencer, is listed in a JSON blob embedded in any page (`data-content`).
Each page also has a static pre-rendered HTML snapshot (`htmlUrl`) on the CDN
that holds the real text, links and pictures, so no browser is needed.

Steps:
  1. Read the page list from https://influenceroom.ro/influencers/.
  2. Read the listing snapshot to get each influencer's category label.
  3. For each influencer page, read its snapshot: name, bio, follower counts
     per platform, social links, pictures.

Outputs (stdlib only, no extra dependencies):
  data/talents/raw/influenceroom_pages/<slug>.html   cached snapshots
  data/talents/collected/influenceroom_profiles.csv  one row per influencer
  data/talents/collected/influenceroom_profile_links.csv  one row per platform
  data/talents/collected/influenceroom_profiles.json full records

Usage:
  python3 pipelines/scrapers/influenceroom/scrape.py            # uses cached pages if present
  python3 pipelines/scrapers/influenceroom/scrape.py --refresh  # re-download everything
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import html
import json
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

BASE = "https://influenceroom.ro"
LISTING_URL = f"{BASE}/influencers/"
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) research-scraper"

ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = ROOT / "data/talents" / "raw" / "influenceroom_pages"
OUT_DIR = ROOT / "data/talents" / "collected"

# Pages of the site that are not influencer profiles.
NON_PROFILE_URIS = {"index", "influencers", "brands", "creators", "newsfeed", "contact", "join"}

PLATFORMS = {
    "instagram": "instagram",
    "tiktok": "tiktok",
    "youtube": "youtube",
    "facebook": "facebook",
    "twitch": "twitch",
    "spotify": "spotify",
    "x": "x",
    "twitter": "x",
    "linkedin": "linkedin",
    "snapchat": "snapchat",
    "threads": "threads",
}
LINK_HOSTS = {
    "instagram.com": "instagram",
    "tiktok.com": "tiktok",
    "youtube.com": "youtube",
    "youtu.be": "youtube",
    "facebook.com": "facebook",
    "fb.com": "facebook",
    "twitch.tv": "twitch",
    "spotify.com": "spotify",
    "twitter.com": "x",
    "x.com": "x",
    "linkedin.com": "linkedin",
    "threads.net": "threads",
}
LABEL_RE = re.compile(r"^([A-Za-z]+)\s*(\d*)$")  # "Instagram", "Instagram 2"
COUNT_RE = re.compile(r"^\s*([\d]+(?:[.,]\d+)?)\s*([KkMm]?)\s*\+?\s*$")


# --------------------------------------------------------------------------- fetch

def fetch(url: str, retries: int = 3) -> str:
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            # The CDN sometimes stalls mid-response: enforce a total deadline,
            # not just a per-read socket timeout.
            deadline = time.monotonic() + 60
            chunks = []
            with urllib.request.urlopen(req, timeout=20) as r:
                while chunk := r.read(16384):
                    chunks.append(chunk)
                    if time.monotonic() > deadline:
                        raise TimeoutError("response took longer than 60s")
            return b"".join(chunks).decode("utf-8", errors="replace")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"failed to fetch {url}: {last}")


def fetch_cached(url: str, path: Path, refresh: bool, delay: float) -> str:
    if path.exists() and not refresh:
        return path.read_text(encoding="utf-8")
    text = fetch(url)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    time.sleep(delay)
    return text


# --------------------------------------------------------------------------- parse

def load_pages(listing_html: str) -> list[dict]:
    m = re.search(r'data-content="([^"]*)"', listing_html)
    if not m:
        raise RuntimeError("could not find the embedded Readymag project JSON")
    data = json.loads(html.unescape(m.group(1)))
    return data["project"]["pages"]


class SnapshotParser(HTMLParser):
    """Collects text lines (from text widgets), links and pictures, in DOM order."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lines: list[str] = []
        self.links: list[str] = []
        self.images: list[str] = []
        self._buf: list[str] = []
        self._skip = 0  # inside <style>/<script>

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("style", "script"):
            self._skip += 1
        elif tag in ("p", "div", "br", "li", "h1", "h2", "h3", "h4"):
            self._flush()
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "img" and a.get("src"):
            self.images.append(a["src"].split("?")[0])

    def handle_endtag(self, tag):
        if tag in ("style", "script"):
            self._skip = max(0, self._skip - 1)
        elif tag in ("p", "div", "li", "h1", "h2", "h3", "h4"):
            self._flush()

    def handle_data(self, data):
        if not self._skip:
            self._buf.append(data)

    def _flush(self):
        text = re.sub(r"\s+", " ", "".join(self._buf)).strip()
        self._buf = []
        if text:
            self.lines.append(text)

    def close(self):
        super().close()
        self._flush()


def parse_snapshot(snapshot_html: str) -> SnapshotParser:
    p = SnapshotParser()
    p.feed(snapshot_html)
    p.close()
    return p


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def name_from_title(title: str) -> str:
    return re.sub(r"\s*—\s*Influence Room\s*$", "", title).strip()


def parse_count(text: str) -> int | None:
    m = COUNT_RE.match(text)
    if not m:
        return None
    num = float(m.group(1).replace(",", "."))
    mult = {"k": 1_000, "m": 1_000_000}.get(m.group(2).lower(), 1)
    return int(round(num * mult))


def platform_of_url(url: str) -> str | None:
    host = re.sub(r"^https?://", "", url).split("/")[0].lower()
    host = host.removeprefix("www.").removeprefix("m.")
    for h, plat in LINK_HOSTS.items():
        if host == h or host.endswith("." + h):
            return plat
    return None


def handle_of_url(url: str, platform: str) -> str:
    if platform == "facebook" and (m := re.search(r"profile\.php\?id=(\d+)", url)):
        return m.group(1)
    path = re.sub(r"^https?://[^/]+", "", url).split("?")[0].strip("/")
    if not path:
        return ""
    parts = path.split("/")
    if platform == "youtube" and parts[0] in ("channel", "c", "user") and len(parts) > 1:
        return parts[1]
    return parts[0]


def category_map(listing_snapshot: str, profiles: list[tuple[str, str]]) -> dict[str, str]:
    """On the listing page each card is `category` followed by `name`.

    `profiles` is a list of (slug, name). Returns slug -> category for the
    profiles that have a card. Card names can differ slightly from page titles
    ("HYPEFOX (Catalina)" vs "Hypefox"), so fall back to prefix / slug matches.
    """
    lines = parse_snapshot(listing_snapshot).lines
    cards = [(prev, norm(cur)) for prev, cur in zip(lines, lines[1:]) if len(prev) < 40]
    out: dict[str, str] = {}
    for slug, name in profiles:
        key = norm(name)
        exact = [c for c, k in cards if k == key]
        loose = [c for c, k in cards if len(k) > 3 and (k.startswith(key) or key.startswith(k) or slug in k)]
        if exact or loose:
            out[slug] = (exact or loose)[0]
    return out


def parse_profile(snapshot_html: str, name: str) -> dict:
    p = parse_snapshot(snapshot_html)
    lines = p.lines

    # Profile name: first line that matches the page title's name, else the
    # first line after the footer copyright.
    key = norm(name)
    start = next((i for i, l in enumerate(lines) if norm(l) == key), None)
    if start is None:
        start = next((i for i, l in enumerate(lines) if l.startswith("Ⓒ")), -1) + 1
    display_name = lines[start] if start < len(lines) else name

    plat_idx = next((i for i, l in enumerate(lines) if l.lower() == "platforms"), None)
    bio_end = plat_idx if plat_idx is not None and plat_idx > start else len(lines)
    bio_lines = [l for l in lines[start + 1:bio_end] if parse_count(l) is None and l.lower() not in PLATFORMS]

    # Follower counts: a number line followed by a platform label. Some
    # profiles have several accounts per platform ("Instagram 1", "Instagram 2").
    scan_from = plat_idx + 1 if plat_idx is not None else start + 1
    counts: dict[str, list[dict]] = {}
    for cur, nxt in zip(lines[scan_from:], lines[scan_from + 1:]):
        m = LABEL_RE.match(nxt.strip())
        plat = PLATFORMS.get(m.group(1).lower()) if m else None
        n = parse_count(cur)
        if plat and n is not None:
            counts.setdefault(plat, []).append({"label": nxt, "count_text": cur, "count": n})

    # Social links in page order (site-internal links are skipped).
    links: dict[str, list[str]] = {}
    other_links: list[str] = []
    for href in p.links:
        if href.startswith("/") or "influenceroom.ro" in href or href.startswith(("mailto:", "tel:")):
            continue
        plat = platform_of_url(href)
        if plat:
            if href not in links.setdefault(plat, []):
                links[plat].append(href)
        elif href not in other_links:
            other_links.append(href)

    # The i-th count of a platform belongs to its i-th link.
    platforms = []
    for plat in sorted(set(links) | set(counts)):
        ls, cs = links.get(plat, []), counts.get(plat, [])
        for k in range(max(len(ls), len(cs))):
            url = ls[k] if k < len(ls) else ""
            c = cs[k] if k < len(cs) else {}
            platforms.append({
                "platform": plat,
                "account": k + 1,
                "label": c.get("label", ""),
                "url": url,
                "handle": handle_of_url(url, plat) if url else "",
                "count_text": c.get("count_text", ""),
                "count": c.get("count"),
            })

    return {
        "name": display_name,
        "bio": "\n".join(bio_lines),
        "platforms": platforms,
        "other_links": other_links,
        "images": list(dict.fromkeys(p.images)),
    }


# --------------------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--refresh", action="store_true", help="re-download pages even if cached")
    ap.add_argument("--delay", type=float, default=0.5, help="seconds between requests (default 0.5)")
    ap.add_argument("--workers", type=int, default=6, help="parallel downloads (default 6)")
    ap.add_argument("--limit", type=int, default=0, help="only scrape the first N profiles (testing)")
    args = ap.parse_args()

    listing_html = fetch_cached(LISTING_URL, RAW_DIR / "_influencers_page.html", args.refresh, args.delay)
    pages = load_pages(listing_html)
    by_uri = {p["uri"]: p for p in pages}

    profiles = [p for p in pages if p["uri"] not in NON_PROFILE_URIS and not p.get("hidden") and not p.get("isPrivate")]
    if args.limit:
        profiles = profiles[: args.limit]
    print(f"{len(profiles)} influencer pages found", file=sys.stderr)

    listing_snapshot = fetch_cached(by_uri["influencers"]["htmlUrl"], RAW_DIR / "_influencers_snapshot.html",
                                    args.refresh, args.delay)
    cats = category_map(listing_snapshot, [(p["uri"], name_from_title(p["title"])) for p in profiles])

    def download(page):
        try:
            return page, fetch_cached(page["htmlUrl"], RAW_DIR / f"{page['uri']}.html", args.refresh, args.delay), None
        except Exception as e:  # noqa: BLE001
            return page, None, e

    today = dt.date.today().isoformat()
    records = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(download, profiles))
    for i, (page, snap, err) in enumerate(results, 1):
        slug = page["uri"]
        title_name = name_from_title(page["title"])
        if err is not None:
            print(f"  [{i}/{len(profiles)}] {slug}: ERROR {err}", file=sys.stderr)
            continue
        prof = parse_profile(snap, title_name)
        rec = {
            "slug": slug,
            "name": prof["name"],
            "category": cats.get(slug, ""),
            "on_listing": slug in cats,  # has a card on /influencers/
            "bio": prof["bio"],
            "platforms": prof["platforms"],
            "other_links": prof["other_links"],
            "images": prof["images"],
            "source_url": f"{BASE}/{slug}/",
            "checked_at": today,
        }
        records.append(rec)
        summary = ", ".join(f"{x['platform']}={x['count_text'] or '?'}" for x in rec["platforms"])
        print(f"  [{i}/{len(profiles)}] {slug}: {summary}", file=sys.stderr)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "influenceroom_profiles.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")

    with open(OUT_DIR / "influenceroom_profiles.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["slug", "name", "category", "on_listing", "bio", "instagram_followers", "tiktok_followers",
                    "youtube_followers", "facebook_followers", "image_url", "source_url", "checked_at"])
        for r in records:
            # main (first) account per platform
            c = {x["platform"]: x["count"] for x in reversed(r["platforms"]) if x["count"] is not None}
            w.writerow([r["slug"], r["name"], r["category"], r["on_listing"], r["bio"].replace("\n", " "),
                        c.get("instagram", ""), c.get("tiktok", ""), c.get("youtube", ""), c.get("facebook", ""),
                        r["images"][0] if r["images"] else "", r["source_url"], r["checked_at"]])

    with open(OUT_DIR / "influenceroom_profile_links.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["slug", "platform", "account", "label", "url", "handle", "count_text", "count"])
        for r in records:
            for x in r["platforms"]:
                w.writerow([r["slug"], x["platform"], x["account"], x["label"], x["url"], x["handle"], x["count_text"],
                            "" if x["count"] is None else x["count"]])

    print(f"wrote {len(records)} profiles to {OUT_DIR}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
