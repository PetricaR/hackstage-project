"""Cloud Run Job: read every due Instagram handle through Meta's official API and append the numbers to BigQuery.

Reads  <dataset>.ig_handles    the list: active handles only
Writes <dataset>.ig_profiles   one row per handle per read (status ok / unreadable)
       <dataset>.ig_posts      one row per post per read

A handle is due when its last read is older than REFRESH_DAYS. Meta's hourly limit stops a run after ~60 accounts,
so the job saves what it has, waits WAIT_MINUTES and goes on. Progress lives in BigQuery: a new execution resumes.
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime
from typing import Any, Callable

from services import instagram_discovery as ig

T, REQ = "TIMESTAMP", "REQUIRED"
SCHEMAS: dict[str, list[tuple[str, ...]]] = {
    "ig_handles": [("handle", "STRING", REQ), ("name", "STRING"), ("active", "BOOL", REQ), ("source", "STRING"), ("added_at", T, REQ)],
    "ig_profiles": [("handle", "STRING", REQ), ("status", "STRING", REQ), ("username", "STRING"), ("ig_id", "STRING"), ("name", "STRING"),
                    ("biography", "STRING"), ("website", "STRING"), ("followers", "INT64"), ("following", "INT64"), ("posts_total", "INT64"),
                    ("fetched_at", T, REQ)],
    "ig_posts": [("handle", "STRING", REQ), ("post_id", "STRING", REQ), ("url", "STRING"), ("type", "STRING"), ("published", T),
                 ("caption", "STRING"), ("likes", "INT64"), ("comments", "INT64"), ("views", "INT64"), ("fetched_at", T, REQ)],
}
BATCH = 20
MAX_ERRORS_IN_A_ROW = 10


def log(severity: str, message: str, **fields: Any) -> None:
    print(json.dumps({"severity": severity, "message": message, **fields}, ensure_ascii=False), flush=True)


def bq_time(s: str | None) -> str | None:
    """Meta writes 2026-12-07T15:06:41+0000; BigQuery wants the offset as +00:00."""
    return datetime.fromisoformat(s).isoformat() if s else None


def to_rows(handle: str, profile: dict | None, fetched_at: str) -> tuple[dict, list[dict]]:
    if profile is None:
        return {"handle": handle, "status": "unreadable", "fetched_at": fetched_at}, []
    row = {"handle": handle, "status": "ok", "username": profile["handle"], "fetched_at": fetched_at,
           **{k: profile[k] for k in ("ig_id", "name", "biography", "website", "followers", "following", "posts_total")}}
    posts = [{"handle": handle, "post_id": p["id"], "fetched_at": fetched_at, "published": bq_time(p["published"]),
              **{k: p[k] for k in ("url", "type", "caption", "likes", "comments", "views")}} for p in profile["posts"]]
    return row, posts


class Store:
    def __init__(self, dataset: str):
        from google.cloud import bigquery

        self.bq, self.dataset = bigquery, dataset
        self.client = bigquery.Client(project=dataset.split(".")[0])

    def schema(self, table: str) -> list:
        return [self.bq.SchemaField(c[0], c[1], mode=c[2] if len(c) > 2 else "NULLABLE") for c in SCHEMAS[table]]

    def due(self, days: int) -> list[str]:
        sql = f"""
            SELECT h.handle FROM `{self.dataset}.ig_handles` h
            LEFT JOIN (SELECT handle, MAX(fetched_at) AS last FROM `{self.dataset}.ig_profiles` GROUP BY handle) p USING (handle)
            WHERE h.active AND (p.last IS NULL OR p.last < TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL @days DAY))
            ORDER BY p.last NULLS FIRST, h.handle"""
        cfg = self.bq.QueryJobConfig(query_parameters=[self.bq.ScalarQueryParameter("days", "INT64", days)])
        return [r.handle for r in self.client.query(sql, job_config=cfg).result()]

    def append(self, table: str, rows: list[dict]) -> None:
        if rows:
            cfg = self.bq.LoadJobConfig(schema=self.schema(table), write_disposition="WRITE_APPEND", create_disposition="CREATE_NEVER")
            self.client.load_table_from_json(rows, f"{self.dataset}.{table}", job_config=cfg).result()


def run(client: ig.InstagramClient, store: Any, days: int, wait_minutes: float, max_hours: float,
        sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic) -> int:
    """Returns the process exit code."""
    todo = store.due(days)
    log("INFO", "Start", due=len(todo))
    end = clock() + max_hours * 3600
    profiles: list[dict] = []
    posts: list[dict] = []
    done = unreadable = errors = 0

    def flush() -> None:
        # Posts first: the profile row is what marks a handle as read.
        store.append("ig_posts", posts)
        posts.clear()
        store.append("ig_profiles", profiles)
        profiles.clear()

    i = 0
    while i < len(todo):
        handle = todo[i]
        try:
            fetched_at = client.clock().isoformat()
            row, more = to_rows(handle, client.profile(handle), fetched_at)
        except ig.RateLimited:
            flush()
            if clock() + wait_minutes * 60 > end:
                log("WARNING", "Out of time, the next execution goes on from here", read=done, left=len(todo) - i)
                return 0
            log("INFO", "Meta limit reached, waiting", read=done, left=len(todo) - i, minutes=wait_minutes)
            sleep(wait_minutes * 60)
            continue
        except (ig.TokenExpired, ig.PermissionMissing, ig.MissingToken) as e:
            flush()
            log("ERROR", str(e), read=done, left=len(todo) - i)
            return 1
        except (ig.InstagramError, ValueError) as e:
            log("WARNING", "Skipped", handle=handle, error=str(e))
            i, errors = i + 1, errors + 1
            if errors >= MAX_ERRORS_IN_A_ROW:
                flush()
                log("ERROR", "Too many errors in a row", read=done)
                return 1
            continue
        i, done, errors = i + 1, done + 1, 0
        unreadable += row["status"] == "unreadable"
        profiles.append(row)
        posts.extend(more)
        if len(profiles) >= BATCH:
            flush()
    flush()
    log("INFO", "Done", read=done, unreadable=unreadable, skipped=len(todo) - done)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(run(
        ig.InstagramClient(cache_dir="/tmp/instagram_cache"),
        Store(os.environ["BQ_DATASET"]),
        days=int(os.environ.get("REFRESH_DAYS", "7")),
        wait_minutes=float(os.environ.get("WAIT_MINUTES", "30")),
        max_hours=float(os.environ.get("MAX_HOURS", "11.5")),
    ))
