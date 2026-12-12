#!/usr/bin/env python3
"""Add the Influence Room roster (influenceroom.ro, a competing talent agency) to the talent knowledge graph.

Steps (all run by default; pick with --steps):
  fetch   read the public site (a Readymag project): the page list from /influencers, then each creator's
          page snippet for bio, platform follower counts and social links; the roster page gives each
          creator's category. Writes data/competitors/influenceroom/roster.json.
  merge   start from the base graph data/wbt/kg_bq/kg_graph.json and add one agency node
          (agency:influence-room), one talent node per creator (reusing an existing talent when the
          Instagram handle or the name matches), REPRESENTED_BY edges with L1-roster-site evidence,
          social accounts and a results.competitors summary. Writes data/wbt/kg_bq_competiton/kg_graph.json.
  render  fill scripts/talent_kg_template.html with that JSON -> data/wbt/kg_bq_competiton/index.html.

Offline after fetch: `--steps merge,render` reuses roster.json. Nothing here touches BigQuery.

    python3 scripts/kg_add_influenceroom.py
    python3 scripts/kg_add_influenceroom.py --steps merge,render
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import unicodedata
import urllib.request
from collections import Counter
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]  # repository root
DATA = ROOT / "data" / "graph_v1"
BASE_GRAPH = DATA / "wbt" / "kg_bq" / "kg_graph.json"
OUT_DIR = DATA / "wbt" / "kg_bq_competiton"
ROSTER = DATA / "competitors" / "influenceroom" / "roster.json"
TEMPLATE = Path(__file__).with_name("talent_kg_template.html")

SITE = "https://influenceroom.ro"
AGENCY_ID = "agency:influence-room"
AGENCY_NAME = "Influence Room"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
NON_PROFILE = {"index", "influencers", "brands", "creators", "newsfeed", "contact", "join"}
PLATFORMS = {"Instagram": "instagram", "TikTok": "tiktok", "YouTube": "youtube", "Facebook": "facebook"}
DOMAINS = {"instagram.com": "instagram", "tiktok.com": "tiktok", "youtube.com": "youtube", "facebook.com": "facebook"}


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def get(url: str, tries: int = 3) -> str:
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", errors="ignore")
        except OSError as e:
            if i == tries - 1:
                raise
            log(f"  retry {url}: {e}")
            time.sleep(2 * (i + 1))
    raise RuntimeError("unreachable")


def text_lines(snippet: str) -> list[str]:
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", snippet, flags=re.S)
    return [s for s in (html.unescape(x).strip() for x in re.sub(r"<[^>]+>", "\n", t).split("\n")) if s]


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", s)


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def count(s: str) -> int | None:
    m = re.fullmatch(r"([\d.,]+)\s*([KkMm]?)", s.strip())
    if not m:
        return None
    n = float(m.group(1).replace(",", "."))
    return round(n * {"": 1, "k": 1_000, "m": 1_000_000}[m.group(2).lower()])


def handle_of(platform: str, url: str) -> str:
    path = re.sub(r"^https?://(www\.|m\.)?[^/]+/", "", url).split("?")[0].strip("/")
    if platform == "youtube":
        return path.split("/")[-1] if path.startswith("channel/") else path.split("/")[0]
    if platform == "facebook" and path.startswith(("p/", "people/")):
        return path.split("/")[1]
    h = path.split("/")[0].lstrip("@")
    return "@" + h if h else ""


# ---------- fetch ----------
def parse_profile(snippet: str, title: str, uri: str) -> dict[str, Any]:
    lines = text_lines(snippet)
    start = lines.index("Ⓒ IR, 2025") + 1 if "Ⓒ IR, 2025" in lines else 0
    stop = lines.index("Platforms") if "Platforms" in lines else len(lines)
    heading, bio = lines[start] if start < stop else "", lines[start + 1 : stop]
    stats: list[tuple[str, int]] = []
    tail = lines[stop + 1 :]
    for i, tok in enumerate(tail):
        if tok in PLATFORMS and i and count(tail[i - 1]) is not None:
            stats.append((PLATFORMS[tok], count(tail[i - 1])))
    links: list[tuple[str, str]] = []
    for u in re.findall(r'href="(https?://[^"]+)"', snippet):
        host = re.sub(r"^https?://(www\.|m\.)?", "", u).split("/")[0]
        if host in DOMAINS and (DOMAINS[host], u) not in links:
            links.append((DOMAINS[host], u))
    # the k-th count for a platform belongs to the k-th link of that platform, both in page order
    accounts, seen = [], Counter()
    for plat, n in stats:
        k = seen[plat]
        seen[plat] += 1
        urls = [u for p, u in links if p == plat]
        url = urls[k] if k < len(urls) else None
        accounts.append({"platform": plat, "followers": n, "url": url, "handle": handle_of(plat, url) if url else None})
    for plat, u in links:  # links without a count
        if not any(a["url"] == u for a in accounts):
            accounts.append({"platform": plat, "followers": None, "url": u, "handle": handle_of(plat, u)})
    name = re.sub(r"\s*—\s*Influence Room\s*$", "", title).strip()
    alias = re.search(r"\(([^)]+)\)", heading)
    return {
        "uri": uri,
        "url": f"{SITE}/{uri}/",
        "name": name,
        "heading": heading,
        "alias": alias.group(1).strip() if alias else None,
        "bio": "\n\n".join(bio),
        "accounts": accounts,
    }


def roster_categories(snippet: str) -> tuple[list[tuple[str, str]], str | None]:
    lines = text_lines(snippet)
    i = next(i for i, s in enumerate(lines) if s.startswith("We care for all the creators")) + 1
    j = lines.index("Last update") if "Last update" in lines else len(lines)
    body = [s for s in lines[i:j] if s != "E"]
    pairs = list(zip(body[0::2], body[1::2]))  # (category, name)
    as_of = re.sub(r"\s+", " ", lines[j + 1]) if j + 1 < len(lines) else None
    return pairs, as_of


def step_fetch(out: Path, delay: float) -> dict:
    page = get(f"{SITE}/influencers")
    blob = re.search(r'<script type="application/json"[^>]*data-content="([^"]*)"', page)
    if not blob:
        sys.exit("influenceroom.ro: Readymag data blob not found; the site layout changed")
    pages = json.loads(html.unescape(blob.group(1)))["project"]["pages"]
    by_uri = {p["uri"]: p for p in pages}
    pairs, as_of = roster_categories(get(by_uri["influencers"]["htmlUrl"]))
    log(f"roster page: {len(pairs)} creators listed, last update {as_of}")
    profiles = []
    for p in pages:
        if p["uri"] in NON_PROFILE or p.get("hidden"):
            continue
        profiles.append(parse_profile(get(p["htmlUrl"]), p["title"], p["uri"]))
        time.sleep(delay)
    log(f"profile pages: {len(profiles)}")
    # categories come from the roster grid, whose spelling differs from page titles now and then
    for prof in profiles:
        keys = {norm(prof["name"]), norm(prof["heading"]), norm(prof["uri"])}
        best = max(pairs, key=lambda c: max(SequenceMatcher(None, norm(c[1]), k).ratio() for k in keys))
        score = max(SequenceMatcher(None, norm(best[1]), k).ratio() for k in keys)
        # a published profile page missing from the roster grid is most likely a former roster member
        prof["on_roster_grid"] = score >= 0.8
        prof["category"] = best[0] if score >= 0.8 else None
        prof["roster_label"] = best[1] if score >= 0.8 else None
    listed = {p["roster_label"] for p in profiles}
    missing = [n for _, n in pairs if n not in listed]
    if missing:
        log(f"listed on the roster grid without a profile page: {missing}")
    data = {
        "agency": AGENCY_NAME,
        "site": SITE,
        "fetched_at": date.today().isoformat(),
        "site_last_update": as_of,
        "profiles": profiles,
        "roster_only": missing,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"wrote {rel(out)}")
    return data


# ---------- merge ----------
def site_as_of(label: str | None) -> str | None:
    months = "january february march april may june july august september october november december".split()
    m = re.match(r"([A-Za-z]+)\s+(\d{4})", label or "")
    if m and m.group(1).lower() in months:
        return f"{m.group(2)}-{months.index(m.group(1).lower()) + 1:02d}"
    return None


def step_merge(roster: dict, base: Path, out: Path) -> dict:
    g = json.loads(base.read_text(encoding="utf-8"))
    nodes, edges = g["nodes"], g["edges"]
    accounts, evidence = g.setdefault("accounts", {}), g.setdefault("evidence", {})
    by_id = {n["id"]: n for n in nodes}
    if AGENCY_ID in by_id:
        sys.exit(f"{rel(base)} already contains {AGENCY_ID}; merge expects the graph without it")

    # match keys for talents already in the graph
    by_name: dict[str, str] = {}
    by_handle: dict[tuple[str, str], str] = {}
    for n in nodes:
        if n["type"] != "talent":
            continue
        for s in [n["name"], *(n["p"].get("aliases") or [])]:
            by_name.setdefault(norm(s), n["id"])
        for a in accounts.get(n["id"], []):
            if a.get("handle"):
                by_handle.setdefault((a["platform"], norm(a["handle"])), n["id"])
        if n["p"].get("ig_network_handle"):
            by_handle.setdefault(("instagram", norm(n["p"]["ig_network_handle"])), n["id"])

    checked, as_of = roster["fetched_at"], site_as_of(roster.get("site_last_update"))
    year = int((as_of or checked)[:4])
    nodes.append({"id": AGENCY_ID, "type": "agency", "name": AGENCY_NAME, "p": {
        "description": f"Romanian talent management and influencer marketing agency ({SITE}); roster scraped "
                       f"{checked}, site last updated {roster.get('site_last_update') or 'unknown'}",
        "competitor_of": "agency:wbt", "website": SITE, "last_activity_year": year}})

    rid, matched, added = 0, [], []
    for prof in roster["profiles"]:
        tid, how = None, None
        for a in prof["accounts"]:
            if a["handle"] and (a["platform"], norm(a["handle"])) in by_handle:
                tid, how = by_handle[(a["platform"], norm(a["handle"]))], f"{a['platform']} handle {a['handle']}"
                break
        if not tid:
            for s in (prof["name"], prof.get("alias")):
                if s and norm(s) in by_name:
                    tid, how = by_name[norm(s)], "name"
                    break
        first = {}
        for a in prof["accounts"]:
            first.setdefault(a["platform"], a)
        props = {
            "roster_category": prof.get("category"),
            "bio_agency_site": prof["bio"] or None,
            "bio_agency_as_of": f"{AGENCY_NAME} site, {roster.get('site_last_update') or checked}",
            "ig_followers": first.get("instagram", {}).get("followers"),
            "tiktok_followers": first.get("tiktok", {}).get("followers"),
            "youtube_subscribers": first.get("youtube", {}).get("followers"),
            "facebook_followers": first.get("facebook", {}).get("followers"),
            "followers_as_of": f"{AGENCY_NAME} site, {roster.get('site_last_update') or checked}",
            "agency_profile_url": prof["url"],
        }
        if tid:
            node = by_id[tid]
            for k, v in props.items():  # never overwrite what the base graph already knows
                if v is not None and node["p"].get(k) is None:
                    node["p"][k] = v
            matched.append({"talent_id": tid, "talent": node["name"], "ir_name": prof["name"], "matched_by": how,
                            "also_with": sorted({by_id[e["o"]]["name"] for e in edges
                                                 if e["s"] == tid and e["pred"] in ("REPRESENTED_BY", "SIGNED_TO")})})
        else:
            tid = f"talent:{slug(prof['name'])}"
            while tid in by_id:
                tid += "-ir"
            aliases = [prof["alias"]] if prof.get("alias") else []
            node = {"id": tid, "type": "talent", "name": prof["name"],
                    "p": {k: v for k, v in {**props, "aliases": aliases or None, "last_activity_year": year}.items() if v is not None}}
            nodes.append(node)
            by_id[tid] = node
            added.append(tid)
        have = {(a["platform"], norm(a.get("handle") or "")) for a in accounts.get(tid, [])}
        for a in prof["accounts"]:
            if a["url"] and (a["platform"], norm(a["handle"] or "")) not in have:
                accounts.setdefault(tid, []).append({"platform": a["platform"], "handle": a["handle"], "url": a["url"],
                                                     "source": f"agency site ({AGENCY_NAME})", "human_verified": False})
        rid += 1
        current = prof.get("on_roster_grid", True)
        level = "L1-roster-site" if current else "L1-historical"
        edges.append({"s": tid, "o": AGENCY_ID, "pred": "REPRESENTED_BY", "p": {
            "evidence_levels": [level], "evidence_types": ["agency_site"], "last_checked_at": checked,
            "max_evidence_tier": 1, "n_evidence": 1, "n_sources": 1, "platforms": ["Website"],
            "recency": "current" if current else "past", "year_max": year, "year_min": year}})
        evidence[f"{tid}|REPRESENTED_BY|{AGENCY_ID}"] = [{
            "rel_id": f"ir{rid:04d}", "evidence_level": level, "evidence_type": "agency_site",
            "platform": "Website", "year": year, "as_of": as_of or checked, "source_url": prof["url"],
            "checked_at": checked,
            "note": f"{AGENCY_NAME} profile page; " + (f"on the roster grid as {prof['category']}" if current else
                    f"page still published but not on the roster grid (last update {roster.get('site_last_update')}): likely former roster")}]
        if tid in {m["talent_id"] for m in matched}:
            matched[-1]["ir_recency"] = "current" if current else "past"

    res = g.setdefault("results", {})
    res["competitors"] = [{
        "agency_id": AGENCY_ID, "agency": AGENCY_NAME, "site": SITE, "talents": len(roster["profiles"]),
        "current": sum(p.get("on_roster_grid", True) for p in roster["profiles"]),
        "past": sum(not p.get("on_roster_grid", True) for p in roster["profiles"]),
        "new_talents": len(added), "shared_with_graph": len(matched),
        "shared_with_wbt": sum("WBT" in m["also_with"] for m in matched), "checked_at": checked,
        "site_last_update": roster.get("site_last_update"),
        "categories": [{"category": k, "talents": v} for k, v in
                       Counter(p.get("category") or "unknown" for p in roster["profiles"]).most_common()],
        "shared": matched, "roster_only": roster.get("roster_only", [])}]
    g.setdefault("page", {})["title"] = f"WBT vs {AGENCY_NAME}: talent knowledge graph"
    g["bq"]["competitor_overlay"] = f"{AGENCY_NAME} roster added offline from {rel(ROSTER)}; not loaded into BigQuery"

    out.mkdir(parents=True, exist_ok=True)
    path = out / "kg_graph.json"
    path.write_text(json.dumps(g, ensure_ascii=False, default=str), encoding="utf-8")
    log(f"merged {len(roster['profiles'])} {AGENCY_NAME} creators: {len(added)} new talents, {len(matched)} already in the graph")
    for m in matched:
        log(f"  = {m['ir_name']} -> {m['talent_id']} (by {m['matched_by']}; also {', '.join(m['also_with']) or 'no roster'})")
    log(f"wrote {rel(path)} ({path.stat().st_size // 1024} KB)")
    return g


def step_render(out: Path, template: Path) -> None:
    blob = (out / "kg_graph.json").read_text(encoding="utf-8").replace("</", "<\\/")
    page = out / "index.html"
    page.write_text(template.read_text(encoding="utf-8").replace("__DATA__", blob), encoding="utf-8")
    log(f"wrote {rel(page)} ({page.stat().st_size // 1024} KB)")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--steps", default="fetch,merge,render")
    p.add_argument("--base", type=Path, default=BASE_GRAPH, help="graph JSON to add the roster to")
    p.add_argument("--roster", type=Path, default=ROSTER)
    p.add_argument("--out-dir", type=Path, default=OUT_DIR)
    p.add_argument("--template", type=Path, default=TEMPLATE)
    p.add_argument("--delay", type=float, default=0.3, help="seconds between page requests")
    args = p.parse_args()
    steps = {s.strip() for s in args.steps.split(",")}
    roster = step_fetch(args.roster, args.delay) if "fetch" in steps else None
    if "merge" in steps:
        roster = roster or json.loads(args.roster.read_text(encoding="utf-8"))
        step_merge(roster, args.base, args.out_dir)
    if "render" in steps:
        step_render(args.out_dir, args.template)


if __name__ == "__main__":
    main()
