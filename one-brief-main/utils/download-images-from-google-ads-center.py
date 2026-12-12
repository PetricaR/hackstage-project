"""Extract creative image assets from Google Ads Transparency Center.

Two steps, either of which can be used on its own: `discover` enumerates an advertiser's
creative ids from their Transparency Center page, and `fetch` pulls the image assets out of
one creative. The CLI at the bottom runs both.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from playwright.async_api import Response, async_playwright

# Distinctive asset paths. gstatic/ui sprites do NOT match these.
ASSET_PATTERNS = (
    re.compile(r"tpc\.googlesyndication\.com/(archive/)?simgad/"),
    re.compile(r"tpc\.googlesyndication\.com/archive/sadbundle/"),   # HTML5 bundles
    re.compile(r"s0\.2mdn\.net/.*\.(png|jpe?g|webp|gif)"),
)
YT_RE = re.compile(r"youtube(?:-nocookie)?\.com/embed/([\w-]{11})")
CREATIVE_RE = re.compile(r"/creative/(CR\d+)")

MIN_BYTES = 8_000  # drop tracking pixels / chrome

# The advertiser grid lazy-loads on scroll. Stop after this many consecutive scrolls that
# bring nothing new — one empty scroll only means the next page is still in flight.
STAGNANT_LIMIT = 3


@dataclass
class Creative:
    advertiser_id: str
    creative_id: str
    region: str = "RO"
    images: list[tuple[str, bytes]] = field(default_factory=list)
    youtube_ids: list[str] = field(default_factory=list)
    error: str | None = None

    @property
    def url(self) -> str:
        return (
            f"https://adstransparency.google.com/advertiser/{self.advertiser_id}"
            f"/creative/{self.creative_id}?region={self.region}"
        )


def advertiser_url(
    advertiser_id: str,
    region: str = "RO",
    format: str | None = "IMAGE",
    platform: str | None = None,
) -> str:
    """The advertiser's creative grid, filtered.

    `format=IMAGE` is what makes the result usable as a reference library: unfiltered, the
    grid is mostly video and text ads. `platform` narrows it further — SEARCH returns the
    static promotional artwork, while leaving it off pulls in every display placement the
    advertiser ever ran, which for a national retailer runs to thousands.
    """
    url = f"https://adstransparency.google.com/advertiser/{advertiser_id}?region={region}"
    if format:
        url += f"&format={format}"
    if platform:
        url += f"&platform={platform}"
    return url


async def discover(
    page,
    advertiser_id: str,
    region: str = "RO",
    format: str | None = "IMAGE",
    platform: str | None = None,
    limit: int | None = None,
    max_scrolls: int = 60,
    settle_ms: int = 5_000,
) -> list[str]:
    """Scroll the advertiser's grid and return the creative ids on it.

    The ids are read out of the rendered DOM rather than out of the SearchCreatives RPC.
    The RPC carries them too, but inside a positional protobuf-ish payload with no field
    names, so a response-shape change is silent — whereas the href the grid renders either
    matches `/creative/CR\\d+` or it does not.
    """
    await page.goto(
        advertiser_url(advertiser_id, region, format, platform),
        wait_until="domcontentloaded",
        timeout=45_000,
    )
    await page.wait_for_timeout(settle_ms)

    ids: dict[str, None] = {}          # insertion-ordered: the grid is newest-first
    stagnant = 0
    for _ in range(max_scrolls):
        before = len(ids)
        ids.update(dict.fromkeys(CREATIVE_RE.findall(await page.content())))
        if limit and len(ids) >= limit:
            break
        await page.mouse.wheel(0, 20_000)
        await page.wait_for_timeout(1_800)
        ids.update(dict.fromkeys(CREATIVE_RE.findall(await page.content())))

        stagnant = stagnant + 1 if len(ids) == before else 0
        if stagnant >= STAGNANT_LIMIT:
            break

    out = list(ids)
    return out[:limit] if limit else out


async def fetch(page, c: Creative, timeout_ms: int = 25_000, settle_ms: int = 4_000) -> Creative:
    """Load one creative page and keep every asset response that crosses the wire.

    Two things this deliberately does not do. It does not wait for `networkidle`: the
    Transparency Center is an Angular shell that keeps logging and polling connections
    open, so idle never arrives and the navigation times out at the full budget even
    though the creative rendered seconds earlier. And it does not hold `Response` objects
    to read later — Playwright discards bodies once the page navigates or closes, so the
    body is pulled the moment the response arrives.

    Whatever was captured is kept even when the navigation itself fails, since a timeout
    on the shell says nothing about whether the assets loaded.
    """
    pending: list[asyncio.Task] = []
    seen: set[str] = set()

    async def grab(resp: Response) -> None:
        try:
            body = await resp.body()
        except Exception:
            return                                  # redirect, or body already gone
        if len(body) >= MIN_BYTES:
            c.images.append((resp.url, body))

    def on_response(resp: Response) -> None:
        if m := YT_RE.search(resp.url):
            c.youtube_ids.append(m.group(1))
        if resp.url in seen or not any(p.search(resp.url) for p in ASSET_PATTERNS):
            return
        seen.add(resp.url)
        pending.append(asyncio.create_task(grab(resp)))

    page.on("response", on_response)
    try:
        await page.goto(c.url, wait_until="domcontentloaded", timeout=timeout_ms)
        # The creative itself renders in an iframe injected after the shell boots.
        try:
            await page.wait_for_selector("iframe", timeout=timeout_ms)
        except Exception:
            pass                                    # no iframe: still drain what arrived
        await page.wait_for_timeout(settle_ms)
    except Exception as e:
        c.error = repr(e)
    finally:
        page.remove_listener("response", on_response)
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)
    return c


def save(c: Creative, out_dir: Path) -> list[tuple[Path, str]]:
    """Write each asset once, named by the hash of its bytes.

    Naming by content rather than by creative id is what keeps a bulk pull usable. One
    piece of artwork is commonly served under many creative ids — the same visual reissued
    per placement, per week, per audience — and keying the filename on the creative id
    writes it once per id, so an 82-creative pull looks like a corpus of 82 and is really a
    dozen images repeated. A reference library built from that counts a duplicate as
    corroboration and reports whatever the most-reissued campaign did as a brand rule.

    Returns (path, sha) per asset. The caller records which creative each sha came from,
    since that mapping is now the only place the provenance survives.
    """
    d = out_dir / c.advertiser_id
    d.mkdir(parents=True, exist_ok=True)
    saved = []
    for _url, body in c.images:
        ext = "png" if body[:8] == b"\x89PNG\r\n\x1a\n" else "jpg"
        sha = hashlib.sha1(body).hexdigest()[:16]
        p = d / f"{sha}.{ext}"
        if not p.exists():
            p.write_bytes(body)
        saved.append((p, sha))
    return saved


async def run(creatives: list[Creative], out_dir: Path, concurrency: int = 3):
    sem = asyncio.Semaphore(concurrency)
    manifest: list[str] = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=["--no-sandbox"])
        ctx = await browser.new_context(
            viewport={"width": 1400, "height": 1000},
            locale="ro-RO",
        )

        async def one(c: Creative) -> Creative:
            async with sem:
                page = await ctx.new_page()
                try:
                    await fetch(page, c)
                    for path, sha in save(c, out_dir):
                        manifest.append(f"{sha}\t{path.name}\t{c.creative_id}\t{c.url}")
                    if not c.images:
                        # Nothing crossed the wire. That looks identical whether the ad has
                        # no static assets or the page never rendered one (consent wall,
                        # region block, dead creative id) — so leave the evidence behind.
                        shot = out_dir / "debug" / f"{c.creative_id}.png"
                        shot.parent.mkdir(parents=True, exist_ok=True)
                        await page.screenshot(path=str(shot), full_page=True)
                    return c
                finally:
                    await page.close()
                    await asyncio.sleep(1.0)       # politeness

        results = await asyncio.gather(*(one(c) for c in creatives))
        await browser.close()

    if manifest:
        out_dir.mkdir(parents=True, exist_ok=True)
        # Append: a second pull for the same advertiser adds provenance rather than
        # dropping what the first one recorded.
        with (out_dir / "manifest.tsv").open("a") as fh:
            fh.write("\n".join(manifest) + "\n")
    return results


async def pull(
    advertiser_id: str,
    out_dir: Path,
    region: str = "RO",
    format: str | None = "IMAGE",
    platform: str | None = None,
    limit: int | None = None,
    concurrency: int = 3,
) -> list[Creative]:
    """Discover an advertiser's creatives, then download every image asset on them."""
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=["--no-sandbox"])
        ctx = await browser.new_context(
            viewport={"width": 1400, "height": 1000}, locale="ro-RO"
        )
        page = await ctx.new_page()
        try:
            ids = await discover(page, advertiser_id, region, format, platform, limit)
        finally:
            await page.close()
            await browser.close()

    print(f"discovered {len(ids)} creatives for {advertiser_id}", file=sys.stderr)
    if not ids:
        return []
    return await run(
        [Creative(advertiser_id, cid, region) for cid in ids], out_dir, concurrency
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("advertiser", help="advertiser id, e.g. AR02973536838343458817")
    ap.add_argument("--region", default="RO")
    ap.add_argument("--format", default="IMAGE", help="IMAGE, VIDEO, TEXT, or '' for all")
    ap.add_argument("--platform", default="SEARCH", help="SEARCH, YOUTUBE, ... or '' for all")
    ap.add_argument("--limit", type=int, default=None, help="stop after N creatives")
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--out", type=Path, default=Path("./creatives"))
    args = ap.parse_args()
    
    # example to run: python utils/download-images-from-google-ads-center.py AR02973536838343458817 --out ./creatives

    results = asyncio.run(
        pull(
            args.advertiser,
            args.out,
            region=args.region,
            format=args.format or None,
            platform=args.platform or None,
            limit=args.limit,
            concurrency=args.concurrency,
        )
    )
    assets = sum(len(c.images) for c in results)
    failed = [c for c in results if c.error and not c.images]
    print(
        f"{len(results)} creatives -> {assets} assets "
        f"({len(failed)} yielded nothing) in {args.out}",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()