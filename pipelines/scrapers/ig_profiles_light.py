"""Light Instagram profile read for every talent handle in graph3: header data only, no posts or reels.

    python3 pipelines/scrapers/ig_profiles_light.py --dry-run          # list the handles and the estimated cost
    python3 pipelines/scrapers/ig_profiles_light.py --token-env APIFY_CRISTI_2
    python3 pipelines/scrapers/ig_profiles_light.py --resume RUN_ID     # collect a run already started (no new charge)
    python3 pipelines/scrapers/ig_profiles_light.py --pics-only RUN_DIR  # re-download pictures from a saved run

Actor: apify/instagram-profile-scraper (pay per event, ~$0.0026 / profile on FREE; no "about-account" add-on).
Outputs:
    data/talents/raw/exp08_ig_profiles/<ts>/profiles.json   items without latestPosts / latestIgtvVideos / relatedProfiles
    data/talents/raw/images/ig/<handle>.jpg                 profile picture, 160x160 JPEG (CDN URLs expire in days)
    data/talents/collected/ig_profiles_light.csv            one row per handle, read by pipelines/graph/build_kg3.py
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import time
import urllib.parse
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
HERE = PROJECT / "data/talents"
ACTOR = "apify~instagram-profile-scraper"
PRICE = 0.0026
RAW = HERE / "raw/exp08_ig_profiles"
PICS = HERE / "raw/images/ig"
OUT = HERE / "collected/ig_profiles_light.csv"
DROP = ("latestPosts", "latestIgtvVideos", "relatedProfiles")
FIELDS = ["handle", "status", "full_name", "verified", "private", "is_business", "category", "followers", "following",
          "posts", "biography", "external_url", "pic_file", "ig_id", "fetched_at"]


def env(name: str) -> str:
    for line in (PROJECT / ".env").read_text().splitlines():
        if line.strip().startswith(name + "="):
            return line.split("=", 1)[1].strip().strip("'\"")
    sys.exit(f"{name} not in .env")


def api(path: str, token: str, body: dict | None = None) -> dict:
    for attempt in range(6):
        try:
            return _api(path, token, body)
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            if body is not None or attempt == 5:  # never retry the POST that starts a paid run
                raise
            print(f"  network error ({e}), retrying", flush=True)
            time.sleep(10 * (attempt + 1))


def _api(path: str, token: str, body: dict | None = None) -> dict:
    req = urllib.request.Request("https://api.apify.com/v2" + path, method="POST" if body is not None else "GET",
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def handles() -> list[str]:
    nodes = PROJECT / "data/graph/kg/nodes"
    talents = {r["entity_id"] for r in csv.DictReader(open(nodes / "talent.csv", encoding="utf-8"))}
    hs = {r["handle"].lstrip("@").strip().lower() for r in csv.DictReader(open(nodes / "account.csv", encoding="utf-8"))
          if r["platform"] == "instagram" and r["owner_id"] in talents and r["handle"].strip()}
    return sorted(hs)


def run(token: str, users: list[str], max_usd: float, resume: str | None = None) -> list[dict]:
    if resume:
        r = api(f"/actor-runs/{resume}", token)["data"]
    else:
        q = urllib.parse.urlencode({"maxTotalChargeUsd": max_usd})
        r = api(f"/acts/{ACTOR}/runs?{q}", token, {"usernames": users})["data"]
        print(f"run {r['id']} started ({len(users)} handles, cap ${max_usd})", flush=True)
    rid, ds = r["id"], r["defaultDatasetId"]
    while r["status"] in ("READY", "RUNNING"):
        time.sleep(15)
        r = api(f"/actor-runs/{rid}", token)["data"]
        print(f"  {r['status']}  charged={r.get('chargedEventCounts')}  usd={r.get('usageTotalUsd')}", flush=True)
    items, off = [], 0
    while True:
        page = api(f"/datasets/{ds}/items?clean=1&offset={off}&limit=100&omit={','.join(DROP)}", token)
        if isinstance(page, dict):
            page = page.get("data", [])
        items += page
        if len(page) < 100:
            break
        off += 100
    print(f"run {rid}: {r['status']}, {len(items)} items, ${r.get('usageTotalUsd')}")
    return items


def fetch_pic(url: str, dest: Path) -> bool:
    from PIL import Image
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            im = Image.open(io.BytesIO(r.read())).convert("RGB")
        im.thumbnail((160, 160))
        dest.parent.mkdir(parents=True, exist_ok=True)
        im.save(dest, "JPEG", quality=80, optimize=True)
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  pic failed {dest.stem}: {e}")
        return False


def write(items: list[dict], users: list[str], fetched_at: str) -> None:
    by = {(i.get("username") or "").lower(): i for i in items if i.get("username")}
    rows = []
    for h in users:
        i = by.get(h)
        if not i:
            rows.append({"handle": "@" + h, "status": "not_found", "fetched_at": fetched_at})
            continue
        pic = PICS / f"{h}.jpg"
        url = i.get("profilePicUrlHD") or i.get("profilePicUrl")
        ok = pic.exists() or (url and fetch_pic(url, pic))
        rows.append({"handle": "@" + h, "status": "ok", "full_name": i.get("fullName") or "",
                     "verified": str(bool(i.get("verified"))).lower(), "private": str(bool(i.get("private"))).lower(),
                     "is_business": str(bool(i.get("isBusinessAccount"))).lower(),
                     "category": i.get("businessCategoryName") or "", "followers": i.get("followersCount", ""),
                     "following": i.get("followsCount", ""), "posts": i.get("postsCount", ""),
                     "biography": (i.get("biography") or "").replace("\n", " ").strip(),
                     "external_url": i.get("externalUrl") or "",
                     "pic_file": str(pic.relative_to(HERE)) if ok else "", "ig_id": i.get("id", ""),
                     "fetched_at": fetched_at})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    ok = [r for r in rows if r["status"] == "ok"]
    print(f"{OUT.relative_to(PROJECT)}: {len(ok)} ok, {len(rows) - len(ok)} not found, "
          f"{sum(1 for r in ok if r.get('pic_file'))} pictures")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--token-env", default="APIFY_CRISTI_2")
    ap.add_argument("--max-usd", type=float, default=1.6)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--pics-only", type=Path)
    ap.add_argument("--resume", help="id of a run already started: wait for it and download its items (no new charge)")
    a = ap.parse_args()
    users = handles()
    print(f"{len(users)} handles, estimated ${len(users) * PRICE:.2f}")
    if a.dry_run:
        return
    if a.pics_only:
        d = json.loads((a.pics_only / "profiles.json").read_text(encoding="utf-8"))
        return write(d["items"], d["handles"], d["fetched_at"])
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    items = run(env(a.token_env), users, a.max_usd, a.resume)
    items = [{k: v for k, v in i.items() if k not in DROP} for i in items]
    d = RAW / fetched_at.replace("-", "").replace(":", "")
    d.mkdir(parents=True, exist_ok=True)
    (d / "profiles.json").write_text(json.dumps({"actor": ACTOR, "fetched_at": fetched_at, "handles": users,
                                                 "items": items}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"saved {d.relative_to(PROJECT)}/profiles.json")
    write(items, users, fetched_at)


if __name__ == "__main__":
    main()
