"""Start one Cloud Run Job execution that scrapes many profiles in parallel.

Each Cloud Run task gets its own container (and usually its own outbound IP and rate budget).
main.py gives task i the targets i, i+N, i+2N, ... so with --per-task 1 every profile gets its own task.

    # profiles.txt: one username or URL per line (a CSV works too: first column, or a column named
    # username / url / instagram)
    python launch.py --profiles profiles.txt --type posts --limit 100 --since 2026-01-01
    python launch.py --profiles profiles.txt --type details --per-task 5
    python launch.py --input inputs/example_posts.json --wait

How many tasks run at the same time is the job's --parallelism (deploy.sh, PARALLELISM=20 by default).
The rest wait in the queue. One execution can have up to 10,000 tasks.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import os
import subprocess
import sys
from pathlib import Path

from main import classify


def gcloud(*args: str, capture: bool = False) -> str:
    res = subprocess.run(["gcloud", *args], check=True, text=True, capture_output=capture)
    return res.stdout.strip() if capture else ""


def read_profiles(path: Path) -> list[str]:
    lines = path.read_text().splitlines()
    if path.suffix.lower() == ".csv":
        rows = list(csv.reader(lines))
        header = [h.strip().lower() for h in rows[0]] if rows else []
        col = next((header.index(c) for c in ("username", "url", "instagram") if c in header), None)
        rows = rows[1:] if col is not None else rows
        col = col or 0
        values = [r[col] for r in rows if len(r) > col]
    else:
        values = lines
    return [v.strip() for v in values if v.strip() and not v.strip().startswith("//")]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--input", type=Path, help="Apify-style input JSON")
    src.add_argument("--profiles", type=Path, help="txt/csv with one username or URL per line")
    ap.add_argument("--type", default="posts", choices=["posts", "reels", "details", "mentions", "comments"])
    ap.add_argument("--limit", type=int, default=50, help="resultsLimit per profile")
    ap.add_argument("--since", help='onlyPostsNewerThan, e.g. "2026-01-01" or "30 days"')
    ap.add_argument("--per-task", type=int, default=1, help="profiles per task (default 1)")
    ap.add_argument("--max-tasks", type=int, default=500, help="cap on tasks in one execution")
    ap.add_argument("--job", default=os.environ.get("JOB", "ig-scraper"))
    ap.add_argument("--region", default=os.environ.get("REGION", "europe-west1"))
    ap.add_argument("--project", default=os.environ.get("PROJECT_ID"))
    ap.add_argument("--bucket", default=os.environ.get("BUCKET"))
    ap.add_argument("--wait", action="store_true", help="block until the execution finishes")
    ap.add_argument("--dry-run", action="store_true", help="print what would run, start nothing")
    args = ap.parse_args()

    if args.input:
        cfg = json.loads(args.input.read_text())
    else:
        cfg = {"directUrls": read_profiles(args.profiles), "resultsType": args.type,
               "resultsLimit": args.limit, "addParentData": True}
        if args.since:
            cfg["onlyPostsNewerThan"] = args.since

    targets, bad = set(), []
    for raw in cfg.get("directUrls", []):
        try:
            targets.add(classify(raw))
        except ValueError:
            bad.append(raw)
    if bad:
        print(f"Skipping {len(bad)} unrecognised entries: {bad[:5]}", file=sys.stderr)
    n = len(targets) + int(cfg.get("searchLimit", 5) if cfg.get("search") else 0)
    if n == 0:
        sys.exit("No targets in the input")

    tasks = min(math.ceil(n / max(args.per_task, 1)), args.max_tasks, 10_000)
    project = args.project or gcloud("config", "get-value", "project", capture=True)
    bucket = args.bucket or f"{project}-instagram"
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    uri = f"gs://{bucket}/inputs/{stamp}-{cfg.get('resultsType', 'posts')}.json"

    print(f"{n} targets -> {tasks} tasks (~{math.ceil(n / tasks)} per task), input {uri}")
    execute = ["run", "jobs", "execute", args.job, "--region", args.region, "--project", project,
               "--tasks", str(tasks), "--update-env-vars", f"JOB_INPUT_URI={uri}"]
    execute.append("--wait" if args.wait else "--async")
    if args.dry_run:
        print("gcloud " + " ".join(execute))
        return 0

    local = Path(os.environ.get("TMPDIR", "/tmp")) / f"ig-input-{stamp}.json"
    local.write_text(json.dumps(cfg, ensure_ascii=False, indent=1))
    gcloud("storage", "cp", str(local), uri)
    gcloud(*execute)
    print(f"Results: gs://{bucket}/instagram/<execution>/ and BigQuery (filter run_id = execution name)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
