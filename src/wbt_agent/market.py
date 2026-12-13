"""Read-only index over the graph3 tables (data/graph/kg/{nodes,edges}/*.csv).

kg_graph.json, which the graph page and kg.py read, keeps 1,054 of the 4,416 posts. A creator's normal
level (the median views of their own posts) needs all of them, so this module reads the CSV tables.

Cleaning on read:
- platform names are lower case ("YouTube" and "youtube" are one platform);
- a campaign period is "exact" only when it has a month or a day and is not the award edition's year
  (the MMB26 awards give "2026" or 1 Jan – 31 Dec, which says when the jury met, not when posts ran).

Nothing here calls a model or the network.
"""
from __future__ import annotations

import csv
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

from wbt_agent import config

SOCIAL = {"instagram", "tiktok", "youtube", "facebook"}
MIN_BASELINE = 5  # fewer posts than this and a creator has no normal level to compare with
BASELINE_DAYS = 730  # posts further than this from the one measured are another era of the channel


def _int(v: str | None) -> int | None:
    try:
        return int(float(v)) if v not in (None, "") else None
    except ValueError:
        return None


def _float(v: str | None) -> float | None:
    try:
        return float(v) if v not in (None, "") else None
    except ValueError:
        return None


def _date(v: str | None) -> date | None:
    try:
        return date.fromisoformat((v or "")[:10]) if v and len(v) >= 10 else None
    except ValueError:
        return None


def platform(p: str | None) -> str:
    return (p or "").strip().lower()


def median(xs: Iterable[float]) -> float | None:
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


@dataclass
class Post:
    id: str
    platform: str
    creator: str | None
    url: str | None
    published: date | None
    format: str | None
    paid: bool
    views: int | None
    likes: int | None
    comments: int | None
    engagement_rate: float | None
    duration_s: int | None
    checked_at: date | None

    def age_days(self) -> int | None:
        if self.published and self.checked_at:
            return (self.checked_at - self.published).days
        return None

    @property
    def format_class(self) -> str:
        """Formats that are compared with each other: a Short is not measured against a long video."""
        f = (self.format or "").lower()
        if self.platform == "youtube":
            return "short" if f == "short" or (self.duration_s is not None and self.duration_s <= 60) else "long"
        if self.platform == "instagram":
            return "reel" if f == "clips" else "static"
        if self.platform == "tiktok":
            return "static" if f in ("slideshow", "photo") else "video"
        return f or "other"


@dataclass
class Market:
    posts: dict[str, Post] = field(default_factory=dict)
    by_creator: dict[tuple[str, str], list[str]] = field(default_factory=lambda: defaultdict(list))
    campaign_posts: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    campaigns: dict[str, dict[str, str]] = field(default_factory=dict)
    represented: dict[str, list[dict[str, Any]]] = field(default_factory=lambda: defaultdict(list))
    signed: dict[str, list[dict[str, Any]]] = field(default_factory=lambda: defaultdict(list))
    talents: dict[str, dict[str, str]] = field(default_factory=dict)
    promotes: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))  # post -> brands
    participants: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))  # campaign -> talents
    agencies: dict[str, dict[str, str]] = field(default_factory=dict)

    # ── creators ────────────────────────────────────────────────────────────

    def creator_posts(self, creator: str, plat: str, *, organic_only: bool = True, exclude: Iterable[str] = ()) -> list[Post]:
        skip = set(exclude)
        out = []
        for pid in self.by_creator.get((creator, platform(plat)), []):
            p = self.posts[pid]
            if pid in skip or p.views is None or (organic_only and p.paid):
                continue
            out.append(p)
        return out

    def creator_baseline(self, creator: str, plat: str, *, exclude: Iterable[str] = (), metric: str = "views",
                         format_class: str | None = None, near: date | None = None) -> dict[str, Any]:
        """The creator's normal level on a platform: median of their unpaid posts outside `exclude`.

        Pass every post of the campaign in `exclude`, not only the one being measured, or a campaign is
        compared with itself. With `format_class`, only posts of that format count when there are at least
        MIN_BASELINE of them; otherwise all formats, and `same_format` says so. With `near`, only posts within
        BASELINE_DAYS of that date count: a 2019 ad says nothing about what is normal in 2026.
        """
        posts = self.creator_posts(creator, plat, exclude=exclude)
        if near:
            posts = [p for p in posts if p.published and abs((p.published - near).days) <= BASELINE_DAYS]
        same = [p for p in posts if format_class and p.format_class == format_class]
        use, same_format = (same, True) if len(same) >= MIN_BASELINE else (posts, not format_class)

        def val(p: Post):
            return p.engagement_rate if metric == "engagement_rate" else p.views

        vals = [v for p in use if (v := val(p)) is not None]
        return {"median": median(vals), "n": len(vals), "same_format": same_format, "enough": len(vals) >= MIN_BASELINE}

    def creator_range(self, creator: str, plat: str) -> dict[str, Any]:
        vals = sorted(p.views for p in self.creator_posts(creator, plat) if p.views is not None)
        if not vals:
            return {"n": 0}
        q = statistics.quantiles(vals, n=4) if len(vals) >= 4 else [vals[0], median(vals), vals[-1]]
        return {"n": len(vals), "p25": q[0], "median": median(vals), "p75": q[-1]}

    # ── campaigns ──────────────────────────────────────────────────────────

    def campaign_id(self, key_or_id: str) -> str | None:
        if key_or_id in self.campaigns:
            return key_or_id
        return next((cid for cid, c in self.campaigns.items() if c.get("campaign_key") == key_or_id), None)

    def period(self, campaign_id: str) -> dict[str, Any]:
        """When the campaign ran, and whether that is exact enough to match posts by date."""
        c = self.campaigns.get(campaign_id) or {}
        start, end, basis = c.get("start_date") or "", c.get("end_date") or "", (c.get("year_basis") or "").strip()
        has_month = len(start) >= 7 and len(end) >= 7
        full_year = start.endswith("-01-01") and end.endswith("-12-31")
        exact = has_month and not full_year and basis == "period"
        why = None
        if not exact:
            why = ("perioada lipsește" if not start else
                   "doar anul ediției de premii" if "award" in basis or full_year or len(start) == 4 else
                   "doar o limită superioară" if "upper bound" in basis else "perioadă fără lună")
        return {"start": start or None, "end": end or None, "basis": basis or None, "exact": exact, "why_not_exact": why}

    def posts_of_campaign(self, campaign_id: str) -> list[Post]:
        return [self.posts[p] for p in self.campaign_posts.get(campaign_id, []) if p in self.posts]

    def inferred_posts(self, campaign_id: str, brand_ids: Iterable[str]) -> list[Post]:
        """Posts not linked to the campaign but likely part of it: a participant's post that promotes the brand,
        published inside the campaign period. Only when that period is exact; never for award-year periods."""
        per = self.period(campaign_id)
        if not per["exact"]:
            return []
        start, end = _date(_full(per["start"], False)), _date(_full(per["end"], True))
        brands, confirmed, out = set(brand_ids), set(self.campaign_posts.get(campaign_id, [])), []
        for t in self.participants.get(campaign_id, set()):
            for (creator, _), pids in self.by_creator.items():
                if creator != t:
                    continue
                for pid in pids:
                    p = self.posts[pid]
                    if pid not in confirmed and p.published and start and end and start <= p.published <= end and self.promotes.get(pid, set()) & brands:
                        out.append(p)
        return out

    # ── rosters ────────────────────────────────────────────────────────────

    def agency_status(self, talent_id: str) -> dict[str, Any]:
        """Who represents a talent according to the graph: current agencies, past ones, labels."""
        reps = self.represented.get(talent_id, [])
        current = [r for r in reps if r["recency"] != "past"]
        past = [r for r in reps if r["recency"] == "past"]
        return {
            "current": [r["agency"] for r in current],
            "past": [r["agency"] for r in past],
            "low_confidence": [r["agency"] for r in current if r["confidence"] == "low"],
            "labels": [s["company"] for s in self.signed.get(talent_id, [])],
        }

    def roster(self, agency_id: str, *, include_low: bool = True) -> list[str]:
        return sorted(t for t, reps in self.represented.items()
                      for r in reps if r["agency"] == agency_id and r["recency"] != "past" and (include_low or r["confidence"] != "low"))


