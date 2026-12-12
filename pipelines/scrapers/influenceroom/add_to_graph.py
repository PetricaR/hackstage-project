#!/usr/bin/env python3
"""Add the Influence Room agency and its roster to the talent graph.

Reads   data/talents/collected/influenceroom_profiles.json   (from scrape.py)
Updates data/talents/graph/entities.csv   agency:influence-room + talents not yet in the graph
        data/talents/graph/relations.csv  talent REPRESENTED_BY agency:influence-room
        data/talents/graph/accounts.csv   social accounts linked from the profile pages

Talents already in the graph are matched by name / alias, then by a social handle
(Instagram, TikTok, YouTube, Facebook). Matched talents keep their entity; only
empty fields are filled.

Evidence level of the representation:
  L1-roster-site          card on influenceroom.ro/influencers/ (current roster)  -> confidence medium
  L2-agency-page-unlisted profile page exists but is not on /influencers/ (likely former) -> confidence low

Re-runnable: every row this script wrote before (relations and accounts whose source
is influenceroom.ro) is replaced, and entities are upserted, never duplicated.

    python3 pipelines/scrapers/influenceroom/add_to_graph.py            # write
    python3 pipelines/scrapers/influenceroom/add_to_graph.py --dry-run  # only print what would change
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PROFILES = ROOT / "data/talents" / "collected" / "influenceroom_profiles.json"
GRAPH = ROOT / "data/talents" / "graph"

AGENCY_ID = "agency:influence-room"
AGENCY_NAME = "Influence Room"
AGENCY_DESC = ("Romanian influencer talent management agency (influenceroom.ro). "
               "Roster scraped from https://influenceroom.ro/influencers/")
SOURCE_MARK = "influenceroom.ro"
FOUND_VIA = "influenceroom.ro profile page"


def ascii_fold(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", ascii_fold(s).lower())


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", ascii_fold(s).lower()).strip("-")


def norm_handle(h: str) -> str:
    return h.strip().strip("/").lstrip("@").lower()


def display_name(name: str) -> str:
    """Page cards are sometimes in capitals ("ANDREI BANUTA"); keep mixed-case names as they are."""
    return name.title() if name.isupper() and len(name) > 4 else name


def name_variants(name: str) -> set[str]:
    out = {norm(name), norm(re.sub(r"\(.*?\)", "", name))}
    out |= {norm(m) for m in re.findall(r"\((.*?)\)", name)}          # "Cristina Raluca (Rralusca)"
    out |= {norm(m) for m in re.findall(r"[\"'](.+?)[\"']", name)}     # 'Ionut "Goguci" Costea'
    return {v for v in out if len(v) > 2}


def account_handle(platform: str, handle: str) -> str:
    """Same format as the existing accounts.csv: @handle on Instagram / TikTok."""
    h = handle.lstrip("@")
    return f"@{h}" if platform in ("instagram", "tiktok") else h


def read_csv(path: Path) -> tuple[list[str], list[dict]]:
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return list(r.fieldnames or []), list(r)


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, "") for k in fields})


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    profiles = json.loads(PROFILES.read_text(encoding="utf-8"))
    ef, entities = read_csv(GRAPH / "entities.csv")
    rf, relations = read_csv(GRAPH / "relations.csv")
    af, accounts = read_csv(GRAPH / "accounts.csv")

    # Drop what an earlier run of this script wrote.
    relations = [r for r in relations if SOURCE_MARK not in (r.get("source_url") or "")]
    accounts = [a for a in accounts if (a.get("found_via") or "") != FOUND_VIA]

    by_id = {e["entity_id"]: e for e in entities}
    name_index: dict[str, set[str]] = {}
    for e in entities:
        if e["entity_type"] != "talent":
            continue
        for n in [e["canonical_name"], *re.split(r"[|;]", e.get("aliases") or "")]:
            if n.strip():
                for v in name_variants(n):
                    name_index.setdefault(v, set()).add(e["entity_id"])
    # Generic handles (e.g. facebook "profile.php") must not match anything.
    handle_count: dict[tuple[str, str], int] = {}
    for a in accounts:
        k = (a["platform"], norm_handle(a["handle"]))
        handle_count[k] = handle_count.get(k, 0) + 1
    handle_index = {(a["platform"], norm_handle(a["handle"])): a["entity_id"] for a in accounts
                    if handle_count[(a["platform"], norm_handle(a["handle"]))] == 1
                    and not norm_handle(a["handle"]).startswith("profile.php")}
    # Known accounts, by handle and by platform id (YouTube channel ids appear as handles on the site).
    account_keys = {(a["entity_id"], a["platform"], norm_handle(a["handle"])) for a in accounts}
    account_keys |= {(a["entity_id"], a["platform"], norm_handle(a["platform_id"])) for a in accounts if a["platform_id"]}
    handle_index.update({(a["platform"], norm_handle(a["platform_id"])): a["entity_id"] for a in accounts
                         if a["platform"] == "youtube" and a["platform_id"]})

    # Agency node.
    if AGENCY_ID not in by_id:
        row = {k: "" for k in ef} | {"entity_id": AGENCY_ID, "entity_type": "agency",
                                      "canonical_name": AGENCY_NAME, "description": AGENCY_DESC}
        entities.append(row)
        by_id[AGENCY_ID] = row

    stats = {"matched_name": 0, "matched_handle": 0, "new": 0, "relations": 0, "accounts": 0}
    log = []
    for p in profiles:
        name = display_name(p["name"])
        handles = [(x["platform"], norm_handle(x["handle"])) for x in p["platforms"] if x["handle"]]

        # 1) name / alias, 2) unique social handle, 3) new talent
        tid, how = None, None
        cands = set().union(*(name_index.get(v, set()) for v in name_variants(p["name"])))
        if len(cands) == 1:
            tid, how = cands.pop(), "name"
        if not tid:
            hits = {handle_index[h] for h in handles if h in handle_index}
            if len(hits) == 1:
                tid, how = hits.pop(), "handle"
        if not tid:
            base = slugify(re.sub(r"\(.*?\)", "", name)) or p["slug"]
            tid, how = f"talent:{base}", "new"
            if tid in by_id and by_id[tid]["entity_type"] != "talent":
                tid = f"talent:{p['slug']}"
        if how == "new":
            if tid not in by_id:
                row = {k: "" for k in ef} | {"entity_id": tid, "entity_type": "talent", "canonical_name": name}
                entities.append(row)
                by_id[tid] = row
            stats["new"] += 1
        else:
            stats["matched_" + how] += 1

        # Fill only empty fields of the talent entity.
        e = by_id[tid]
        if not e.get("position_label") and p.get("category"):
            e["position_label"] = p["category"]
        if not e.get("description") and p.get("bio"):
            e["description"] = p["bio"].replace("\n", " ")
        if norm(e["canonical_name"]) != norm(name):
            al = [x for x in re.split(r"[|;]", e.get("aliases") or "") if x.strip()]
            if name not in al:
                e["aliases"] = "|".join(al + [name])

        # Representation relation.
        listed = p.get("on_listing", True)
        relations.append({
            "rel_id": f"rir-{p['slug']}",
            "subject_id": tid,
            "predicate": "REPRESENTED_BY",
            "object_id": AGENCY_ID,
            "evidence_level": "L1-roster-site" if listed else "L2-agency-page-unlisted",
            "evidence_type": "agency_site",
            "role": p.get("category", ""),
            "as_of": p["checked_at"][:7],
            "year": p["checked_at"][:4],
            "year_basis": "as_of",
            "source_url": p["source_url"],
            "checked_at": p["checked_at"],
            "note": ("Card on influenceroom.ro/influencers" if listed
                     else "Profile page on influenceroom.ro, not linked from /influencers/ (possibly former roster)"),
        })
        stats["relations"] += 1

        # Accounts linked from the profile page.
        for x in p["platforms"]:
            if not x["handle"]:
                continue
            key = (tid, x["platform"], norm_handle(x["handle"]))
            if key in account_keys:
                continue  # already known from another source
            account_keys.add(key)
            yt_id = x["handle"] if x["platform"] == "youtube" and x["handle"].startswith("UC") else ""
            accounts.append({
                "entity_id": tid, "canonical_name": e["canonical_name"], "platform": x["platform"],
                "handle": account_handle(x["platform"], x["handle"]), "platform_id": yt_id, "url": x["url"],
                "status": "confirmed", "trust": "medium", "how": "agency_site_link",
                "followers": "" if x["count"] is None else x["count"],
                "found_via": FOUND_VIA, "checked_at": p["checked_at"],
                "note": f"followers as shown on {p['source_url']} ({x['count_text']})",
            })
            stats["accounts"] += 1
        log.append(f"  {p['slug']:22} -> {tid:32} ({how}{'' if listed else ', unlisted'})")

    print("\n".join(log), file=sys.stderr)
    print(f"agency {AGENCY_ID}; talents: {stats['matched_name']} matched by name, "
          f"{stats['matched_handle']} by handle, {stats['new']} new; "
          f"{stats['relations']} REPRESENTED_BY relations, {stats['accounts']} new accounts", file=sys.stderr)
    if args.dry_run:
        print("dry run: nothing written", file=sys.stderr)
        return 0
    write_csv(GRAPH / "entities.csv", ef, entities)
    write_csv(GRAPH / "relations.csv", rf, relations)
    write_csv(GRAPH / "accounts.csv", af, accounts)
    print(f"updated {GRAPH}/entities.csv, relations.csv, accounts.csv", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
