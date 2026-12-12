"""Instagram scraper for Cloud Run Jobs, with Apify-compatible input and output.

Input  (same field names as apify/instagram-scraper):
    directUrls          profile / post / reel / hashtag / location URLs, or bare "username" / "#tag"
    search, searchType  "user" | "hashtag" | "place"   (instead of, or in addition to, directUrls)
    searchLimit         how many search hits to expand (default 5)
    resultsType         "posts" | "reels" | "comments" | "details" | "mentions"
    resultsLimit        max items per target (default 50)
    onlyPostsNewerThan  "2026-01-01" or "30 days"
    addParentData       true -> attach the target URL/type to each item

The input is read from JOB_INPUT (inline JSON), JOB_INPUT_URI (gs://... or a local path) or argv[1].

Output: one JSON object per line, field names as in Apify's dataset items. Written to
    ./out/<run_id>/task-<n>.jsonl                 always
    gs://$OUTPUT_BUCKET/instagram/<run_id>/...    if OUTPUT_BUCKET is set
    BigQuery table $BQ_TABLE                      if BQ_TABLE is set (project.dataset.table)

Access: set INSTA_SESSION_ID (the `sessionid` cookie of a logged-in instagram.com browser session;
read from the environment, or from a .env file when run locally) for what Instagram only serves to
logged-in users: comments, hashtags, places, mentions, search. Without it the job runs logged out.

Parallelism: Cloud Run sets CLOUD_RUN_TASK_INDEX / CLOUD_RUN_TASK_COUNT; targets are split across tasks.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import secrets
import sys
import uuid
from itertools import islice
from pathlib import Path
from typing import Any, Iterable, Iterator
from urllib.parse import unquote, urlparse

try:  # local runs: pick up INSTA_SESSION_ID etc. from the nearest .env (not present in the container)
    from dotenv import find_dotenv, load_dotenv

    load_dotenv(find_dotenv(usecwd=True))
except ImportError:
    pass

from instaloader import Hashtag, Instaloader, Post, Profile, TopSearchResults
from instaloader.exceptions import (
    AbortDownloadException,
    InstaloaderException,
    LoginRequiredException,
    PrivateProfileNotFollowedException,
    ProfileNotExistsException,
    QueryReturnedNotFoundException,
    TooManyRequestsException,
)

RESULT_TYPES = {"posts", "reels", "comments", "details", "mentions"}
RESERVED_PATHS = {"explore", "accounts", "about", "developer", "legal", "direct", "stories", "p", "reel", "reels", "tv"}


# --------------------------------------------------------------------------- logging

def log(severity: str, message: str, **fields: Any) -> None:
    """One JSON line per event, so Cloud Logging parses severity and fields."""
    print(json.dumps({"severity": severity, "message": message, **fields}, default=str), flush=True)


# --------------------------------------------------------------------------- input

def load_input() -> dict:
    if os.environ.get("JOB_INPUT"):
        return json.loads(os.environ["JOB_INPUT"])
    uri = os.environ.get("JOB_INPUT_URI") or (sys.argv[1] if len(sys.argv) > 1 else None)
    if not uri:
        sys.exit("No input: set JOB_INPUT, JOB_INPUT_URI or pass a path")
    if uri.startswith("gs://"):
        from google.cloud import storage

        bucket, _, name = uri[5:].partition("/")
        return json.loads(storage.Client().bucket(bucket).blob(name).download_as_text())
    return json.loads(Path(uri).read_text())


def parse_since(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    m = re.fullmatch(r"\s*(\d+)\s*(day|days|week|weeks|month|months)\s*", value)
    now = dt.datetime.now(dt.timezone.utc)
    if m:
        n, unit = int(m.group(1)), m.group(2)
        days = n * (7 if unit.startswith("week") else 30 if unit.startswith("month") else 1)
        return now - dt.timedelta(days=days)
    parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt.timezone.utc)


def classify(raw: str) -> tuple[str, str]:
    """Return (kind, key): kind in profile|post|hashtag|place."""
    raw = raw.strip()
    if raw.startswith("#"):
        return "hashtag", raw[1:].lower()
    if "instagram.com" not in raw:
        return "profile", raw.lstrip("@").strip("/").lower()
    parts = [p for p in urlparse(raw if "://" in raw else "https://" + raw).path.split("/") if p]
    if not parts:
        raise ValueError(f"Unrecognised Instagram URL: {raw}")
    if parts[0] in {"p", "reel", "reels", "tv"} and len(parts) > 1:
        return "post", parts[1]
    if len(parts) > 2 and parts[1] in {"p", "reel", "tv"}:  # /username/p/CODE/
        return "post", parts[2]
    if parts[:2] == ["explore", "tags"] and len(parts) > 2:
        return "hashtag", parts[2].lower()
    if parts[:2] == ["explore", "locations"] and len(parts) > 2:
        return "place", parts[2]
    if parts[0] not in RESERVED_PATHS:
        return "profile", parts[0].lower()
    raise ValueError(f"Unrecognised Instagram URL: {raw}")


def canonical_url(kind: str, key: str) -> str:
    return {
        "profile": f"https://www.instagram.com/{key}/",
        "post": f"https://www.instagram.com/p/{key}/",
        "hashtag": f"https://www.instagram.com/explore/tags/{key}/",
        "place": f"https://www.instagram.com/explore/locations/{key}/",
    }[kind]


# --------------------------------------------------------------------------- mapping to Apify item shapes

def iso(ts: dt.datetime | None) -> str | None:
    if ts is None:
        return None
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=dt.timezone.utc)
    return ts.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def safe(fn, default=None):
    """Some fields cost an extra request or need login; a missing field must not lose the item."""
    try:
        return fn()
    except (InstaloaderException, KeyError, TypeError, AttributeError):
        return default


TYPE_NAMES = {"GraphImage": "Image", "GraphVideo": "Video", "GraphSidecar": "Sidecar"}


def post_item(p: Post) -> dict:
    sidecar = list(safe(p.get_sidecar_nodes, [])) if p.typename == "GraphSidecar" else []
    location = safe(lambda: p.location)
    return {
        "id": str(p.mediaid),
        "type": TYPE_NAMES.get(p.typename, p.typename),
        "shortCode": p.shortcode,
        "caption": p.caption or "",
        "hashtags": p.caption_hashtags,
        "mentions": p.caption_mentions,
        "url": f"https://www.instagram.com/p/{p.shortcode}/",
        "commentsCount": safe(lambda: p.comments),
        "displayUrl": p.url,
        "images": [n.display_url for n in sidecar],
        "childPosts": [
            {"type": "Video" if n.is_video else "Image", "displayUrl": n.display_url, "videoUrl": n.video_url}
            for n in sidecar
        ],
        "videoUrl": safe(lambda: p.video_url) if p.is_video else None,
        "videoViewCount": safe(lambda: p.video_view_count) if p.is_video else None,
        "videoPlayCount": safe(lambda: p.video_play_count) if p.is_video else None,
        "videoDuration": safe(lambda: p.video_duration) if p.is_video else None,
        "alt": safe(lambda: p.accessibility_caption),
        "likesCount": safe(lambda: p.likes),
        "timestamp": iso(p.date_utc),
        "ownerUsername": safe(lambda: p.owner_username),
        "ownerId": str(safe(lambda: p.owner_id, "")),
        "productType": p._node.get("product_type"),  # "clips" = reel, "feed", "igtv"
        "isPinned": safe(lambda: p.is_pinned, False),
        "isSponsored": safe(lambda: p.is_sponsored, False),
        "sponsors": [s.username for s in safe(lambda: p.sponsor_users, [])],
        "taggedUsers": [{"username": u} for u in safe(lambda: p.tagged_users, [])],
        "locationName": location.name if location else None,
        "locationId": str(location.id) if location else None,
    }


def comment_item(c, post_url: str, replies_limit: int) -> dict:
    replies = [
        {
            "id": str(a.id),
            "text": a.text,
            "ownerUsername": safe(lambda: a.owner.username),
            "timestamp": iso(a.created_at_utc),
            "likesCount": a.likes_count,
        }
        for a in islice(safe(lambda: c.answers, []), replies_limit)
    ]
    return {
        "id": str(c.id),
        "postUrl": post_url,
        "text": c.text,
        "ownerUsername": safe(lambda: c.owner.username),
        "ownerProfilePicUrl": safe(lambda: c.owner._node.get("profile_pic_url_hd")),  # no extra request per commenter
        "timestamp": iso(c.created_at_utc),
        "likesCount": c.likes_count,
        "repliesCount": len(replies),
        "replies": replies,
    }


def profile_item(pr: Profile, latest: int = 12) -> dict:
    private = safe(lambda: pr.is_private, False)
    return {
        "id": str(pr.userid),
        "username": pr.username,
        "url": f"https://www.instagram.com/{pr.username}/",
        "fullName": safe(lambda: pr.full_name),
        "biography": safe(lambda: pr.biography),
        "externalUrl": safe(lambda: pr.external_url),  # Instagram serves this only when logged in
        "followersCount": safe(lambda: pr.followers),
        "followsCount": safe(lambda: pr.followees),
        "postsCount": safe(lambda: pr.mediacount),
        "igtvVideoCount": safe(lambda: pr.igtvcount),
        "hasHighlights": safe(lambda: pr.has_highlight_reels),
        "isBusinessAccount": safe(lambda: pr.is_business_account),
        "businessCategoryName": safe(lambda: pr.business_category_name),
        "private": private,
        "verified": safe(lambda: pr.is_verified),
        "profilePicUrl": safe(lambda: pr.profile_pic_url),
        "latestPosts": [] if private else [post_item(p) for p in islice(safe(pr.get_posts, []), latest)],
    }


def hashtag_item(h: Hashtag, top: int) -> dict:
    return {
        "id": str(safe(lambda: h.hashtagid, "")),
        "name": h.name,
        "url": canonical_url("hashtag", h.name),
        "postsCount": safe(lambda: h.mediacount),
        "profilePicUrl": safe(lambda: h.profile_pic_url),
        "topPosts": [post_item(p) for p in islice(safe(h.get_top_posts, []), top)],
    }


# --------------------------------------------------------------------------- scraping

class Scraper:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.limit = int(cfg.get("resultsLimit", 50))
        self.since = parse_since(cfg.get("onlyPostsNewerThan"))
        self.L = self._new_loader()
        self.logged_in = self._login()

    @staticmethod
    def _new_loader() -> Instaloader:
        return Instaloader(
            quiet=True,
            download_pictures=False,
            download_videos=False,
            download_video_thumbnails=False,
            save_metadata=False,
            max_connection_attempts=3,
            request_timeout=60,
        )

    def _login(self) -> bool:
        """Log in with the browser's `sessionid` cookie (INSTA_SESSION_ID), e.g. "6731...%3AAbC...%3A12%3A..."."""
        sid = os.environ.get("INSTA_SESSION_ID", "").strip().strip("\"'")
        if not sid:
            log("INFO", "INSTA_SESSION_ID not set; running logged out")
            return False
        user_id = unquote(sid).split(":", 1)[0]
        # instaloader needs a csrftoken cookie; GET requests only require header == cookie.
        self.L.load_session("", {"sessionid": sid, "ds_user_id": user_id, "csrftoken": secrets.token_hex(16)})
        who = self.L.test_login()
        if who:
            self.L.context.username = who  # marks the context as logged in
            log("INFO", "Logged in with INSTA_SESSION_ID", username=who)
            return True
        log("WARNING", "INSTA_SESSION_ID is expired or was rejected; running logged out")
        self.L = self._new_loader()
        return False

    def get_profile(self, username: str) -> Profile:
        # instaloader resolves usernames through the logged-out profile page, even with a session.
        # If Instagram throttles that page it raises AbortDownloadException ("redirected to login"),
        # which stops the task: every other profile lookup from this IP would fail the same way.
        return Profile.from_username(self.L.context, username)

    # -- target expansion

    def search_targets(self) -> list[tuple[str, str]]:
        term = self.cfg.get("search")
        if not term:
            return []
        kind = self.cfg.get("searchType", "user")
        n = int(self.cfg.get("searchLimit", 5))
        res = TopSearchResults(self.L.context, term)
        if kind == "hashtag":
            return [("hashtag", h.name) for h in islice(res.get_hashtags(), n)]
        if kind == "place":
            return [("place", str(loc.id)) for loc in islice(res.get_locations(), n)]
        return [("profile", p.username) for p in islice(res.get_profiles(), n)]

    # -- post streams with date cut-off

    def _filtered(self, posts: Iterable[Post], chronological: bool) -> Iterator[Post]:
        scanned = 0
        for p in posts:
            scanned += 1
            if self.since and p.date_utc.replace(tzinfo=dt.timezone.utc) < self.since:
                if chronological and not safe(lambda: p.is_pinned, False):
                    return  # profile feeds are newest-first; pinned posts can be older
                if scanned > self.limit * 5:
                    return  # unordered feeds (hashtag/place): stop scanning eventually
                continue
            yield p

    def posts_for(self, kind: str, key: str, reels: bool = False) -> Iterator[Post]:
        if kind == "post":
            yield Post.from_shortcode(self.L.context, key)
            return
        if kind == "profile":
            pr = self.get_profile(key)
            if pr.is_private:
                raise PrivateProfileNotFollowedException(f"{key} is private")
            stream = pr.get_reels() if reels else pr.get_posts()
            yield from islice(self._filtered(stream, chronological=True), self.limit)
            return
        if kind == "hashtag":
            stream = Hashtag.from_name(self.L.context, key).get_posts_resumable()
        elif kind == "place":
            stream = self.L.get_location_posts(key)
        else:
            raise ValueError(kind)
        yield from islice(self._filtered(stream, chronological=False), self.limit)

    def scrape(self, kind: str, key: str) -> Iterator[dict]:
        rtype = self.cfg.get("resultsType", "posts")
        if rtype == "details":
            if kind == "profile":
                yield profile_item(self.get_profile(key))
            elif kind == "hashtag":
                yield hashtag_item(Hashtag.from_name(self.L.context, key), top=min(self.limit, 9))
            elif kind == "post":
                yield post_item(Post.from_shortcode(self.L.context, key))
            else:
                raise ValueError("details is not supported for places; use resultsType=posts")
        elif rtype in {"posts", "reels"}:
            for p in self.posts_for(kind, key, reels=rtype == "reels"):
                yield post_item(p)
        elif rtype == "mentions":
            if kind != "profile":
                raise ValueError("mentions needs a profile")
            pr = self.get_profile(key)
            yield from (post_item(p) for p in islice(self._filtered(pr.get_tagged_posts(), True), self.limit))
        elif rtype == "comments":
            if kind != "post":
                raise ValueError("comments needs post or reel URLs")
            post = Post.from_shortcode(self.L.context, key)
            url = canonical_url("post", key)
            replies = int(self.cfg.get("repliesLimit", 20))
            for c in islice(post.get_comments(), self.limit):
                yield comment_item(c, url, replies)
        else:
            raise ValueError(f"resultsType must be one of {sorted(RESULT_TYPES)}")


