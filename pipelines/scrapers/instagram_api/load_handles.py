"""Create the three BigQuery tables and add the Instagram handles to the list. Safe to re-run.

    PYTHONPATH=src .venv/bin/python pipelines/scrapers/instagram_api/load_handles.py
    PYTHONPATH=src .venv/bin/python pipelines/scrapers/instagram_api/load_handles.py --csv other.csv --source scouting

The CSV needs a `handle` column (`full_name` is optional). Handles already in the list keep their row, so switching
one off with `UPDATE ... SET active = FALSE` survives a reload. Profiles already read on this machine
(var/instagram_cache) are copied too, unless BigQuery has a read of that handle.
"""
from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from main import SCHEMAS, Store, to_rows
from services.instagram_discovery import clean_handle
from services.paths import TALENTS, VAR


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", default="global-records-group-e-dev.warehouse_dev")
    ap.add_argument("--csv", type=Path, default=TALENTS / "collected/ig_profiles_light.csv")
    ap.add_argument("--source", default="graph3")
    a = ap.parse_args()
    store = Store(a.dataset)
    bq, client = store.bq, store.client
    for name in SCHEMAS:
        t = bq.Table(f"{a.dataset}.{name}", schema=store.schema(name))
        if name != "ig_handles":
            t.clustering_fields = ["handle"]
        client.create_table(t, exists_ok=True)

    now = datetime.now(timezone.utc).isoformat()
    have = {r.handle for r in client.query(f"SELECT handle FROM `{a.dataset}.ig_handles`").result()}
    new: dict[str, dict] = {}
    with a.csv.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            h = clean_handle(r["handle"])
            if h not in have:
                new.setdefault(h, {"handle": h, "name": r.get("full_name") or None, "active": True, "source": a.source, "added_at": now})
    store.append("ig_handles", list(new.values()))

    listed = have | set(new)
    read = {r.handle for r in client.query(f"SELECT DISTINCT handle FROM `{a.dataset}.ig_profiles`").result()}
    profiles, posts = [], []
    for p in sorted((VAR / "instagram_cache").glob("*.25.json")):
        h = p.name.removesuffix(".25.json")
        if h in listed and h not in read:
            hit = json.loads(p.read_text(encoding="utf-8"))
            row, more = to_rows(h, hit["profile"], hit["fetched_at"])
            profiles.append(row)
            posts += more
    store.append("ig_posts", posts)
    store.append("ig_profiles", profiles)
    print(f"handles: +{len(new)} (total {len(listed)}); copied from the local cache: {len(profiles)} profiles, {len(posts)} posts")


if __name__ == "__main__":
    main()
