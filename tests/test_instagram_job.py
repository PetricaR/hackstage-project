"""Instagram Cloud Run job: what is saved when Meta's limit, a bad token or a bad handle interrupts it."""
from __future__ import annotations

import importlib.util
from datetime import datetime, timezone
from pathlib import Path

from services import instagram_discovery as ig

_spec = importlib.util.spec_from_file_location("ig_job", Path(__file__).parents[1] / "pipelines/scrapers/instagram_api/main.py")
job = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(job)


def profile(h):
    return {"handle": h, "ig_id": "1", "name": h, "biography": None, "website": None, "followers": 10, "following": 1, "posts_total": 1,
            "posts": [{"id": "p", "url": "u", "type": "FEED", "published": "2026-12-07T15:06:41+0000", "caption": "", "likes": None, "comments": 0, "views": None}]}


class Client:
    def __init__(self, script):
        self.script = script  # handle -> list of answers

    def clock(self):
        return datetime(2026, 12, 13, tzinfo=timezone.utc)

    def profile(self, h):
        a = self.script.get(h, [profile(h)]).pop(0)
        if isinstance(a, Exception):
            raise a
        return a


class Store:
    def __init__(self, todo):
        self.todo, self.tables = todo, {"ig_profiles": [], "ig_posts": []}

    def due(self, days):
        return self.todo

    def append(self, table, rows):
        self.tables[table] += rows


def go(script, todo, **kw):
    store, naps = Store(todo), []
    code = job.run(Client(script), store, 7, 30, kw.get("hours", 10), sleep=naps.append, clock=lambda: sum(naps))
    return code, store.tables, naps


def test_limit_waits_then_reads_the_same_handle():
    code, t, naps = go({"b": [ig.RateLimited(), profile("b")]}, ["a", "b", "c"])
    assert code == 0 and naps == [1800]
    assert [r["handle"] for r in t["ig_profiles"]] == ["a", "b", "c"] and len(t["ig_posts"]) == 3


def test_out_of_time_keeps_what_was_read():
    code, t, naps = go({"b": [ig.RateLimited()]}, ["a", "b"], hours=0.1)
    assert code == 0 and naps == [] and [r["handle"] for r in t["ig_profiles"]] == ["a"]


def test_expired_token_saves_then_fails():
    code, t, _ = go({"b": [ig.TokenExpired("x")]}, ["a", "b", "c"])
    assert code == 1 and [r["handle"] for r in t["ig_profiles"]] == ["a"]


def test_unreadable_is_recorded_and_errors_are_not():
    code, t, _ = go({"a": [None], "b": [ig.InstagramError("x")]}, ["a", "b", "c"])
    assert code == 0 and [(r["handle"], r["status"]) for r in t["ig_profiles"]] == [("a", "unreadable"), ("c", "ok")]


def test_stops_after_ten_errors_in_a_row():
    todo = [f"h{i}" for i in range(12)]
    code, t, _ = go({h: [ig.InstagramError("x")] for h in todo}, todo)
    assert code == 1 and t["ig_profiles"] == []


def test_rows_match_the_table_schema():
    row, posts = job.to_rows("a", profile("a"), "2026-12-13T00:00:00+00:00")
    assert set(row) == {c[0] for c in job.SCHEMAS["ig_profiles"]} and set(posts[0]) == {c[0] for c in job.SCHEMAS["ig_posts"]}
    assert posts[0]["published"] == "2026-12-07T15:06:41+00:00"