def error_item(url: str, exc: Exception) -> dict:
    code = {
        ProfileNotExistsException: "not_found",
        QueryReturnedNotFoundException: "not_found",
        PrivateProfileNotFollowedException: "private",
        LoginRequiredException: "login_required",
        TooManyRequestsException: "rate_limited",
        AbortDownloadException: "blocked",
    }.get(type(exc), "error")
    return {"url": url, "error": code, "errorDescription": str(exc)[:500]}


# --------------------------------------------------------------------------- sinks

BQ_SCHEMA = [
    ("run_id", "STRING"),
    ("task_index", "INT64"),
    ("collected_at", "TIMESTAMP"),
    ("results_type", "STRING"),
    ("input_url", "STRING"),
    ("entity_id", "STRING"),
    ("owner_username", "STRING"),
    ("item_timestamp", "TIMESTAMP"),
    ("is_error", "BOOL"),
    ("data", "JSON"),
]


def to_row(item: dict, ctx: dict) -> dict:
    return {
        **ctx,
        "input_url": item.get("inputUrl"),
        "entity_id": item.get("id") or item.get("url"),
        "owner_username": item.get("ownerUsername") or item.get("username"),
        "item_timestamp": item.get("timestamp"),
        "is_error": "error" in item,
        "data": item,
    }