def _full(d: str | None, end: bool) -> str | None:
    """2026-06 -> 2026-06-01 (start) or 2026-06-30 (end)."""
    if not d or len(d) < 7:
        return None
    if len(d) >= 10:
        return d[:10]
    y, mo = int(d[:4]), int(d[5:7])
    if not end:
        return f"{y:04d}-{mo:02d}-01"
    import calendar

    return f"{y:04d}-{mo:02d}-{calendar.monthrange(y, mo)[1]:02d}"


def _rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load(kg_dir: Path | None = None) -> Market:
    d = Path(kg_dir or config.MARKET_DIR)
    m = Market()
    for r in _rows(d / "nodes/content.csv"):
        pid = r.get("entity_id") or r.get("content_id")
        p = Post(
            id=pid, platform=platform(r.get("platform")), creator=r.get("creator_id") or None, url=r.get("url") or None,
            published=_date(r.get("publication_date")), format=r.get("format") or None, paid=(r.get("paid_flag") or "").lower() == "true",
            views=_int(r.get("views")), likes=_int(r.get("likes")), comments=_int(r.get("comments")),
            engagement_rate=_float(r.get("engagement_rate")), duration_s=_int(r.get("duration_s")), checked_at=_date(r.get("metrics_checked_at")),
        )
        m.posts[pid] = p
        if p.creator and p.platform in SOCIAL:
            m.by_creator[(p.creator, p.platform)].append(pid)
    for r in _rows(d / "nodes/campaign.csv"):
        m.campaigns[r["entity_id"]] = r
    for r in _rows(d / "edges/part_of_campaign__content__campaign.csv"):
        m.campaign_posts[r["object_id"]].append(r["subject_id"])
    for r in _rows(d / "edges/represented_by__talent__agency.csv"):
        m.represented[r["subject_id"]].append({"agency": r["object_id"], "recency": r.get("recency") or "", "confidence": r.get("confidence") or "",
                                               "evidence": r.get("evidence_types") or "", "valid_to": r.get("valid_to") or None})
    for r in _rows(d / "edges/signed_to__talent__company.csv"):
        m.signed[r["subject_id"]].append({"company": r["object_id"], "recency": r.get("recency") or ""})
    for r in _rows(d / "edges/promotes__content__brand.csv"):
        m.promotes[r["subject_id"]].add(r["object_id"])
    for r in _rows(d / "edges/participated_in__talent__campaign.csv"):
        m.participants[r["object_id"]].add(r["subject_id"])
    for r in _rows(d / "nodes/talent.csv"):
        m.talents[r["entity_id"]] = r
    for r in _rows(d / "nodes/agency.csv"):
        m.agencies[r["entity_id"]] = r
    return m


@lru_cache(maxsize=1)
def get_market() -> Market:
    return load()