def write_bigquery(table_id: str, rows: list[dict]) -> None:
    from google.cloud import bigquery

    client = bigquery.Client()
    schema = [bigquery.SchemaField(n, t) for n, t in BQ_SCHEMA]
    table = bigquery.Table(table_id, schema=schema)
    table.time_partitioning = bigquery.TimePartitioning(field="collected_at")
    table.clustering_fields = ["results_type", "owner_username"]
    client.create_table(table, exists_ok=True)
    job = client.load_table_from_json(
        rows,
        table_id,
        job_config=bigquery.LoadJobConfig(schema=schema, write_disposition="WRITE_APPEND"),
    )
    job.result()
    log("INFO", "Loaded into BigQuery", table=table_id, rows=len(rows))


def write_gcs(bucket: str, name: str, path: Path) -> None:
    from google.cloud import storage

    storage.Client().bucket(bucket).blob(name).upload_from_filename(str(path), content_type="application/x-ndjson")
    log("INFO", "Uploaded", uri=f"gs://{bucket}/{name}")


# --------------------------------------------------------------------------- main

def main() -> int:
    cfg = load_input()
    if cfg.get("resultsType", "posts") not in RESULT_TYPES:
        sys.exit(f"resultsType must be one of {sorted(RESULT_TYPES)}")

    task_index = int(os.environ.get("CLOUD_RUN_TASK_INDEX", 0))
    task_count = int(os.environ.get("CLOUD_RUN_TASK_COUNT", 1))
    # All tasks of one execution share CLOUD_RUN_EXECUTION, so their files land in one folder.
    run_id = os.environ.get("RUN_ID") or os.environ.get("CLOUD_RUN_EXECUTION") or uuid.uuid4().hex[:12]

    scraper = Scraper(cfg)

    targets: list[tuple[str, str, str]] = []
    errors: list[dict] = []
    for raw in cfg.get("directUrls", []):
        try:
            kind, key = classify(raw)
            targets.append((kind, key, raw))
        except ValueError as exc:
            errors.append(error_item(raw, exc))
    try:
        for kind, key in scraper.search_targets():
            targets.append((kind, key, canonical_url(kind, key)))
    except (InstaloaderException, AbortDownloadException) as exc:
        errors.append(error_item(f"search:{cfg.get('search')}", exc))
        log("ERROR", "Search failed", search=cfg.get("search"), error=str(exc)[:300])

    # Deduplicate, keep order, then take this task's share.
    seen, unique = set(), []
    for t in targets:
        if t[:2] not in seen:
            seen.add(t[:2])
            unique.append(t)
    mine = unique[task_index::task_count]
    if task_index != 0:
        errors = []  # input errors are reported once, by task 0
    log("INFO", "Start", run_id=run_id, task=task_index, of=task_count, targets=len(mine),
        results_type=cfg.get("resultsType", "posts"), logged_in=scraper.logged_in)

    items: list[dict] = list(errors)
    for kind, key, raw in mine:
        n = 0
        try:
            for item in scraper.scrape(kind, key):
                item["inputUrl"] = raw
                if cfg.get("addParentData"):
                    item["parentData"] = {"type": kind, "key": key, "url": canonical_url(kind, key)}
                items.append(item)
                n += 1
            log("INFO", "Target done", target=raw, items=n)
        except (TooManyRequestsException, AbortDownloadException) as exc:
            items.append(error_item(raw, exc))
            log("ERROR", "Rate limited or redirected to login; stopping this task", target=raw, error=str(exc)[:200])
            break
        except (InstaloaderException, ValueError) as exc:
            hint = "" if scraper.logged_in else " (Instagram may require login for this)"
            items.append(error_item(raw, exc))
            log("WARNING", f"Target failed{hint}", target=raw, items=n, error=str(exc)[:300])

    collected_at = iso(dt.datetime.now(dt.timezone.utc))
    out_dir = Path(os.environ.get("OUT_DIR", "out")) / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"task-{task_index:04d}.jsonl"
    with out_file.open("w") as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=False, default=str) + "\n")

    ok = sum(1 for i in items if "error" not in i)
    log("INFO", "Finished", run_id=run_id, task=task_index, items=ok, errors=len(items) - ok, file=str(out_file))

    if os.environ.get("OUTPUT_BUCKET"):
        write_gcs(os.environ["OUTPUT_BUCKET"], f"instagram/{run_id}/{out_file.name}", out_file)
    if os.environ.get("BQ_TABLE") and items:
        ctx = {"run_id": run_id, "task_index": task_index, "collected_at": collected_at,
               "results_type": cfg.get("resultsType", "posts")}
        write_bigquery(os.environ["BQ_TABLE"], [to_row(i, ctx) for i in items])

    # Fail the task only when it produced nothing at all, so Cloud Run's retry makes sense.
    return 1 if mine and ok == 0 else 0


if __name__ == "__main__":
    sys.exit(main())
