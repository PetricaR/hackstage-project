#!/usr/bin/env python3
"""Build talent_knowledge_graph_v3 offline, following docs/talent_knowledge_graph_model.md.

Reads (never writes) the collected data:
  data_talents/graph/*.csv                 entities, relations (one row per evidence), accounts, unresolved
  data_talents/sources/campaigns/*.csv     campaign briefs, brand categories
  data_talents/work/talents/<slug>/        posts + profiles per talent (YouTube, Instagram, TikTok)
  data_talents/collected/*.csv             profile checks, TikTok post details, WBT Instagram claims
  data_talents/sources/evidence/*.csv      brand collaboration evidence, TikTok post links
  data_campaigns/campaigns.csv + <id>/data deep-dive per campaign: people, songs, events, content, awards, deals
  graph/data/wbt/kg_seed/brand_category.csv, graph/data/wbt/*.csv, graph/data/wbt/kg_bq/kg_graph.json (follows, pics)

Writes:
  graph3/data/kg/nodes/<type>.csv, graph3/data/kg/edges/<PRED>__<from>__<to>.csv  one table per node type / edge pattern
  graph3/data/kg/kg3_evidence.csv, kg3_data_gaps.csv, kg3_sources.csv           provenance and to-do list
  graph3/data/kg/create_property_graph.sql                                      BigQuery DDL for the tables above
  graph3/data/wbt/kg_bq/kg_graph.json + index.html                              the page

    python3 graph3/scripts/build_kg3.py              # build everything
    python3 graph3/scripts/build_kg3.py --render-only  # rebuild index.html from the saved JSON
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

UTC = timezone.utc
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]  # graph3/
PROJECT = ROOT.parent
TALENTS = PROJECT / "data_talents"
CAMPAIGNS = PROJECT / "data_campaigns"
GRAPH1 = PROJECT / "graph"
KG_DIR = ROOT / "data" / "kg"
OUT_DIR = ROOT / "data" / "wbt" / "kg_bq"
TEMPLATE = Path(__file__).with_name("kg3_template.html")
GRAPH = "talent_knowledge_graph_v3"
TODAY = date(2026, 12, 12)  # collection date of the inputs; keeps rebuilds reproducible

csv.field_size_limit(sys.maxsize)


# ------------------------------------------------------------------------------------------------ helpers

def log(msg: str) -> None:
    print(f"[kg3] {msg}", file=sys.stderr, flush=True)


def read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


NULLS = {"", "unknown", "none", "n/a", "na", "not stated", "—", "-", "null", "none known", "none established"}


def clean(v: Any) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return None if s.lower() in NULLS else s


def num(v: Any) -> float | None:
    s = clean(v)
    if s is None:
        return None
    s = s.replace(",", "").replace(" ", "")
    try:
        return float(s)
    except ValueError:
        return None


def intn(v: Any) -> int | None:
    x = num(v)
    return None if x is None else int(round(x))


def truthy(v: Any) -> bool | None:
    s = clean(v)
    if s is None:
        return None
    return s.lower() in {"true", "yes", "1", "y"}


def slug(s: str) -> str:
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def norm(s: str) -> str:
    return slug(s).replace("-", "")


def handle_norm(h: str | None) -> str | None:
    h = clean(h)
    if not h:
        return None
    h = re.sub(r"^https?://[^/]+/", "", h).strip("/")
    return h.lstrip("@").lower() or None


def split(v: Any, seps: str = "|;") -> list[str]:
    s = clean(v)
    if not s:
        return []
    return [x.strip() for x in re.split("[" + re.escape(seps) + "]", s) if clean(x)]


# ---------------------------------------------------------------------------------------- dates / periods

DATE_RE = re.compile(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?")


def parse_period(v: Any) -> tuple[str | None, str | None]:
    """Turn a free-text period into (from, to) partial ISO dates: '2026-05', '<= 2019-11-15', 'summer 2026'."""
    s = clean(v)
    if not s:
        return None, None
    s = s.replace("T", " ")
    m = re.search(r"<=\s*(\d{4}(?:-\d{2}){0,2})", s)
    if m:
        return None, m.group(1)
    found = re.findall(r"\b(\d{4}(?:-\d{2}){0,2})\b", s)
    found = [x for x in found if 1990 <= int(x[:4]) <= 2030]
    if not found:
        return None, None
    return min(found), max(found)


def lo(d: str | None) -> date | None:
    if not d:
        return None
    m = DATE_RE.match(d)
    if not m:
        return None
    y, mo, dd = int(m.group(1)), int(m.group(2) or 1), int(m.group(3) or 1)
    try:
        return date(y, mo, dd)
    except ValueError:
        return None


def hi(d: str | None) -> date | None:
    if not d:
        return None
    m = DATE_RE.match(d)
    if not m:
        return None
    y = int(m.group(1))
    if not m.group(2):
        return date(y, 12, 31)
    mo = int(m.group(2))
    if not m.group(3):
        nxt = date(y + (mo == 12), mo % 12 + 1, 1)
        return nxt - timedelta(days=1)
    try:
        return date(y, mo, int(m.group(3)))
    except ValueError:
        return None


def precision(d: str | None) -> str | None:
    if not d:
        return None
    return {4: "year", 7: "month"}.get(len(d), "day")


def iso(d: date | None) -> str | None:
    return d.isoformat() if d else None


# --------------------------------------------------------------------------------------- evidence → trust

def confidence_of(level: str | None, etype: str | None = None) -> str:
    """One scale for every source: high | medium | low (Q10)."""
    s = (level or "").lower()
    t = (etype or "").lower()
    if s in {"confirmed", "fact", "fact-label-site", "credited", "l3", "l4", "platform"} or s.startswith(("l3", "l4")):
        return "high"
    if t in {"official_rules", "platform_paid_flag", "award_credit"}:
        return "high"
    if s in {"corroborated", "source", "social-corroboration", "l2-content-mention"} or s.startswith("l1"):
        return "medium"
    return "low"


CONF_RANK = {"high": 3, "medium": 2, "low": 1}


# ------------------------------------------------------------------------------------------------- model

class KG:
    def __init__(self) -> None:
        self.nodes: dict[str, dict] = {}
        self.facts: dict[tuple[str, str, str], dict] = {}

    # nodes ---------------------------------------------------------------------------------------
    def node(self, nid: str, ntype: str, name: str | None = None, override: bool = False, **props: Any) -> dict:
        n = self.nodes.get(nid)
        if n is None:
            n = self.nodes[nid] = {"id": nid, "type": ntype, "name": name or nid.split(":", 1)[-1], "p": {}}
        elif name and (override or n["name"] == nid.split(":", 1)[-1]):
            n["name"] = name
        for k, v in props.items():
            if v is None or v == [] or v == "":
                continue
            if override or n["p"].get(k) in (None, [], ""):
                n["p"][k] = v
        return n

    def has(self, nid: str | None) -> bool:
        return bool(nid) and nid in self.nodes

    # facts ---------------------------------------------------------------------------------------
    def fact(self, s: str, pred: str, o: str, ev: dict | None = None, **props: Any) -> dict | None:
        if not s or not o or s == o:
            return None
        k = (s, pred, o)
        f = self.facts.get(k)
        if f is None:
            f = self.facts[k] = {"s": s, "pred": pred, "o": o, "p": {}, "ev": []}
        for kk, v in props.items():
            if v is not None and f["p"].get(kk) in (None, [], ""):
                f["p"][kk] = v
        if ev:
            ev = {kk: v for kk, v in ev.items() if v not in (None, "")}
            sig = (ev.get("source_url"), ev.get("evidence_level"), ev.get("valid_from"), ev.get("valid_to"), ev.get("role"))
            if sig not in {(e.get("source_url"), e.get("evidence_level"), e.get("valid_from"), e.get("valid_to"), e.get("role"))
                           for e in f["ev"]}:
                f["ev"].append(ev)
        return f


def type_of(nid: str) -> str:
    return nid.split(":", 1)[0]


TYPE_BY_PREFIX = {
    "talent": "talent", "brand": "brand", "group": "brand_group", "campaign": "campaign", "agency": "agency",
    "company": "company", "festival": "event", "event": "event", "person": "person", "song": "song",
    "award": "award", "market": "market", "content": "content", "deal": "deal", "topic": "topic",
    "category": "category", "unclear": "unclear", "account": "account",
}


def ntype(nid: str) -> str:
    return TYPE_BY_PREFIX.get(type_of(nid), type_of(nid))


# ------------------------------------------------------------------------------------- vocabularies

TOPIC_SYNONYMS = {
    "pop music": "pop", "pop": "pop", "songwriter": "songwriting", "dance": "dance", "hip-hop": "hip-hop",
    "hip hop music": "hip-hop", "hip hop": "hip-hop", "trap": "trap", "pop-urban": "urban pop", "electronic music": "electronic",
    "music of latin america": "latin", "alternative": "alternative", "music": "music", "artists": "music",
    "entertainment": "entertainment", "humor": "comedy", "comedy": "comedy", "comedians": "comedy", "stand-up": "comedy",
    "vlogging": "vlogging", "vloggers": "vlogging", "film": "film", "actors": "acting", "acting": "acting", "media": "media",
    "lifestyle": "lifestyle", "lifestyle (sociology)": "lifestyle", "travel": "travel", "wellness": "wellness",
    "biohacking": "wellness", "parenting": "parenting", "parenting & family": "parenting", "beauty": "beauty",
    "fashion": "fashion", "beauty & fashion": "beauty|fashion", "cooking": "food", "food": "food", "sport": "sport",
    "sports": "sport", "vehicle": "automotive", "art": "art", "contemporary art": "art", "health": "health",
    "medical education": "health", "entrepreneurs": "business", "tiktok": None, "content creators": None,
    "celebrities": None, "mixed": None, "creators": None,
}
TOPIC_PARENT = {
    "pop": "music", "songwriting": "music", "dance": "music", "hip-hop": "music", "trap": "music", "urban pop": "music",
    "electronic": "music", "latin": "music", "alternative": "music", "music": "music",
    "entertainment": "entertainment", "comedy": "entertainment", "vlogging": "entertainment", "film": "entertainment",
    "acting": "entertainment", "media": "entertainment",
    "lifestyle": "lifestyle", "travel": "lifestyle", "wellness": "health & wellness", "health": "health & wellness",
    "parenting": "family", "beauty": "beauty & fashion", "fashion": "beauty & fashion", "food": "food",
    "sport": "sport", "automotive": "sport", "art": "art", "business": "business",
}
FAMILIES = sorted(set(TOPIC_PARENT.values()))

# which talent topic families fit a brand category (Q1 heuristic, v0)
CATEGORY_FIT = {
    "Beauty & personal care": ["beauty & fashion", "lifestyle"],
    "Fashion & accessories": ["beauty & fashion", "lifestyle"],
    "Food & drink": ["food", "lifestyle", "entertainment", "music"],
    "Restaurants": ["food", "entertainment", "lifestyle"],
    "Finance": ["lifestyle", "business", "family", "entertainment"],
    "Electronics & telecom": ["entertainment", "music", "lifestyle"],
    "Retail": ["lifestyle", "food", "family"],
    "Tobacco & nicotine": ["music", "art", "lifestyle"],
    "Travel & leisure": ["lifestyle", "music", "entertainment"],
    "Toys & kids": ["family"],
    "Healthcare": ["health & wellness", "family"],
    "Automotive": ["sport", "lifestyle"],
    "Media & entertainment": ["entertainment", "music"],
    "Household": ["family", "lifestyle"],
    "Home appliances": ["food", "family", "lifestyle"],
    "Software & apps": ["entertainment", "business"],
    "NGO": ["family", "music"],
}

AD_MARKERS = re.compile(r"(#ad\b|#reclama|#publicitate|#sponsored|#advertising|#paidpartnership|paid partnership|#colaborare"
                        r"|#parteneriat|#partener\b|#promo\b|\bad\b\s*\||#adv\b)", re.I)
CAPTION_STOP = {"happy", "essence", "always", "kiss", "mentos"}  # common words: matched in tags only
BRAND_STOP = {"always", "glo", "ing", "bt", "the-coca-cola-company", "lego", "kiss", "orange", "dove", "visa"}


# ------------------------------------------------------------------------------------------- loading

def load_talent_graph(kg: KG) -> dict:
    """data_talents/graph: entities, relations, accounts, unresolved."""
    ctx: dict[str, Any] = {"campaign_key": {}, "aliases": defaultdict(set)}
    seed = {r["brand_id"]: r for r in read(GRAPH1 / "data/wbt/kg_seed/brand_category.csv")}
    cats2 = {r["entity_id"]: r for r in read(TALENTS / "sources/campaigns/brand_categories.csv")}
    for r in read(TALENTS / "graph/entities.csv"):
        eid, et = r["entity_id"], r["entity_type"]
        t = "event" if et == "festival" else et
        aliases = split(r["aliases"])
        p: dict[str, Any] = {
            "aliases": aliases or None, "description": clean(r["description"]),
        }
        if et == "talent":
            p.update(gtu_categories=split(r["gtu_categories"]) or None, gtu_url=clean(r["gtu_url"]),
                     position_label=clean(r["position_label"]), bio=clean(r["bio_gtu"]) or clean(r["bio_youtube"]),
                     bio_as_of=clean(r["bio_as_of"]), youtube_topics=split(r["youtube_topics"]) or None,
                     youtube_keywords=clean(r["youtube_keywords"]),
                     youtube_subscribers=intn(r["youtube_subscribers"]), youtube_as_of=clean(r["youtube_as_of"]),
                     tiktok_followers=intn(r["tiktok_followers"]), tiktok_posts=intn(r["tiktok_posts"]),
                     tiktok_median_plays=intn(r["tiktok_median_plays"]), tiktok_window=clean(r["tiktok_window"]),
                     tiktok_as_of=clean(r["tiktok_as_of"]))
        elif et == "brand":
            s, c2 = seed.get(eid, {}), cats2.get(eid, {})
            group = clean(s.get("parent_group")) or clean(c2.get("parent_group"))
            p.update(industry=clean(r["industry"]), brand_contact_domain=clean(r["brand_contact_domain"]),
                     last_activity_year=intn(r["last_activity_year"]),
                     category=clean(s.get("category")), subcategory=clean(s.get("subcategory")),
                     parent_group=group, group_id=f"group:{slug(group)}" if group else None,
                     same_as_brand_id=clean(s.get("same_as_brand_id")),
                     classification_source=clean(s.get("source")), classification_confidence=clean(s.get("confidence")),
                     classification_needs_review=(s.get("source") != "data" or s.get("confidence") != "high") if s else True)
        elif et == "campaign":
            ctx["campaign_key"][clean(r["campaign_key"])] = eid
            p.update(campaign_key=clean(r["campaign_key"]), period=clean(r["period"]), year=intn(r["year"]),
                     year_basis=clean(r["year_basis"]), format=clean(r["format"]), recognition=clean(r["recognition"]),
                     ecosystem_credit=clean(r["ecosystem_credit"]), industry=clean(r["industry"]))
        elif et == "festival":
            p.update(event_type="festival")
        kg.node(eid, t, r["canonical_name"], **p)
        for a in [r["canonical_name"], *aliases]:
            ctx["aliases"][norm(a)].add(eid)

    # brand groups + categories as nodes
    for nid, n in list(kg.nodes.items()):
        if n["type"] != "brand":
            continue
        p = n["p"]
        if p.get("group_id"):
            kg.node(p["group_id"], "brand_group", p["parent_group"])
            kg.fact(nid, "IN_GROUP", p["group_id"], {"evidence_level": "analyst", "evidence_type": p.get("classification_source"),
                                                     "note": "kg_seed/brand_category.csv", "origin": "brand_category"})
        if p.get("same_as_brand_id") and kg.has(p["same_as_brand_id"]):
            kg.fact(nid, "SAME_AS", p["same_as_brand_id"], {"evidence_level": "analyst", "origin": "brand_category"})

    # relations: one row per evidence
    for r in read(TALENTS / "graph/relations.csv"):
        vf, vt = None, None
        if clean(r["first_seen"]) or clean(r["last_seen"]):
            vf, vt = clean(r["first_seen"]) or clean(r["last_seen"]), clean(r["last_seen"]) or clean(r["first_seen"])
        else:
            vf, vt = parse_period(r["as_of"])
            if not vf and not vt and clean(r["year"]):
                vf = vt = clean(r["year"])
        ev = {"rel_id": r["rel_id"], "evidence_level": clean(r["evidence_level"]), "evidence_type": clean(r["evidence_type"]),
              "role": clean(r["role"]), "platform": clean(r["platform"]), "as_of": clean(r["as_of"]),
              "valid_from": vf, "valid_to": vt, "n_items": intn(r["n_items"]), "source_url": clean(r["source_url"]),
              "checked_at": clean(r["checked_at"]), "note": clean(r["note"]), "origin": "data_talents/graph/relations.csv"}
        kg.fact(r["subject_id"], r["predicate"], r["object_id"], ev)

    ctx["unresolved"] = [
        {"item_id": i + 1, "source_table": r["table"], "name": r["name"], "context": r["context"], "reason": r["reason"],
         "context_entity_id": next(iter(ctx["aliases"].get(norm(r["context"]), [])), None)}
        for i, r in enumerate(read(TALENTS / "graph/unresolved.csv"))
    ]
    return ctx


def talent_resolver(kg: KG, ctx: dict):
    def resolve(name: str | None, prefix: str = "talent") -> str | None:
        if not clean(name):
            return None
        ids = [i for i in ctx["aliases"].get(norm(name), ()) if i.startswith(prefix + ":")]
        if ids:
            return sorted(ids)[0]
        cand = f"{prefix}:{slug(name)}"
        return cand if kg.has(cand) else None
    return resolve


# ------------------------------------------------------------------------------- accounts + audience

class Accounts:
    def __init__(self) -> None:
        self.rows: dict[str, dict] = {}
        self.snaps: dict[tuple[str, str], dict] = {}
        self.by_handle: dict[tuple[str, str], str] = {}  # (platform, handle) -> account_id
        self.by_pid: dict[tuple[str, str], str] = {}

    def add(self, owner: str, platform: str, handle: str | None, **p: Any) -> str | None:
        platform = (platform or "").lower().strip()
        h = handle_norm(handle) or clean(p.get("platform_id"))
        if not owner or not platform or not h:
            return None
        pid = clean(p.get("platform_id"))
        aid = self.by_handle.get((platform, h)) or (pid and self.by_pid.get((platform, pid))) or f"account:{platform}:{h}"
        a = self.rows.setdefault(aid, {"account_id": aid, "owner_id": owner, "platform": platform, "handle": handle or h})
        for k, v in p.items():
            if v not in (None, "") and a.get(k) in (None, ""):
                a[k] = v
        self.by_handle[(platform, h)] = aid
        if pid:
            self.by_pid[(platform, pid)] = aid
        return aid

    def find(self, platform: str, handle: str | None = None, pid: str | None = None) -> str | None:
        h = handle_norm(handle)
        return (h and self.by_handle.get((platform, h))) or (pid and self.by_pid.get((platform, pid))) or None

    def snap(self, aid: str | None, as_of: str | None, followers: Any, source: str, **p: Any) -> None:
        f = intn(followers)
        if not aid or f is None or not as_of:
            return
        d = as_of[:10]
        k = (aid, d)
        s = self.snaps.get(k)
        if s is None or (s.get("followers") != f and source.startswith("platform")):
            s = self.snaps[k] = {"snapshot_id": f"audience:{aid.split(':', 1)[1]}:{d}", "account_id": aid,
                                 "as_of": d, "followers": f, "source": source}
        for kk, v in p.items():
            if v is not None and s.get(kk) is None:
                s[kk] = v


def load_accounts(kg: KG, acc: Accounts, resolve) -> None:
    for r in read(TALENTS / "graph/accounts.csv"):
        aid = acc.add(r["entity_id"], r["platform"], r["handle"], platform_id=clean(r["platform_id"]), url=clean(r["url"]),
                      status=clean(r["status"]), trust=clean(r["trust"]), how=clean(r["how"]),
                      verified_badge=truthy(r["verified_badge"]), found_via=clean(r["found_via"]),
                      checked_at=clean(r["checked_at"]), human_verified=(r["how"] or "").startswith("user"))
        acc.snap(aid, clean(r["checked_at"]), r["followers"], "data_talents/graph/accounts.csv")
    for r in read(TALENTS / "sources/accounts/talent_accounts.csv"):
        tid = resolve(r["talent_name"])
        if tid:
            aid = acc.add(tid, r["platform"], r["handle"], platform_id=clean(r["channel_id"]))
            if aid:
                acc.rows[aid]["human_verified"] = True
                acc.rows[aid]["verified_at"] = clean(r["verified_at"])
    for r in read(TALENTS / "collected/social_accounts_checks.csv"):
        aid = acc.find(r["platform"], r["handle"], clean(r["platform_id"]))
        if aid and r["status"] == "ok":
            acc.rows[aid].setdefault("platform_id", clean(r["platform_id"]))
            acc.snap(aid, clean(r["fetched_at"]), r["followers"], "platform: profile read")
    for r in read(TALENTS / "collected/ig_profile_checks.csv"):
        aid = acc.find("instagram", r["handle"])
        if aid and r["status"] == "ok":
            acc.rows[aid]["verified_badge"] = truthy(r["verified"])
            acc.snap(aid, clean(r["fetched_at"]), r["followers"], "platform: profile read", posts_total=intn(r["posts"]))
    for r in read(TALENTS / "collected/youtube_channel_profiles.csv"):
        tid = resolve(r["talent_name"])
        aid = acc.find("youtube", None, clean(r["channel_id"])) or (tid and acc.add(tid, "youtube", r["channel_id"], platform_id=r["channel_id"]))
        if aid:
            acc.rows[aid]["country"] = clean(r["country"])
            acc.snap(aid, clean(r["fetched_at"]), r["subscribers"], "platform: YouTube Data API",
                     posts_total=intn(r["videos"]), views_total=intn(r["views"]))
    for r in read(GRAPH1 / "data/wbt/wbt_talent_social.csv"):
        aid = acc.find("instagram", r["instagram_handle"])
        if aid:
            acc.snap(aid, clean(r["collection_date"]), r["ig_followers"], "platform: instaloader (follow network)",
                     following=intn(r["ig_following"]))
    # entity-level counters written by the talent pipeline
    for nid, n in kg.nodes.items():
        if n["type"] != "talent":
            continue
        for plat, fk, dk in (("youtube", "youtube_subscribers", "youtube_as_of"), ("tiktok", "tiktok_followers", "tiktok_as_of")):
            if n["p"].get(fk):
                aid = next((a for a, r in acc.rows.items() if r["owner_id"] == nid and r["platform"] == plat), None)
                acc.snap(aid, n["p"].get(dk), n["p"][fk], "data_talents/graph/entities.csv")


# ------------------------------------------------------------------------------------- content

def url_key(url: str | None) -> tuple[str, str] | None:
    u = clean(url)
    if not u:
        return None
    for pat, plat in ((r"instagram\.com/(?:[^/]+/)?(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)", "instagram"),
                      (r"tiktok\.com/.*/(?:video|photo)/(\d+)", "tiktok"),
                      (r"(?:youtube\.com/(?:watch\?v=|shorts/)|youtu\.be/)([A-Za-z0-9_-]{6,})", "youtube")):
        m = re.search(pat, u)
        if m:
            return plat, m.group(1)
    return None


def content_id(url: str | None, fallback: str | None = None) -> str | None:
    k = url_key(url)
    if k:
        return f"content:{k[0]}:{k[1]}"
    return fallback


class BrandMatcher:
    def __init__(self, kg: KG) -> None:
        self.keys: dict[str, str] = {}
        self.names: list[tuple[re.Pattern, str]] = []
        for nid, n in kg.nodes.items():
            if n["type"] != "brand" or n["p"].get("same_as_brand_id"):
                continue
            sl = nid.split(":", 1)[1]
            if sl in BRAND_STOP:
                continue
            for name in [n["name"], *(n["p"].get("aliases") or [])]:
                k = norm(name)
                if len(k) >= 4 and k not in BRAND_STOP:
                    self.keys.setdefault(k, nid)
                    if len(name) >= 4 and k not in CAPTION_STOP:
                        self.names.append((re.compile(r"(?<![\w@#])" + re.escape(name) + r"(?!\w)", re.I), nid))

    def match(self, tags: list[str], caption: str, paid: bool) -> dict[str, str]:
        hits: dict[str, str] = {}
        for t in tags:
            k = norm(t)
            if not k:
                continue
            if k in self.keys:
                hits[self.keys[k]] = "mention/hashtag"
                continue
            for key, nid in self.keys.items():
                if len(key) >= 5 and k.startswith(key) and len(k) - len(key) <= 10:
                    hits.setdefault(nid, "mention/hashtag")
        if paid and caption:
            for rx, nid in self.names:
                if nid not in hits and rx.search(caption):
                    hits[nid] = "caption"
        return hits


def load_bundles(kg: KG, acc: Accounts, contents: dict[str, dict], matcher: BrandMatcher) -> None:
    """data_talents/work/talents/<slug>: profiles → accounts + snapshots, posts → Content + CREATED + PROMOTES."""
    for d in sorted((TALENTS / "work/talents").glob("*/")):
        tid = f"talent:{d.name}"
        if not kg.has(tid):
            continue
        followers: dict[str, int] = {}
        snap_at: dict[str, str] = {}
        for r in read(d / "profiles.csv"):
            aid = acc.add(tid, r["platform"], r["handle"], platform_id=clean(r["platform_id"]), url=clean(r["url"]),
                          verified_badge=truthy(r["verified"]), display_name=clean(r["display_name"]))
            f = intn(r["followers"])
            if aid and f:
                followers[r["platform"]] = f
                snap_at[r["platform"]] = (clean(r["checked_at"]) or "")[:10]
                acc.snap(aid, clean(r["checked_at"]), f, "platform: full crawl (Apify / YouTube API)",
                         posts_total=intn(r["posts_total"]), likes_total=intn(r["likes_total"]), views_total=intn(r["views_total"]))
        er_by_plat: dict[str, list[float]] = defaultdict(list)
        views_by_plat: dict[str, list[int]] = defaultdict(list)
        for r in read(d / "posts.csv"):
            if r["relation"] not in ("own", "coauthor"):
                continue
            plat = r["platform"]
            cid = content_id(r["url"], f"content:{plat}:{r['post_id']}")
            likes, comments, shares, views = intn(r["likes"]), intn(r["comments"]), intn(r["shares"]), intn(r["views"])
            fol = followers.get(plat)
            er = round(((likes or 0) + (comments or 0) + (shares or 0)) / fol, 5) if fol and likes is not None else None
            created = clean(r["created_utc"])
            paid_flag = truthy(r["paid_partnership"]) or truthy(r["is_ad"])
            caption = r["caption"] or ""
            disclosed = bool(AD_MARKERS.search(caption))
            c = contents.setdefault(cid, {"content_id": cid})
            c.update({k: v for k, v in {
                "platform": plat, "url": clean(r["url"]), "account_id": acc.find(plat, r["author_handle"]),
                "creator_id": tid, "relation": r["relation"], "publication_date": created[:10] if created else None,
                "format": clean(r["post_type"]), "caption": caption[:300] or None, "hashtags": clean(r["hashtags"]),
                "mentions": clean(r["mentions"]), "coauthors": clean(r["coauthors"]),
                "views": views, "likes": likes, "comments": comments, "shares": shares, "saves": intn(r["saves"]),
                "duration_s": intn(r["duration_s"]), "paid_flag": paid_flag, "ad_disclosure": disclosed,
                "engagement_rate": er, "metrics_checked_at": (clean(r["checked_at"]) or "")[:10] or None,
                "source": "data_talents/work/talents"}.items() if v is not None and c.get(k) is None})
            if er is not None and created and created[:10] >= iso(TODAY - timedelta(days=365)):
                er_by_plat[plat].append(er)
            if views is not None and created and created[:10] >= iso(TODAY - timedelta(days=365)):
                views_by_plat[plat].append(views)
            kg.fact(tid, "CREATED", cid, {"evidence_level": "platform", "evidence_type": "platform_data",
                                          "valid_from": c.get("publication_date"), "valid_to": c.get("publication_date"),
                                          "role": r["relation"], "source_url": clean(r["url"]), "origin": "work/talents"})
            tags = split(r["hashtags"]) + split(r["mentions"]) + split(r["coauthors"])
            paid = bool(paid_flag or disclosed)
            for bid, how in matcher.match(tags, caption, paid).items():
                ptype = "paid" if paid else "organic mention"
                lvl = "L4" if paid_flag else "L3" if disclosed else "L2-content-mention"
                ev = {"evidence_level": lvl, "evidence_type": "platform_paid_flag" if paid_flag else "talent_post",
                      "valid_from": c.get("publication_date"), "valid_to": c.get("publication_date"), "platform": plat,
                      "role": how, "source_url": clean(r["url"]), "origin": "work/talents (brand matched in post)"}
                kg.fact(cid, "PROMOTES", bid, ev, promotion_type=ptype, match=how)
                if paid and how == "mention/hashtag":
                    kg.fact(tid, "WORKED_WITH", bid, {**ev, "note": "paid/disclosed post that tags the brand"})
        # engagement on the newest snapshot per platform
        for plat, ers in er_by_plat.items():
            aid = next((a for a, r in acc.rows.items() if r["owner_id"] == tid and r["platform"] == plat), None)
            s = acc.snaps.get((aid, snap_at.get(plat))) if aid else None
            if s:
                s["engagement_rate_median"] = round(statistics.median(ers), 5)
                s["posts_in_window"] = len(ers)
                s["window"] = "last 365 days"
                if views_by_plat.get(plat):
                    s["avg_views"] = int(statistics.mean(views_by_plat[plat]))
                    s["median_views"] = int(statistics.median(views_by_plat[plat]))


def load_social_evidence(kg: KG, acc: Accounts, contents: dict[str, dict], resolve, resolve_brand) -> None:
    # TikTok posts of other talents (public post fields)
    links = {r["video_id"]: r for r in read(TALENTS / "sources/evidence/tiktok_post_links.csv")}
    for r in read(TALENTS / "collected/tiktok_post_details.csv"):
        aid = acc.find("tiktok", r["author_handle"])
        tid = acc.rows[aid]["owner_id"] if aid else None
        cid = content_id(r["url"], f"content:tiktok:{r['video_id']}")
        likes, comments, shares = intn(r["like_count"]), intn(r["comment_count"]), intn(r["share_count"])
        fol = intn(r["author_followers"])
        c = contents.setdefault(cid, {"content_id": cid})
        for k, v in {"platform": "tiktok", "url": clean(r["url"]), "account_id": aid, "creator_id": tid, "relation": "own",
                     "publication_date": (clean(r["created_utc"]) or "")[:10] or None, "format": clean(r["post_type"]),
                     "caption": (r["desc"] or "")[:300] or None, "hashtags": clean(r["hashtags"]), "mentions": clean(r["mentions"]),
                     "views": intn(r["play_count"]), "likes": likes, "comments": comments, "shares": shares,
                     "saves": intn(r["save_count"]), "duration_s": intn(r["duration_s"]), "paid_flag": truthy(r["is_ad"]),
                     "engagement_rate": round(((likes or 0) + (comments or 0) + (shares or 0)) / fol, 5) if fol else None,
                     "metrics_checked_at": (clean(r["fetched_at"]) or "")[:10] or None,
                     "source": "collected/tiktok_post_details.csv"}.items():
            if v is not None and c.get(k) is None:
                c[k] = v
        if tid:
            kg.fact(tid, "CREATED", cid, {"evidence_level": "platform", "evidence_type": "platform_data",
                                          "valid_from": c.get("publication_date"), "valid_to": c.get("publication_date"),
                                          "source_url": clean(r["url"]), "origin": "collected/tiktok_post_details.csv"})
        bname = clean(links.get(r["video_id"], {}).get("brand"))
        bid = resolve_brand(bname)
        if bid:
            kg.fact(cid, "PROMOTES", bid, {"evidence_level": "L3", "evidence_type": "talent_post",
                                           "valid_from": c.get("publication_date"), "valid_to": c.get("publication_date"),
                                           "note": clean(links[r["video_id"]].get("brand_evidence_quote")),
                                           "source_url": clean(r["url"]), "origin": "sources/evidence/tiktok_post_links.csv"},
                    promotion_type="paid" if truthy(r["is_ad"]) else "brand mention", match="analyst")

    # brand collaboration evidence: example post per talent x brand
    for r in read(TALENTS / "sources/evidence/brand_collab_evidence.csv"):
        tid, bid = resolve(r["talent_name"]), resolve_brand(r["brand"])
        cid = content_id(r["example_content_url"])
        if not (tid and bid and cid):
            continue
        c = contents.setdefault(cid, {"content_id": cid})
        c.setdefault("platform", clean(r["platform"]))
        c.setdefault("url", clean(r["example_content_url"]))
        c.setdefault("creator_id", tid)
        c.setdefault("source", "sources/evidence/brand_collab_evidence.csv")
        ev = {"evidence_level": clean(r["wbt_level"]), "evidence_type": clean(r["evidence_type"]), "valid_from": clean(r["first_seen"]),
              "valid_to": clean(r["last_seen"]), "platform": clean(r["platform"]), "note": clean(r["note"]),
              "source_url": clean(r["example_content_url"]), "checked_at": clean(r["checked_at"]), "origin": "brand_collab_evidence.csv"}
        kg.fact(tid, "CREATED", cid, ev)
        kg.fact(cid, "PROMOTES", bid, ev, promotion_type="paid" if (r["n_flag_true"] or "0") != "0" else "brand mention",
                match="analyst")

    # WBT agency Instagram claims: the agency's own posts about a talent x brand
    for r in read(TALENTS / "collected/wbt_instagram_claims.csv"):
        tid, bid = resolve(r["talent_name"]), resolve_brand(r["brand"])
        cid = content_id(r["post_url"])
        if not (bid and cid):
            continue
        c = contents.setdefault(cid, {"content_id": cid})
        for k, v in {"platform": "instagram", "url": clean(r["post_url"]), "publication_date": clean(r["post_date"]),
                     "caption": clean(r["evidence_quote"]), "relation": "agency post", "creator_id": "agency:wbt",
                     "source": "collected/wbt_instagram_claims.csv"}.items():
            if v is not None and c.get(k) is None:
                c[k] = v
        ev = {"evidence_level": "L1-agency-post", "evidence_type": "agency_social", "valid_from": clean(r["post_date"]),
              "valid_to": clean(r["post_date"]), "source_url": clean(r["post_url"]), "note": clean(r["note"]),
              "checked_at": clean(r["checked_at"]), "origin": "wbt_instagram_claims.csv"}
        kg.fact(cid, "PROMOTES", bid, ev, promotion_type="agency claim", match="analyst")
        if tid:
            kg.fact(cid, "FEATURES", tid, ev)


# ------------------------------------------------------------------------------------- campaigns

def load_campaign_sources(kg: KG, ctx: dict) -> None:
    rows = {r["campaign_id"]: r for r in read(CAMPAIGNS / "campaigns.csv")}
    briefs = defaultdict(dict)
    for r in read(TALENTS / "sources/campaigns/campaign_briefs.csv"):
        briefs[r["campaign_id"]].setdefault(r["field"], clean(r["value"]))
    for key, r in rows.items():
        cid = ctx["campaign_key"].get(key) or f"campaign:{slug(r['campaign_title'])}"
        vf, vt = parse_period(r["period"])
        b = briefs.get(key, {})
        kg.node(cid, "campaign", r["campaign_title"], campaign_key=key, period=clean(r["period"]),
                period_evidence=clean(r["period_evidence"]), format=clean(r["format"]),
                recognition=clean(r["recognition"]), ecosystem_credit=clean(r["ecosystem_credit"]),
                brand_industry=clean(r["brand_industry_analyst"]), source_type=clean(r["source_type"]),
                source_url=clean(r["source_url"]), notes=clean(r["notes"]),
                start_date=vf, end_date=vt,
                objective=b.get("objective"), target_segment=b.get("target_segment"), insight=b.get("insight"),
                channels=b.get("channels"), product=b.get("product"), talent_roles=b.get("talent_roles"),
                agency_roles=b.get("agency_roles"), timing=b.get("timing"), results=b.get("results"),
                keywords=b.get("keywords"))


AGENCY_TYPE = {"talent_management": "talent", "creative": "creative", "media": "media", "social": "creative / social",
               "experiential/event": "experiential", "pr": "PR"}
ENTITY_TYPES = {"Talent": "talent", "Brand": "brand", "BrandGroup": "brand_group", "Campaign": "campaign",
                "Agency": "agency", "Company": "company", "Event": "event", "Person": "person", "Song": "song",
                "Award": "award", "Market": "market"}


def load_campaign_folders(kg: KG, acc: Accounts, contents: dict[str, dict], ctx: dict, gaps: list, sources: list,
                          deals: dict) -> None:
    for folder in sorted(p for p in CAMPAIGNS.iterdir() if (p / "data").is_dir()):
        key = folder.name
        D = folder / "data"
        focal = ctx["campaign_key"].get(key)
        origin = f"data_campaigns/{key}"

        def ev_of(r: dict, vf: str | None = None, vt: str | None = None) -> dict:
            return {"evidence_level": clean(r.get("confidence")), "evidence_type": clean(r.get("evidence_type")),
                    "valid_from": vf, "valid_to": vt, "source_url": clean(r.get("evidence_url") or r.get("source_url")),
                    "origin": origin}

        for r in read(D / "entities.csv"):
            t = ENTITY_TYPES.get(r["entity_type"])
            if not t:
                continue
            eid = r["entity_id"]
            if eid.startswith("festival:"):
                t = "event"
            p: dict[str, Any] = {"description": clean(r["description"]), "country": clean(r["country"]),
                                 "city": clean(r["city"]), "website": clean(r["website"]),
                                 "external_ids": clean(r["external_ids"]), "aliases": split(r["aliases"]) or None}
            if t == "brand":
                g = clean(r["parent_group_id"])
                p.update(category=clean(r["category"]), subcategory=clean(r["subcategory"]), group_id=g)
                if g:
                    kg.node(g, "brand_group", None)
                    kg.fact(eid, "IN_GROUP", g, ev_of(r))
            elif t == "agency":
                p["agency_type"] = AGENCY_TYPE.get((clean(r["subtype"]) or "").lower(), clean(r["subtype"]))
            elif t in ("company", "event", "award", "market", "talent"):
                p["subtype"] = clean(r["subtype"])
            if t == "market":
                p["iso"] = eid.split(":", 1)[1].upper()
            kg.node(eid, t, clean(r["name"]), **p)
            if t == "brand_group":
                kg.nodes[eid]["name"] = clean(r["name"]) or kg.nodes[eid]["name"]

        for r in read(D / "talents.csv"):
            tid = r["talent_id"]
            kg.node(tid, "talent", clean(r["stage_name"]), talent_type=clean(r["talent_type"]),
                    niche_topics=split(r["niche_topics"], ";") or None, languages=split(r["languages"], ";,") or None,
                    city=clean(r["city"]), country=clean(r["country"]), status=clean(r["status"]),
                    official_site=clean(r["official_site"]))
            for pred, col in (("REPRESENTED_BY", "management_agency_id"), ("SIGNED_TO", "label_id")):
                if clean(r[col]):
                    kg.fact(tid, pred, r[col], ev_of(r))

        for r in read(D / "accounts.csv"):
            aid = acc.add(r["owner_id"], r["platform"], r["handle"], platform_id=clean(r["platform_id"]), url=clean(r["url"]),
                          verified_badge=truthy(r["verified"]))
            acc.snap(aid, clean(r["followers_observed_at"]), r["followers"],
                     ("platform" if r["metric_source"] == "platform" else "third party") + f": {origin}")

        for r in read(D / "people.csv"):
            kg.node(r["person_id"], "person", clean(r["name"]), title=clean(r["title"]),
                    public_profile_url=clean(r["public_profile_url"]), campaign_role=clean(r["campaign_role"]),
                    gdpr_basis="public professional role (press / award credits); no private contact data stored")
            if clean(r["organization_id"]):
                kg.fact(r["person_id"], "WORKS_AT", r["organization_id"], ev_of(r), role=clean(r["title"]))

        for r in read(D / "relationships.csv"):
            pred = clean(r["relationship_type"])
            if not pred or pred == "HAS_ACCOUNT":
                continue
            if pred == "CREDITED_PERSON_ON":
                pred = "CREDITED_ON"
            vf, vt = clean(r["valid_from"]), clean(r["valid_to"])
            ev = ev_of(r, vf, vt or vf)
            ev["role"] = clean(r["role"])
            ev["note"] = clean(r["notes"])
            s, o = r["source_id"], r["target_id"]
            if pred in ("COMPETES_WITH", "COLLABORATED_WITH") and s > o:
                s, o = o, s
            kg.fact(s, pred, o, ev, role=clean(r["role"]))

        for r in read(D / "songs.csv"):
            sid = r["song_id"]
            kg.node(sid, "song", clean(r["title"]), release_date=clean(r["release_date"]), isrc=clean(r["isrc"]),
                    spotify_url=clean(r["spotify_url"]), youtube_url=clean(r["youtube_url"]),
                    usage_in_campaign=clean(r["usage_in_campaign"]), plays_or_views=intn(r["plays_or_views"]),
                    metrics_checked_at=clean(r["metrics_checked_at"]))
            for part in split(r["artist_ids_with_roles"], ";"):
                tid, _, role = part.partition("=")
                kg.fact(tid.strip(), "PERFORMS", sid, ev_of(r, clean(r["release_date"]), clean(r["release_date"])),
                        role=role.strip() or None)
            if clean(r["label_id"]):
                kg.fact(sid, "RELEASED_BY", r["label_id"], ev_of(r))
            if focal and "unverified" not in (r["usage_in_campaign"] or "").lower() and clean(r["usage_in_campaign"]):
                kg.fact(sid, "USED_IN", focal, ev_of(r), role=clean(r["usage_in_campaign"]))

        for r in read(D / "events.csv"):
            eid = r["event_id"]
            kg.node(eid, "event", clean(r["name"]), event_type=clean(r["event_type"]), city=clean(r["city"]),
                    venue=clean(r["venue"]), start_date=clean(r["start_date"]), end_date=clean(r["end_date"]),
                    brand_integration=clean(r["brand_integration"]), attendance=clean(r["attendance"]))
            ev = ev_of(r, clean(r["start_date"]), clean(r["end_date"]))
            if clean(r["organizer_id"]):
                kg.fact(eid, "ORGANIZED_BY", r["organizer_id"], ev)
            for b in split(r["sponsor_ids"], ";|"):
                kg.fact(b, "SPONSORS", eid, ev)
            for t in split(r["talent_ids"], ";|"):
                kg.fact(t, "PERFORMED_AT", eid, ev)
            if clean(r["campaign_id"]):
                kg.fact(eid, "PART_OF_CAMPAIGN", r["campaign_id"], ev)

        for r in read(D / "content.csv"):
            cid = content_id(r["content_url"], r["content_id"])
            c = contents.setdefault(cid, {"content_id": cid})
            for k, v in {"platform": clean(r["platform"]), "url": clean(r["content_url"]), "account_id": clean(r["account_id"]),
                         "creator_id": clean(r["creator_id"]), "publication_date": clean(r["publication_date"]),
                         "format": clean(r["format"]), "paid_flag": truthy(r["paid_label_visible"]),
                         "views": intn(r["views"]), "likes": intn(r["likes"]), "comments": intn(r["comments"]),
                         "shares": intn(r["shares"]), "source": origin}.items():
                if v is not None and c.get(k) is None:
                    c[k] = v
            ev = {"evidence_level": "CONFIRMED", "evidence_type": clean(r["evidence_type"]), "source_url": clean(r["content_url"]),
                  "valid_from": clean(r["publication_date"]), "valid_to": clean(r["publication_date"]), "origin": origin}
            if clean(r["creator_id"]):
                kg.fact(r["creator_id"], "CREATED", cid, ev)
            if clean(r["brand_id"]):
                kg.fact(cid, "PROMOTES", r["brand_id"], ev, promotion_type=clean(r["promotion_type"]), match="campaign research")
            if clean(r["campaign_id"]):
                kg.fact(cid, "PART_OF_CAMPAIGN", r["campaign_id"], ev)
            if clean(r["song_id"]):
                kg.fact(r["song_id"], "USED_IN", cid, ev)
            # content ids used by relationships.csv point at the folder id: alias it
            if cid != r["content_id"]:
                ctx.setdefault("content_alias", {})[r["content_id"]] = cid

        for r in read(D / "awards.csv"):
            aw = r["award_id"]
            kg.node(aw, "award", f"{r['award_show']} {r['year']}: {r['category']} ({r['level'] or r['result']})",
                    award_show=clean(r["award_show"]), year=intn(r["year"]), category=clean(r["category"]),
                    result=clean(r["result"]), level=clean(r["level"]))
            ev = {"evidence_level": "CONFIRMED", "evidence_type": "award_credit", "source_url": clean(r["source_url"]),
                  "valid_from": clean(r["year"]), "valid_to": clean(r["year"]), "origin": origin}
            if focal:
                kg.fact(focal, "WON_AWARD", aw, ev)
            for e in split(r["credited_entity_ids"], ";"):
                if not e.startswith("campaign:"):
                    kg.fact(e, "CREDITED_ON_AWARD", aw, ev)

        for r in read(D / "competitor_campaigns.csv"):
            cid = next((i for i, n in kg.nodes.items() if n["type"] == "campaign" and norm(n["name"]) == norm(r["campaign_name"])),
                       f"campaign:{slug(r['campaign_name'])}")
            vf, vt = clean(r["start_date"]), clean(r["end_date"])
            kg.node(cid, "campaign", r["campaign_name"], is_competitor=True, market=clean(r["market"]), start_date=vf,
                    end_date=vt, notes=clean(r["notes"]), source_url=clean(r["evidence_url"]))
            ev = {"evidence_level": "CORROBORATED", "evidence_type": "press", "source_url": clean(r["evidence_url"]),
                  "valid_from": vf, "valid_to": vt, "origin": origin}
            if clean(r["brand_id"]):
                kg.fact(cid, "FOR_BRAND", r["brand_id"], ev)
                if clean(r["parent_group_id"]):
                    kg.node(r["parent_group_id"], "brand_group", None)
                    kg.fact(r["brand_id"], "IN_GROUP", r["parent_group_id"], ev)
            if focal:
                kg.fact(cid, "COMPETES_WITH", focal, ev)

        for r in read(D / "talent_brand_history.csv"):
            tid, bid = r["talent_id"], r["brand_id"]
            if not clean(bid) or not bid.startswith("brand:"):
                continue
            kg.node(bid, "brand", clean(r["brand_name"]), category=clean(r["brand_category"]),
                    subcategory=clean(r["brand_subcategory"]))
            vf, vt = clean(r["start_date"]), clean(r["end_date"])
            ev = ev_of(r, vf, vt or vf)
            ev["note"] = clean(r["campaign_name"])
            kg.fact(tid, "WORKED_WITH", bid, ev)
            did = f"deal:{tid.split(':')[1]}--{bid.split(':')[1]}--{slug(r['campaign_name'] or vf or 'undated')}"
            d = deals.setdefault(did, {"deal_id": did, "talent_id": tid, "brand_id": bid})
            d.update({k: v for k, v in {
                "deal_type": clean(r["partnership_type"]), "campaign_name": clean(r["campaign_name"]),
                "start_date": vf, "end_date": vt, "evidence_url": clean(r["evidence_url"]),
                "confidence": clean(r["confidence"]), "origin": origin}.items() if v and not d.get(k)})

        for r in read(D / "timeline.csv"):
            if not focal:
                continue
            act = (r["activity"] or "").lower()
            if "campaign start" in act:
                kg.node(focal, "campaign", None, start_date=clean(r["date"]), override=True)
            if "campaign end" in act:
                kg.node(focal, "campaign", None, end_date=clean(r["date"]), override=True)
        if focal:
            kg.node(focal, "campaign", None, timeline=[{k: r[k] for k in ("date", "activity", "description", "source_url")}
                                                         for r in read(D / "timeline.csv")] or None,
                    kpis=[{k: r[k] for k in ("kpi", "value", "unit", "measurement_period", "data_classification", "source_url")}
                          for r in read(D / "kpis.csv")] or None,
                    financials=[{k: r[k] for k in ("item", "value", "currency", "classification", "assumptions", "source_url")}
                                for r in read(D / "financials.csv")] or None,
                    deep_dive=f"data_campaigns/{key}")
            # FOR_BRAND valid dates give the campaign period when nothing better exists
            for (s, pred, o), f in kg.facts.items():
                if s == focal and pred == "FOR_BRAND":
                    for e in f["ev"]:
                        if e.get("valid_from"):
                            kg.node(focal, "campaign", None, start_date=e["valid_from"], end_date=e.get("valid_to"))
        for r in read(D / "gaps.csv"):
            gaps.append({"entity_id": (split(r["entity_id"], ";") or [focal or key])[0], "gap": r["gap"],
                         "detail": f"{r['why_it_matters']} · source: {r['suggested_source']}", "questions": r["graph_question"],
                         "priority": 1 if "Q2" in r["graph_question"] or "Q3" in r["graph_question"] else 2,
                         "origin": origin})
        for r in read(D / "sources.csv"):
            sources.append({**{k: r.get(k) for k in ("source_id", "title", "url", "publisher", "publication_date",
                                                      "evidence_type", "confidence", "related_entity_ids", "last_verified")},
                            "source_id": f"{key}:{r['source_id']}", "origin": origin})


# ------------------------------------------------------------------------------------ topics + markets

# ------------------------------------------------------------------------------- other agencies (Instagram)

BRANDISH = re.compile(r"(romania|\.ro$|_ro$|resort|hotel|store|shop|magazin|events?$|festival|media|agency|records|"
                      r"music$|^tv|radio|water|official\.?ro|cosmetics|beauty$|brand|club$|bar$|restaurant|press|news|"
                      r"magazine|libertatea|editura|teatr|cinema|film$|gallery|studio$)", re.I)
BRANDISH_EXTRA = re.compile(r"(europe|global|wines?$|drinks|kitchen|farmacie|pharma|mall|laboratoire|icecream|salon|provider|"
                            r"week$|^fc|creators|divas|podcast|theofficial|lab$|temple|practice|influencer|talents?$|"
                            r"agency|casa|jackpot)", re.I)
# brand accounts tagged by the agencies that are not yet Brand nodes: analyst mapping, marked for review
BRAND_HANDLES = {
    "nivea": ("NIVEA", "Beauty & personal care", "skincare", "Beiersdorf"),
    "niveamen": ("NIVEA", "Beauty & personal care", "skincare", "Beiersdorf"),
    "dove": ("Dove", "Beauty & personal care", "skincare", "Unilever"),
    "pringles": ("Pringles", "Food & drink", "snacks", "Kellanova"),
    "primark": ("Primark", "Fashion & accessories", "apparel", "Associated British Foods"),
    "zalando": ("Zalando", "Retail", "fashion marketplace", None),
    "alpro": ("Alpro", "Food & drink", "plant-based dairy", "Danone"),
    "liptonicetea": ("Lipton Ice Tea", "Food & drink", "soft drinks", "PepsiCo"),
    "schweppeseurope": ("Schweppes", "Food & drink", "soft drinks", "The Coca-Cola Company"),
    "fuzeteaeurope": ("Fuze Tea", "Food & drink", "soft drinks", "The Coca-Cola Company"),
    "larocheposay": ("La Roche-Posay", "Beauty & personal care", "skincare", "L'Oréal"),
    "vichylaboratoires": ("Vichy", "Beauty & personal care", "skincare", "L'Oréal"),
    "theofficialpandora": ("Pandora", "Fashion & accessories", "jewellery", None),
    "drmaxfarmacie": ("Dr.Max", "Retail", "pharmacy", None),
    "hm": ("H&M", "Fashion & accessories", "apparel", "H&M Group"),
    "nuii_icecream_global": ("Nuii", "Food & drink", "frozen desserts", None),
    "ninjakitchenro": ("Ninja Kitchen", "Home appliances", "small appliances", "SharkNinja"),
    "budureasca_wines": ("Budureasca", "Food & drink", "wine", None),
    "rcvrydrinksro": ("RCVRY", "Food & drink", "soft drinks", None),
}
NOT_TALENT = {"copiiispun"}  # shows / projects tagged like people
HANDLE_SUFFIX = re.compile(r"(romania|_ro|\.ro|official|oficial|_offical|\.official|_official|ro)$", re.I)
GROUP_POST = 5  # more talents than this in one post = group activation: no direct WORKED_WITH from it


def load_agency_accounts(kg: KG, acc: Accounts, contents: dict[str, dict], ctx: dict, matcher: BrandMatcher,
                         unresolved_handles: Counter) -> list[dict]:
    """data_talents/ig_agency_accounts_<agency>.csv: posts of other talent agencies' Instagram accounts.

    Tagged handles are resolved to known talents (accounts, then names) or brands; unknown handles that one agency tags
    in 2+ posts and that do not look like a company become new Talent nodes (identity = Instagram handle only)."""
    talent_by_name = {k: sorted(i for i in ids if i.startswith("talent:"))[0] for k, ids in ctx["aliases"].items()
                      if len(k) >= 5 and any(i.startswith("talent:") for i in ids)}
    summary = []
    for path in sorted(TALENTS.glob("ig_agency_accounts_*.csv")):
        rows = read(path)
        if not rows:
            continue
        key = path.stem.replace("ig_agency_accounts_", "")
        aname = key.replace("_", " ").title()
        agency_id = f"agency:{slug(key)}"
        owner = Counter(r["handle"] for r in rows).most_common(1)[0][0]
        own_handles = {handle_norm(owner)}
        kg.node(agency_id, "agency", aname, agency_type="talent",
                source=f"data_talents/{path.name}", instagram_handle=owner)
        aid = acc.add(agency_id, "instagram", owner, url=f"https://www.instagram.com/{handle_norm(owner)}/",
                      status="confirmed", how="agency account crawl")
        own_handles |= {handle_norm(r["handle"]) for r in rows if handle_norm(r["handle"]) and
                        (agency_id.split(":")[1].replace("-", "") in norm(r["handle"]) or norm(r["handle"]).startswith(norm(key)[:5]))}

        def resolve_handle(h: str) -> tuple[str, str] | None:
            hn = handle_norm(h)
            if not hn or hn in own_handles:
                return None
            if hn in BRAND_HANDLES:
                name, cat, sub, grp = BRAND_HANDLES[hn]
                bid = next((i for i, n in kg.nodes.items() if n["type"] == "brand" and norm(n["name"]) == norm(name)),
                           f"brand:{slug(name)}")
                kg.node(bid, "brand", name, category=cat, subcategory=sub, parent_group=grp,
                        group_id=f"group:{slug(grp)}" if grp else None, classification_source="analyst (from Instagram handle)",
                        classification_confidence="medium", classification_needs_review=True)
                if grp:
                    kg.node(f"group:{slug(grp)}", "brand_group", grp)
                    kg.fact(bid, "IN_GROUP", f"group:{slug(grp)}", {"evidence_level": "analyst", "origin": "BRAND_HANDLES"})
                return bid, "brand handle (analyst)"
            a = acc.find("instagram", hn)
            if a and acc.rows[a]["owner_id"] != agency_id:
                return acc.rows[a]["owner_id"], "account"
            base = norm(HANDLE_SUFFIX.sub("", hn)) or norm(hn)
            if base in matcher.keys:
                return matcher.keys[base], "brand handle"
            for k in (norm(hn), base):
                if k in talent_by_name:
                    return talent_by_name[k], "talent name"
            return None

        # pass 1: count unknown handles per agency
        tag_count: Counter = Counter()
        for r in rows:
            for h in {handle_norm(x) for c in ("caption_mentions", "photo_tags", "coauthors") for x in split(r[c])}:
                if h and not resolve_handle(h):
                    tag_count[h] += 1
        new_talents: dict[str, str] = {}
        for h, c in tag_count.items():
            if BRANDISH.search(h) or BRANDISH_EXTRA.search(h) or h in NOT_TALENT:
                unresolved_handles[(aname, h)] += c
                continue
            if c >= 2:
                tid = f"talent:{slug(h)}"
                if kg.has(tid) and kg.nodes[tid]["type"] != "talent":
                    tid = f"talent:ig-{slug(h)}"
                kg.node(tid, "talent", "@" + h, identity="instagram handle only (tagged by an agency)",
                        identity_confirmed=False, discovered_via=aname)
                acc.add(tid, "instagram", "@" + h, url=f"https://www.instagram.com/{h}/", status="probable",
                        how=f"tagged by @{handle_norm(owner)} in {c} posts")
                new_talents[h] = tid
            else:
                unresolved_handles[(aname, h)] += c

        # pass 2: posts → content, roster, brand work
        talents_seen: Counter = Counter()
        brands_seen: Counter = Counter()
        for r in rows:
            cid = content_id(r["url"], f"content:instagram:{r['short_code']}")
            likes = intn(r["likes"])
            likes = None if likes is not None and likes < 0 else likes
            paid = truthy(r["paid_partnership"]) or bool(AD_MARKERS.search(r["caption"] or ""))
            c = contents.setdefault(cid, {"content_id": cid})
            for k, v in {"platform": "instagram", "url": clean(r["url"]), "account_id": aid, "creator_id": agency_id,
                         "relation": "agency post" if handle_norm(r["handle"]) in own_handles else f"collab post by {r['handle']}",
                         "publication_date": clean(r["post_date"]), "format": clean(r["product_type"]) or clean(r["post_type"]),
                         "caption": (r["caption"] or "")[:300] or None, "hashtags": clean(r["hashtags"]),
                         "mentions": clean(r["caption_mentions"]), "coauthors": clean(r["coauthors"]),
                         "likes": likes, "comments": intn(r["comments"]), "paid_flag": truthy(r["paid_partnership"]),
                         "ad_disclosure": bool(AD_MARKERS.search(r["caption"] or "")),
                         "metrics_checked_at": clean(r["checked_at"]), "source": f"data_talents/{path.name}"}.items():
                if v is not None and c.get(k) is None:
                    c[k] = v
            ev = {"evidence_level": "L1-agency-post", "evidence_type": "agency_social", "platform": "instagram",
                  "valid_from": clean(r["post_date"]), "valid_to": clean(r["post_date"]), "source_url": clean(r["url"]),
                  "checked_at": clean(r["checked_at"]), "origin": f"data_talents/{path.name}"}
            kg.fact(agency_id, "CREATED", cid, ev, role="agency feed")
            ts, bs = set(), set()
            for h in {handle_norm(x) for col in ("caption_mentions", "photo_tags", "coauthors") for x in split(r[col])}:
                hit = resolve_handle(h) if h else None
                if hit:
                    eid, how = hit
                    (ts if eid.startswith("talent:") else bs if eid.startswith("brand:") else set()).add(eid)
                elif h in new_talents:
                    ts.add(new_talents[h])
            for t in ts:
                talents_seen[t] += 1
                kg.fact(cid, "FEATURES", t, ev)
            for bid in bs:
                brands_seen[bid] += 1
                kg.fact(cid, "PROMOTES", bid, {**ev, "evidence_level": "L4" if truthy(r["paid_partnership"]) else "L1-agency-post"},
                        promotion_type="paid" if paid else "agency claim", match="brand handle")
                kg.fact(bid, "CLIENT_OF", agency_id, {**ev, "note": "brand tagged in the agency's own post"})
                if 0 < len(ts) <= GROUP_POST:
                    for t in ts:
                        kg.fact(t, "WORKED_WITH", bid, {**ev, "note": f"agency post by {aname}"})
        # roster: tagged in 2+ posts, or co-author of one
        coauth = Counter(t for r in rows for h in split(r["coauthors"]) for t in [new_talents.get(handle_norm(h)) or
                                                                                  (resolve_handle(h) or (None,))[0]] if t and t.startswith("talent:"))
        roster = {t for t, n in talents_seen.items() if n >= 2} | set(coauth)
        for t in roster:
            dates = sorted(r["post_date"] for r in rows if r["post_date"])
            kg.fact(t, "REPRESENTED_BY", agency_id, {"evidence_level": "L1-agency-post", "evidence_type": "agency_social",
                                                     "valid_from": dates[0] if dates else None, "valid_to": dates[-1] if dates else None,
                                                     "n_items": talents_seen.get(t, 0), "source_url": f"https://www.instagram.com/{handle_norm(owner)}/",
                                                     "note": f"tagged in {talents_seen.get(t, 0)} of the agency's posts",
                                                     "origin": f"data_talents/{path.name}"})
        summary.append({"agency_id": agency_id, "agency": aname, "handle": owner, "posts": len(rows),
                        "from": min(r["post_date"] for r in rows), "to": max(r["post_date"] for r in rows),
                        "roster": len(roster), "known_talents": sorted((t for t in roster if not t in new_talents.values()),
                                                                       key=lambda t: -talents_seen[t]),
                        "new_talents": len([t for t in roster if t in new_talents.values()]),
                        "top_talents": [t for t, _ in talents_seen.most_common(10)],
                        "brands": [b for b, _ in brands_seen.most_common(12)],
                        "unresolved_handles": sum(v for (a, _), v in unresolved_handles.items() if a == aname)})
        log(f"{aname}: {len(rows)} posts, roster {len(roster)} ({summary[-1]['new_talents']} new), {len(brands_seen)} brands")
    return summary


def agency_panel(kg: KG, ctx: dict) -> list[dict]:
    """Per competing agency: roster, brands, and talents it shares with WBT (Q5, Q9)."""
    N = kg.nodes
    rep = defaultdict(set)
    for (s, pred, o) in kg.facts:
        if pred == "REPRESENTED_BY":
            rep[s].add(o)
    out = []
    for a in ctx.get("agencies", []):
        roster = [t for t, ags in rep.items() if a["agency_id"] in ags]
        shared = [t for t in roster if "agency:wbt" in rep[t]]
        out.append({**{k: a[k] for k in ("agency_id", "agency", "handle", "posts", "from", "to", "roster", "new_talents",
                                         "unresolved_handles")},
                    "top_talents": [{"id": t, "name": N[t]["name"]} for t in a["top_talents"] if t in N],
                    "brands": [{"id": b, "name": N[b]["name"]} for b in a["brands"] if b in N],
                    "shared_with_wbt": [{"id": t, "name": N[t]["name"]} for t in shared]})
    unres = ctx.get("unresolved_handles", Counter())
    if out:
        out[0]["_unresolved_top"] = [{"agency": a, "handle": h, "n": n} for (a, h), n in unres.most_common(25)]
    return out


def add_topics(kg: KG) -> None:
    wbt = {norm(r["stage_name"]): r for r in read(GRAPH1 / "data/wbt/wbt_talents.csv")}
    for nid, n in list(kg.nodes.items()):
        if n["type"] != "talent":
            continue
        p = n["p"]
        raw: list[tuple[str, str]] = []
        raw += [(x, "campaign research (niche_topics)") for x in p.get("niche_topics") or []]
        raw += [(x, "GTU site category") for x in p.get("gtu_categories") or []]
        raw += [(x, "YouTube topic") for x in p.get("youtube_topics") or []]
        w = wbt.get(norm(n["name"]))
        if w:
            raw += [(x, "wbt_talents.csv niche") for x in re.split(r"[/;,]", w["niche_or_genre"]) if clean(x)]
            p.setdefault("talent_type", clean(w["talent_type"]))
        weights: Counter = Counter()
        srcs: dict[str, set] = defaultdict(set)
        for x, src in raw:
            key = x.strip().lower()
            canon = TOPIC_SYNONYMS.get(key, key if key in TOPIC_PARENT else None)
            if canon is None:
                continue
            for c in canon.split("|"):
                weights[c] += 1
                srcs[c].add(src)
        total = sum(weights.values())
        for t, wgt in weights.items():
            tid = f"topic:{slug(t)}"
            parent = TOPIC_PARENT.get(t)
            kg.node(tid, "topic", t, family=parent)
            if parent and parent != t:
                pid = f"topic:{slug(parent)}"
                kg.node(pid, "topic", parent, family=parent, is_family=True)
                kg.fact(tid, "SUBTOPIC_OF", pid, {"evidence_level": "analyst", "origin": "build_kg3 taxonomy"})
            elif parent == t:
                kg.nodes[tid]["p"]["is_family"] = True
            kg.fact(nid, "ABOUT", tid, {"evidence_level": "medium-derived", "evidence_type": "|".join(sorted(srcs[t])),
                                        "origin": "build_kg3 topics"}, weight=round(wgt / total, 3))
        if weights:
            fam = Counter()
            for t, wgt in weights.items():
                if TOPIC_PARENT.get(t):
                    fam[TOPIC_PARENT[t]] += wgt
            p["topic_families"] = [f for f, _ in fam.most_common()]
            p["niche"] = ", ".join(t for t, _ in weights.most_common(4))


COUNTRY = {"ro": ("market:ro", "Romania"), "romania": ("market:ro", "Romania"), "md": ("market:md", "Moldova"),
           "moldova": ("market:md", "Moldova")}


def add_markets(kg: KG, acc: Accounts) -> None:
    for nid, n in list(kg.nodes.items()):
        if n["type"] != "talent":
            continue
        c = (n["p"].get("country") or "").lower()
        if c in COUNTRY:
            mid, name = COUNTRY[c]
            kg.node(mid, "market", name, iso=mid.split(":")[1].upper())
            kg.fact(nid, "IN_MARKET", mid, {"evidence_level": "CORROBORATED", "evidence_type": "campaign research",
                                            "origin": "data_campaigns talents.csv"})
    for a in acc.rows.values():
        c = (a.get("country") or "").lower()
        if c in COUNTRY and kg.has(a["owner_id"]):
            mid, name = COUNTRY[c]
            kg.node(mid, "market", name, iso=mid.split(":")[1].upper())
            kg.fact(a["owner_id"], "IN_MARKET", mid, {"evidence_level": "platform", "evidence_type": "YouTube channel country",
                                                      "origin": "collected/youtube_channel_profiles.csv"})


def apply_brand_seed(kg: KG) -> None:
    """kg_seed/brand_category.csv decides a brand's category. The campaign files carry free text ("beauty", "Fashion"),
    which would split the taxonomy and hide competitors: exclusivity compares subcategories by exact name."""
    seed = {r["brand_id"]: r for r in read(GRAPH1 / "data/wbt/kg_seed/brand_category.csv")}
    missing = []
    for nid, n in list(kg.nodes.items()):
        if n["type"] != "brand":
            continue
        s = seed.get(nid)
        if not s:
            if n["p"].get("category"):
                missing.append(f"{nid} ({n['p']['category']} / {n['p'].get('subcategory')})")
            continue
        if s["category"] != "Unknown":
            kg.node(nid, "brand", None, override=True, category=clean(s["category"]), subcategory=clean(s["subcategory"]),
                    classification_source=clean(s["source"]), classification_confidence=clean(s["confidence"]),
                    classification_needs_review=s["source"] != "data" or s["confidence"] != "high")
        group = clean(s["parent_group"])
        if group and not n["p"].get("group_id"):
            gid = f"group:{slug(group)}"
            kg.node(nid, "brand", None, parent_group=group, group_id=gid)
            kg.node(gid, "brand_group", group)
            kg.fact(nid, "IN_GROUP", gid, {"evidence_level": "analyst", "evidence_type": clean(s["source"]),
                                           "note": "kg_seed/brand_category.csv", "origin": "brand_category"})
    if missing:
        log(f"WARNING: not in brand_category.csv, free-text category kept: {', '.join(sorted(missing))}")


def add_categories(kg: KG) -> None:
    for nid, n in list(kg.nodes.items()):
        if n["type"] != "brand":
            continue
        cat, sub = n["p"].get("category"), n["p"].get("subcategory")
        if not cat or cat == "Unknown":
            continue
        cid = f"category:{slug(cat)}"
        kg.node(cid, "category", cat, level=1)
        target = cid
        if sub and sub != "Unknown":
            sid = f"category:{slug(cat)}--{slug(sub)}"
            kg.node(sid, "category", sub, level=2, parent=cat)
            kg.fact(sid, "SUBCATEGORY_OF", cid, {"evidence_level": "analyst", "origin": "brand_category.csv"})
            target = sid
        kg.fact(nid, "IN_CATEGORY", target, {"evidence_level": "analyst", "evidence_type": n["p"].get("classification_source"),
                                             "origin": "brand_category.csv"})


def add_follows(kg: KG) -> dict:
    old = GRAPH1 / "data/wbt/kg_bq/kg_graph.json"
    if not old.exists():
        return {}
    d = json.loads(old.read_text(encoding="utf-8"))
    for e in d.get("edges", []):
        if e["pred"] == "FOLLOWS_ON_INSTAGRAM" and kg.has(e["s"]) and kg.has(e["o"]):
            kg.fact(e["s"], "FOLLOWS_ON_INSTAGRAM", e["o"], {"evidence_level": "platform", "evidence_type": "instaloader",
                                                             "valid_from": "2026-12-08", "valid_to": "2026-12-08",
                                                             "origin": "graph/data/wbt (follow network)"},
                    is_mutual=e["p"].get("is_mutual"))
    return d.get("pics", {})


def add_ig_profiles(kg: KG, acc: Accounts, pics: dict) -> None:
    """Light Instagram profile read (data_talents/ig_profiles_light.py): followers, following, posts, badge, bio and the
    profile picture (embedded, CDN links expire). Run after every Instagram account is known (agency-tagged talents too)."""
    import base64
    for r in read(TALENTS / "collected/ig_profiles_light.csv"):
        aid = acc.find("instagram", r["handle"])
        if not aid:
            continue
        a = acc.rows[aid]
        if r["status"] != "ok":
            a.setdefault("profile_check", "not found on Instagram " + r["fetched_at"][:10])
            continue
        a["verified_badge"] = truthy(r["verified"])
        for k, v in (("display_name", clean(r["full_name"])), ("platform_id", clean(r["ig_id"]))):
            if v and not a.get(k):
                a[k] = v
        if truthy(r["private"]):
            a["private"] = True
        acc.snap(aid, clean(r["fetched_at"]), r["followers"], "platform: Instagram profile (Apify)",
                 posts_total=intn(r["posts"]), following=intn(r["following"]))
        owner = a["owner_id"]
        n = kg.nodes.get(owner)
        if n and n["type"] == "talent":
            if r["biography"] and not n["p"].get("bio"):
                n["p"]["bio"] = r["biography"]
                n["p"]["bio_as_of"] = r["fetched_at"][:10]
            if r["category"] and not n["p"].get("instagram_category"):
                n["p"]["instagram_category"] = r["category"]
        pic = TALENTS / r["pic_file"] if r["pic_file"] else None
        if owner not in pics and pic and pic.exists():
            pics[owner] = "data:image/jpeg;base64," + base64.b64encode(pic.read_bytes()).decode()


def add_collaborations(kg: KG, acc: Accounts, contents: dict[str, dict]) -> None:
    """Talent ↔ talent: co-authored or tagged posts between talents, and songs performed together."""
    pair: dict[tuple[str, str], dict] = defaultdict(lambda: {"n": 0, "urls": [], "dates": [], "how": set()})
    for c in contents.values():
        a = c.get("creator_id")
        if not a or not a.startswith("talent:"):
            continue
        for h in split(c.get("coauthors")) + split(c.get("mentions")):
            aid = acc.find(c.get("platform") or "", h)
            b = acc.rows[aid]["owner_id"] if aid else None
            if b and b != a and b.startswith("talent:"):
                k = tuple(sorted((a, b)))
                pair[k]["n"] += 1
                pair[k]["how"].add("co-author" if h in split(c.get("coauthors")) else "tag")
                if c.get("url") and len(pair[k]["urls"]) < 3:
                    pair[k]["urls"].append(c["url"])
                if c.get("publication_date"):
                    pair[k]["dates"].append(c["publication_date"])
    songs: dict[str, list[str]] = defaultdict(list)
    for (s, pred, o) in kg.facts:
        if pred == "PERFORMS":
            songs[o].append(s)
    for sid, ts in songs.items():
        for i, a in enumerate(sorted(set(ts))):
            for b in sorted(set(ts))[i + 1:]:
                pair[(a, b)]["n"] += 1
                pair[(a, b)]["how"].add("song")
    for (a, b), v in pair.items():
        ds = sorted(v["dates"])
        kg.fact(a, "COLLABORATED_WITH", b, {"evidence_level": "platform", "evidence_type": "|".join(sorted(v["how"])),
                                            "valid_from": ds[0] if ds else None, "valid_to": ds[-1] if ds else None,
                                            "n_items": v["n"], "source_url": v["urls"][0] if v["urls"] else None,
                                            "origin": "derived from posts / songs"}, n_items=v["n"])


# ---------------------------------------------------------------------------------------- roll-up

def rollup(kg: KG) -> None:
    """Every fact gets valid_from / valid_to, confidence, n_sources, recency (model rule for all relations)."""
    alias = {}
    for f in kg.facts.values():
        if f["p"].get("derived"):
            continue
        evs = f["ev"]
        los = [lo(e.get("valid_from") or e.get("valid_to")) for e in evs]
        his = [hi(e.get("valid_to") or e.get("valid_from")) for e in evs]
        los, his = [x for x in los if x], [x for x in his if x]
        precs = [precision(e.get("valid_from") or e.get("valid_to")) for e in evs if e.get("valid_from") or e.get("valid_to")]
        p = f["p"]
        p["valid_from"] = iso(min(los)) if los else None
        p["valid_to"] = iso(max(his)) if his else None
        p["period_precision"] = (min(precs, key=lambda x: {"day": 0, "month": 1, "year": 2}[x]) if precs else None)
        p["n_evidence"] = len(evs)
        p["n_sources"] = len({e.get("source_url") for e in evs if e.get("source_url")})
        p["evidence_levels"] = sorted({e["evidence_level"] for e in evs if e.get("evidence_level")})
        p["evidence_types"] = sorted({e["evidence_type"] for e in evs if e.get("evidence_type")})
        p["confidence"] = max((confidence_of(e.get("evidence_level"), e.get("evidence_type")) for e in evs),
                              key=CONF_RANK.get, default="low")
        tiers = [int(m.group(1)) for e in evs if (m := re.match(r"^L(\d)", e.get("evidence_level") or ""))]
        p["max_evidence_tier"] = max(tiers) if tiers else None
        p["year_min"] = min(los).year if los else None
        p["year_max"] = max(his).year if his else None
        p["recency"] = None if not his else "current" if max(his).year >= 2025 else "past"
        p["roles"] = sorted({e["role"] for e in evs if e.get("role")})[:6] or None
    return alias


def campaign_periods(kg: KG) -> dict[str, tuple[date | None, date | None]]:
    out = {}
    for nid, n in kg.nodes.items():
        if n["type"] != "campaign":
            continue
        p = n["p"]
        s, e = lo(p.get("start_date")), hi(p.get("end_date") or p.get("start_date"))
        if not s and p.get("year"):
            s, e = date(p["year"], 1, 1), date(p["year"], 12, 31)
        out[nid] = (s, e)
        if s:
            p["start_date"], p["end_date"] = p.get("start_date") or iso(s), p.get("end_date") or iso(e)
            p["year"] = p.get("year") or s.year
    return out


def brand_ties(kg: KG, periods: dict) -> None:
    """BRAND_TIE = direct WORKED_WITH (1.0 if L3+/confirmed, else 0.5) + Σ 1/participants over campaigns; capped at 1."""
    size = Counter(o for (s, pred, o) in kg.facts if pred == "PARTICIPATED_IN" and s.startswith("talent:"))
    camp_brands = defaultdict(set)
    for (s, pred, o) in kg.facts:
        if pred == "FOR_BRAND" and o.startswith("brand:"):
            camp_brands[s].add(o)
    via: dict[tuple[str, str], dict] = defaultdict(lambda: {"campaigns": [], "w": 0.0, "lo": [], "hi": [], "min": 999})
    for (s, pred, o), f in kg.facts.items():
        if pred != "PARTICIPATED_IN" or not s.startswith("talent:"):
            continue
        for b in camp_brands.get(o, ()):
            v = via[(s, b)]
            v["campaigns"].append(o)
            v["w"] += 1 / size[o]
            v["min"] = min(v["min"], size[o])
            cs, ce = periods.get(o, (None, None))
            cs = cs or lo(f["p"].get("valid_from"))
            ce = ce or hi(f["p"].get("valid_to"))
            if cs:
                v["lo"].append(cs)
            if ce:
                v["hi"].append(ce)
    direct = {(s, o): f for (s, pred, o), f in kg.facts.items() if pred == "WORKED_WITH" and s.startswith("talent:") and o.startswith("brand:")}
    for k in set(direct) | set(via):
        t, b = k
        d, v = direct.get(k), via.get(k)
        dscore = 0.0
        los, his = [], []
        if d:
            strong = (d["p"].get("max_evidence_tier") or 0) >= 3 or d["p"]["confidence"] == "high"
            dscore = 1.0 if strong else 0.5
            if d["p"].get("valid_from"):
                los.append(lo(d["p"]["valid_from"]))
                his.append(hi(d["p"]["valid_to"]))
        if v:
            los += v["lo"]
            his += v["hi"]
        los, his = [x for x in los if x], [x for x in his if x]
        kg.fact(t, "BRAND_TIE", b, None,
                routes="direct + campaign" if d and v else "direct" if d else "campaign", direct=bool(d),
                direct_tier=d["p"].get("max_evidence_tier") if d else None,
                direct_confidence=d["p"]["confidence"] if d else None,
                campaigns=sorted(set(v["campaigns"])) if v else [], min_campaign_size=v["min"] if v else None,
                weight=round(min(1.0, dscore + (v["w"] if v else 0)), 3),
                valid_from=iso(min(los)) if los else None, valid_to=iso(max(his)) if his else None,
                year_min=min(los).year if los else None, year_max=max(his).year if his else None,
                recency=None if not his else "current" if max(his).year >= 2025 else "past",
                confidence=d["p"]["confidence"] if d else "medium", derived=True)


def derived_competition(kg: KG) -> None:
    brands = [n for n in kg.nodes.values() if n["type"] == "brand" and not n["p"].get("same_as_brand_id")
              and n["p"].get("subcategory") not in (None, "Unknown")]
    tied = {o for (s, pred, o) in kg.facts if pred == "BRAND_TIE"}
    for i, a in enumerate(brands):
        for b in brands[i + 1:]:
            if a["p"]["subcategory"] != b["p"]["subcategory"]:
                continue
            ga, gb = a["p"].get("group_id") or a["id"], b["p"].get("group_id") or b["id"]
            if ga == gb or not (a["id"] in tied or b["id"] in tied):
                continue
            s, o = sorted((a["id"], b["id"]))
            kg.fact(s, "COMPETES_WITH", o, {"evidence_level": "analyst", "evidence_type": "same subcategory, different group",
                                            "origin": "derived"}, basis=a["p"]["subcategory"])


def add_deals(kg: KG, deals: dict) -> None:
    """Contract / Deal nodes. Public evidence only: type and dates; value and exclusivity stay NULL until internal data."""
    names = {norm(n["name"]): nid for nid, n in kg.nodes.items() if n["type"] == "campaign"}
    # ambassador campaigns listed by WBT are deals too
    for nid, n in kg.nodes.items():
        if n["type"] == "campaign" and "ambassador" in (n["name"] or "").lower():
            for (s, pred, o) in list(kg.facts):
                if pred == "PARTICIPATED_IN" and o == nid:
                    for (c, p2, b) in list(kg.facts):
                        if c == nid and p2 == "FOR_BRAND" and b.startswith("brand:"):
                            did = f"deal:{s.split(':')[1]}--{b.split(':')[1]}--ambassador"
                            deals.setdefault(did, {"deal_id": did, "talent_id": s, "brand_id": b, "deal_type": "ambassador",
                                                   "campaign_name": n["name"], "start_date": n["p"].get("start_date"),
                                                   "end_date": n["p"].get("end_date"), "evidence_url": n["p"].get("source_url"),
                                                   "confidence": "CORROBORATED", "origin": "WBT ambassador campaign"})
    for did, d in deals.items():
        if not (kg.has(d["talent_id"]) and kg.has(d["brand_id"])):
            continue
        end = hi(d.get("end_date"))
        status = "unknown" if not end else "ended" if end < TODAY else "active"
        kg.node(did, "deal", f"{kg.nodes[d['talent_id']]['name']} × {kg.nodes[d['brand_id']]['name']}"
                + (f" ({d['deal_type']})" if d.get("deal_type") else ""),
                deal_type=d.get("deal_type"), start_date=d.get("start_date"), end_date=d.get("end_date"), status=status,
                campaign_name=d.get("campaign_name"), value=None, currency=None, deliverables=None,
                exclusivity_category=None, exclusivity_territory=None, exclusivity_period=None,
                data_basis="public evidence only; value and exclusivity need internal contracts")
        ev = {"evidence_level": d.get("confidence"), "source_url": d.get("evidence_url"), "valid_from": d.get("start_date"),
              "valid_to": d.get("end_date") or d.get("start_date"), "origin": d.get("origin")}
        kg.fact(d["talent_id"], "HAS_CONTRACT", did, ev, role="talent")
        kg.fact(did, "CONTRACT_FOR", d["brand_id"], ev)
        cid = names.get(norm(d.get("campaign_name") or ""))
        if cid:
            kg.fact(did, "CONTRACT_FOR", cid, ev)


# ------------------------------------------------------------------------------------- indicators

def pagerank(nodes: list[str], edges: list[tuple[str, str, float]], d: float = 0.85, it: int = 100) -> tuple[dict, int]:
    idx = {n: i for i, n in enumerate(nodes)}
    out = defaultdict(float)
    adj = defaultdict(list)
    for a, b, w in edges:
        adj[idx[b]].append((idx[a], w))
        adj[idx[a]].append((idx[b], w))
        out[idx[a]] += w
        out[idx[b]] += w
    N = len(nodes)
    pr = [1 / N] * N
    for k in range(it):
        dang = sum(pr[i] for i in range(N) if out[i] == 0)
        new = [(1 - d) / N + d * dang / N + d * sum(pr[j] * w / out[j] for j, w in adj[i]) for i in range(N)]
        delta = sum(abs(a - b) for a, b in zip(new, pr))
        pr = new
        if delta < 1e-10:
            break
    return {n: pr[idx[n]] * N for n in nodes}, k + 1


def indicators(kg: KG, acc: Accounts, contents: dict[str, dict], extra_gaps: list) -> dict:
    N = kg.nodes
    F = kg.facts
    by_pred: dict[str, list[dict]] = defaultdict(list)
    for f in F.values():
        by_pred[f["pred"]].append(f)
    name = lambda i: N[i]["name"] if i in N else i  # noqa: E731
    R: dict[str, Any] = {}

    # rankings
    ties = by_pred["BRAND_TIE"]
    bagg = defaultdict(lambda: {"talents": 0, "weighted": 0.0, "direct": 0, "disclosed": 0, "last": None})
    tagg = defaultdict(lambda: {"brands": 0, "weighted": 0.0, "disclosed": 0})
    for t in ties:
        p = t["p"]
        b = bagg[t["o"]]
        b["talents"] += 1
        b["weighted"] += p["weight"]
        b["direct"] += p["direct"]
        b["disclosed"] += (p.get("direct_tier") or 0) >= 3 or p.get("direct_confidence") == "high"
        b["last"] = max(filter(None, [b["last"], p.get("year_max")]), default=None)
        a = tagg[t["s"]]
        a["brands"] += 1
        a["weighted"] += p["weight"]
        a["disclosed"] += (p.get("direct_tier") or 0) >= 3 or p.get("direct_confidence") == "high"
    R["brands"] = sorted(({"brand_id": k, "brand": name(k), **v, "weighted": round(v["weighted"], 2)} for k, v in bagg.items()),
                         key=lambda r: (-r["weighted"], -r["talents"]))[:12]
    R["talents"] = sorted(({"talent_id": k, "talent": name(k), **v, "weighted": round(v["weighted"], 2)} for k, v in tagg.items()),
                          key=lambda r: (-r["weighted"], -r["brands"]))[:10]

    # owner groups
    gagg = defaultdict(lambda: {"brands": set(), "talents": set(), "weighted": 0.0})
    for t in ties:
        g = N[t["o"]]["p"].get("group_id")
        if g:
            gagg[g]["brands"].add(name(t["o"]))
            gagg[g]["talents"].add(t["s"])
            gagg[g]["weighted"] += t["p"]["weight"]
    R["owners"] = sorted(({"group_id": g, "grp": name(g), "brands": len(v["brands"]), "talents": len(v["talents"]),
                           "weighted": round(v["weighted"], 1), "brand_names": sorted(v["brands"])} for g, v in gagg.items()),
                         key=lambda r: -r["weighted"])[:12]

    # Q2 exclusivity conflicts, with dates
    tie_by_talent = defaultdict(list)
    for t in ties:
        tie_by_talent[t["s"]].append(t)
    conflicts = []
    for tid, ts in tie_by_talent.items():
        for i, a in enumerate(ts):
            for b in ts[i + 1:]:
                pa, pb = N[a["o"]]["p"], N[b["o"]]["p"]
                sub = pa.get("subcategory")
                if not sub or sub == "Unknown" or sub != pb.get("subcategory"):
                    continue
                ka, kb = pa.get("same_as_brand_id") or a["o"], pb.get("same_as_brand_id") or b["o"]
                if ka == kb or (pa.get("group_id") or ka) == (pb.get("group_id") or kb):
                    continue
                fa, ta, fb, tb = lo(a["p"].get("valid_from")), hi(a["p"].get("valid_to")), lo(b["p"].get("valid_from")), hi(b["p"].get("valid_to"))
                if not (fa and fb):
                    timing, gap_days = "unknown", None
                elif max(fa, fb) <= min(ta, tb):
                    timing, gap_days = "overlapping", 0
                else:
                    timing, gap_days = "separate", (max(fa, fb) - min(ta, tb)).days
                strength = ("both direct" if a["p"]["direct"] and b["p"]["direct"] else
                            "one direct" if a["p"]["direct"] or b["p"]["direct"] else "campaigns only")
                conflicts.append({"talent_id": tid, "talent": name(tid), "category": pa.get("category"), "subcategory": sub,
                                  "brand_1_id": a["o"], "brand_1": name(a["o"]), "route_1": a["p"]["routes"],
                                  "from_1": a["p"].get("valid_from"), "to_1": a["p"].get("valid_to"),
                                  "brand_2_id": b["o"], "brand_2": name(b["o"]), "route_2": b["p"]["routes"],
                                  "from_2": b["p"].get("valid_from"), "to_2": b["p"].get("valid_to"), "strength": strength,
                                  "timing": timing, "days_apart": gap_days,
                                  "latest": max(filter(None, [a["p"].get("valid_to"), b["p"].get("valid_to")]), default=None)})
    order = {"overlapping": 0, "unknown": 1, "separate": 2}
    R["conflicts"] = sorted(conflicts, key=lambda c: (order[c["timing"]], c["strength"], -(int((c["latest"] or "0")[:4]))))

    # Q3 revenue: deals and what is known about money
    deals = [n for n in N.values() if n["type"] == "deal"]
    fin = []
    for n in N.values():
        for x in n["p"].get("financials") or []:
            fin.append({"campaign_id": n["id"], "campaign": n["name"], **x})
    R["revenue"] = {"deals": len(deals), "with_value": sum(1 for d in deals if d["p"].get("value") is not None),
                    "with_exclusivity": sum(1 for d in deals if d["p"].get("exclusivity_category")),
                    "by_type": Counter(d["p"].get("deal_type") or "unknown" for d in deals).most_common(),
                    "active": sum(1 for d in deals if d["p"].get("status") == "active"), "financials": fin}

    # Q4 content performance per brand category
    base = defaultdict(list)
    for c in contents.values():
        if c.get("engagement_rate") is not None and c.get("creator_id", "").startswith("talent:"):
            base[(c["creator_id"], c["platform"])].append(c["engagement_rate"])
    base_med = {k: statistics.median(v) for k, v in base.items() if len(v) >= 5}
    cat_rows = defaultdict(lambda: {"posts": 0, "paid": 0, "talents": set(), "brands": set(), "er": [], "lift": [], "best": None})
    mentions = Counter()
    for f in by_pred["PROMOTES"]:
        c = contents.get(f["s"])
        b = N.get(f["o"])
        if not c or not b:
            continue
        cat = b["p"].get("category") or "Unclassified"
        if f["p"].get("promotion_type") in ("organic mention", "organic"):
            mentions[cat] += 1  # a tag is not a promotion: kept out of the performance numbers
            continue
        r = cat_rows[cat]
        r["posts"] += 1
        r["paid"] += f["p"].get("promotion_type") == "paid"
        if c.get("creator_id", "").startswith("talent:"):
            r["talents"].add(c["creator_id"])
        r["brands"].add(b["name"])
        er = c.get("engagement_rate")
        if er is not None:
            r["er"].append(er)
            bm = base_med.get((c.get("creator_id"), c.get("platform")))
            if bm:
                r["lift"].append(er / bm if bm else None)
            if not r["best"] or er > r["best"]["er"]:
                r["best"] = {"content_id": c["content_id"], "url": c.get("url"), "er": er, "creator": name(c.get("creator_id")),
                             "brand": b["name"], "views": c.get("views"), "date": c.get("publication_date")}
    R["content_perf"] = sorted(({"category": k, "posts": v["posts"], "paid": v["paid"], "talents": len(v["talents"]),
                                 "brands": sorted(v["brands"])[:8], "with_metrics": len(v["er"]),
                                 "median_er": round(statistics.median(v["er"]), 4) if v["er"] else None,
                                 "median_lift": round(statistics.median([x for x in v["lift"] if x]), 2) if [x for x in v["lift"] if x] else None,
                                 "organic_mentions": mentions.get(k, 0),
                                 "best": v["best"]} for k, v in cat_rows.items()), key=lambda r: -r["posts"])

    # Q6 momentum: audience snapshots + content trend
    snaps = defaultdict(list)
    for s in acc.snaps.values():
        snaps[s["account_id"]].append(s)
    mom = []
    for aid, ss in snaps.items():
        ss.sort(key=lambda s: s["as_of"])
        a, b = ss[0], ss[-1]
        days = (lo(b["as_of"]) - lo(a["as_of"])).days
        if days >= 20 and a["followers"]:
            ow = acc.rows[aid]["owner_id"]
            mom.append({"entity_id": ow, "name": name(ow), "platform": acc.rows[aid]["platform"], "from": a["as_of"],
                        "to": b["as_of"], "days": days, "followers_from": a["followers"], "followers_to": b["followers"],
                        "growth_pct": round((b["followers"] - a["followers"]) / a["followers"] * 100, 1),
                        "monthly_pct": round((b["followers"] - a["followers"]) / a["followers"] * 100 * 30 / days, 2),
                        "sources": f"{a['source']} → {b['source']}"})
    R["momentum_audience"] = sorted(mom, key=lambda r: -r["monthly_pct"])
    R["snapshot_stats"] = {"accounts": len(acc.rows), "with_snapshot": len(snaps), "snapshots": len(acc.snaps),
                           "with_history": sum(1 for v in snaps.values() if len({s["as_of"] for s in v}) > 1),
                           "with_30d": len(mom)}
    trend = []
    cut3, cut12 = iso(TODAY - timedelta(days=90)), iso(TODAY - timedelta(days=365))
    per = defaultdict(lambda: {"recent": [], "prior": []})
    for c in contents.values():
        d, v = c.get("publication_date"), c.get("views") if c.get("views") is not None else c.get("likes")
        if not d or v is None or not (c.get("creator_id") or "").startswith("talent:") or c.get("relation") not in ("own", "coauthor"):
            continue
        k = (c["creator_id"], c["platform"], "views" if c.get("views") is not None else "likes")
        if d >= cut3:
            per[k]["recent"].append(v)
        elif d >= cut12:
            per[k]["prior"].append(v)
    for (tid, plat, metric), v in per.items():
        if len(v["recent"]) >= 5 and len(v["prior"]) >= 5:
            r, p = statistics.median(v["recent"]), statistics.median(v["prior"])
            if p:
                trend.append({"talent_id": tid, "talent": name(tid), "platform": plat, "metric": metric,
                              "recent_median": int(r), "prior_median": int(p), "change_pct": round((r - p) / p * 100, 1),
                              "n_recent": len(v["recent"]), "n_prior": len(v["prior"])})
    R["momentum_content"] = sorted(trend, key=lambda r: -r["change_pct"])

    # Q7 brands at risk: last tie older than 12 months; clients without ties
    risk = []
    for bid, v in bagg.items():
        last = max((hi(t["p"]["valid_to"]) for t in ties if t["o"] == bid and t["p"].get("valid_to")), default=None)
        months = (TODAY - last).days // 30 if last else None
        if months is None or months >= 12:
            risk.append({"brand_id": bid, "brand": name(bid), "last_activity": iso(last), "months_since": months,
                         "talents": v["talents"], "weighted": round(v["weighted"], 2),
                         "reason": "no dated activity" if last is None else f"no activity for {months} months"})
    clients = {f["s"] for f in by_pred["CLIENT_OF"]}
    for bid in clients - set(bagg):
        risk.append({"brand_id": bid, "brand": name(bid), "last_activity": None, "months_since": None, "talents": 0,
                     "weighted": 0, "reason": "agency client, no talent activity recorded"})
    R["churn"] = sorted(risk, key=lambda r: (-(r["weighted"] or 0), r["brand"]))

    # Q8 songs in campaigns
    R["songs"] = []
    for n in N.values():
        if n["type"] != "song":
            continue
        artists = [{"id": f["s"], "name": name(f["s"]), "role": f["p"].get("role")} for f in by_pred["PERFORMS"] if f["o"] == n["id"]]
        used = [{"id": f["o"], "name": name(f["o"]), "how": f["p"].get("role")} for f in by_pred["USED_IN"] if f["s"] == n["id"]]
        R["songs"].append({"song_id": n["id"], "title": n["name"], "artists": artists, "used_in": used,
                           "release_date": n["p"].get("release_date"), "isrc": n["p"].get("isrc"),
                           "usage": n["p"].get("usage_in_campaign")})
    R["songs"].sort(key=lambda r: (-len(r["used_in"]), r["title"]))

    # audience per talent (max followers across platforms, newest snapshot)
    aud = defaultdict(dict)
    for s in sorted(acc.snaps.values(), key=lambda s: s["as_of"]):
        a = acc.rows[s["account_id"]]
        aud[a["owner_id"]][a["platform"]] = s
    for tid, plats in aud.items():
        if tid in N:
            N[tid]["p"]["audience_max"] = max(s["followers"] for s in plats.values())
            N[tid]["p"]["audience_total"] = sum(s["followers"] for s in plats.values())
            for plat, s in plats.items():
                N[tid]["p"][f"{plat}_followers_latest"] = s["followers"]
                if s.get("engagement_rate_median") is not None:
                    N[tid]["p"][f"{plat}_engagement_rate"] = s["engagement_rate_median"]
    # roster status
    roster = {}
    for f in by_pred["REPRESENTED_BY"]:
        if f["o"] == "agency:wbt":
            roster[f["s"]] = f["p"].get("recency") or "unknown"
    for tid in roster:
        N[tid]["p"]["wbt_roster"] = roster[tid]

    # Q1 recommendations: explainable heuristic score
    talents = [n for n in N.values() if n["type"] == "talent"]
    fam_w: dict[str, Counter] = {}
    for f in by_pred["ABOUT"]:
        fam = N[f["o"]]["p"].get("family")
        if fam:
            fam_w.setdefault(f["s"], Counter())[fam] += f["p"].get("weight") or 0
    ers = {t["id"]: max([v for k, v in t["p"].items() if k.endswith("_engagement_rate")] or [0]) for t in talents}
    target_brands = [r["brand_id"] for r in R["brands"][:8]]
    for n in N.values():
        if n["type"] == "campaign" and n["p"].get("deep_dive"):
            target_brands += [f["o"] for f in by_pred["FOR_BRAND"] if f["s"] == n["id"] and f["o"].startswith("brand:")]
    recs = []
    for bid in dict.fromkeys(target_brands):
        b = N.get(bid)
        if not b or b["p"].get("same_as_brand_id"):
            continue
        cat, sub, grp = b["p"].get("category"), b["p"].get("subcategory"), b["p"].get("group_id") or bid
        fit_fams = CATEGORY_FIT.get(cat, [])
        tied = {t["s"] for t in ties if t["o"] == bid}
        cands = []
        for t in talents:
            if t["id"] in tied:
                continue
            tp = t["p"]
            reasons, blocked = [], None
            fw = fam_w.get(t["id"], Counter())
            tot = sum(fw.values())
            fit = sum(fw[f] for f in fit_fams) / tot if tot and fit_fams else 0.0
            if fit:
                reasons.append(f"topics fit {cat} ({', '.join(f for f in fit_fams if fw[f])})")
            audv = tp.get("audience_max") or 0
            aud_s = min(1.0, math.log10(audv) / 7) if audv > 1 else 0.0
            if audv:
                reasons.append(f"audience {audv:,}")
            exp = 0.0
            for tt in tie_by_talent.get(t["id"], []):
                ob = N[tt["o"]]["p"]
                if ob.get("subcategory") == sub and sub not in (None, "Unknown"):
                    if (ob.get("group_id") or tt["o"]) != grp:
                        if (tt["p"].get("year_max") or 0) >= 2025:
                            blocked = f"recent tie with competitor {N[tt['o']]['name']} ({tt['p'].get('year_max')})"
                        else:
                            exp = max(exp, 0.5)
                            reasons.append(f"past work with {N[tt['o']]['name']} (check exclusivity end)")
                    else:
                        exp = max(exp, 1.0)
                elif ob.get("category") == cat and cat:
                    exp = max(exp, 0.6)
                    reasons.append(f"has worked in {cat}: {N[tt['o']]['name']}")
            er = ers.get(t["id"]) or 0
            eng = min(1.0, er / 0.05)
            if er:
                reasons.append(f"engagement {er:.1%}")
            rost = 1.0 if tp.get("wbt_roster") == "current" else 0.4 if tp.get("wbt_roster") else 0.0
            if rost == 1.0:
                reasons.append("current WBT roster")
            score = round(0.35 * fit + 0.25 * aud_s + 0.15 * exp + 0.10 * eng + 0.15 * rost, 3)
            if blocked or score < 0.2:
                continue
            cands.append({"talent_id": t["id"], "talent": t["name"], "score": score, "fit": round(fit, 2),
                          "audience": audv or None, "experience": exp, "engagement": er or None, "reasons": reasons[:4]})
        cands.sort(key=lambda c: -c["score"])
        if cands:
            recs.append({"brand_id": bid, "brand": b["name"], "category": cat, "subcategory": sub,
                         "fit_families": fit_fams, "already_tied": len(tied), "candidates": cands[:5]})
    R["recommendations"] = recs

    # Q5 prospects: brands in the graph with no talent tie, competitors of current clients, contacts we know
    persons_at = defaultdict(list)
    for f in by_pred["WORKS_AT"]:
        persons_at[f["o"]].append({"id": f["s"], "name": name(f["s"]), "title": N[f["s"]]["p"].get("title") if f["s"] in N else None})
    # "untied" = no tie with a WBT talent (current or past roster); ties through other agencies' talents make a prospect
    tied_brands = {t["o"] for t in ties if N[t["s"]]["p"].get("wbt_roster")}
    pros = []
    for n in N.values():
        if n["type"] != "brand" or n["id"] in tied_brands or n["p"].get("same_as_brand_id"):
            continue
        why = []
        comp = [name(f["o"] if f["s"] == n["id"] else f["s"]) for f in by_pred["COMPETES_WITH"]
                if n["id"] in (f["s"], f["o"]) and (f["o"] if f["s"] == n["id"] else f["s"]) in tied_brands]
        if comp:
            why.append(f"competitor of {', '.join(sorted(set(comp))[:3])}")
        others = sorted({name(t["s"]) for t in ties if t["o"] == n["id"]})
        if others:
            why.append(f"works with {len(others)} non-WBT talents ({', '.join(others[:3])})")
        ags = [name(f["o"]) for f in by_pred["CLIENT_OF"] if f["s"] == n["id"]]
        if ags:
            why.append(f"client of {', '.join(ags)}")
        camps = [name(f["s"]) for f in by_pred["FOR_BRAND"] if f["o"] == n["id"]]
        if camps:
            why.append(f"ran {', '.join(camps[:2])}")
        group = n["p"].get("group_id")
        contacts = persons_at.get(n["id"], []) + (persons_at.get(group, []) if group else [])
        if why:
            pros.append({"brand_id": n["id"], "brand": n["name"], "category": n["p"].get("category"), "why": why,
                         "contacts": contacts[:3]})
    R["prospects"] = sorted(pros, key=lambda r: (-len(r["contacts"]), -len(r["why"]), r["brand"]))

    # Q9 market talents: not on the current WBT roster, sorted by audience
    R["market_talents"] = sorted(({"talent_id": t["id"], "talent": t["name"], "audience": t["p"].get("audience_max"),
                                   "roster": t["p"].get("wbt_roster") or "none", "niche": t["p"].get("niche"),
                                   "labels": [name(f["o"]) for f in by_pred["SIGNED_TO"] if f["s"] == t["id"]][:2]}
                                  for t in talents if t["p"].get("wbt_roster") != "current" and t["p"].get("audience_max")),
                                 key=lambda r: -(r["audience"] or 0))[:15]

    # Q10 confidence
    facts = [f for f in F.values() if not f["p"].get("derived")]
    R["confidence"] = {
        "facts": len(facts),
        "by_confidence": Counter(f["p"]["confidence"] for f in facts).most_common(),
        "with_period": sum(1 for f in facts if f["p"].get("valid_from")),
        "with_day_or_month": sum(1 for f in facts if f["p"].get("period_precision") in ("day", "month")),
        "multi_source": sum(1 for f in facts if f["p"]["n_sources"] > 1),
        "evidence_rows": sum(f["p"]["n_evidence"] for f in facts),
        "by_pred": sorted(([p, len(v), sum(1 for f in v if f["p"]["confidence"] == "high"),
                            sum(1 for f in v if f["p"].get("valid_from"))] for p, v in by_pred.items()
                           if v and not v[0]["p"].get("derived")), key=lambda r: -r[1]),
    }

    # campaigns with 8+ talents
    size = Counter(f["o"] for f in by_pred["PARTICIPATED_IN"] if f["s"].startswith("talent:"))
    nb = Counter(f["s"] for f in by_pred["FOR_BRAND"] if f["o"].startswith("brand:"))
    for cid, n in N.items():
        if n["type"] == "campaign":
            n["p"]["n_participants"] = size.get(cid, 0)
            n["p"]["n_brands"] = nb.get(cid, 0)
            n["p"]["is_group_campaign"] = size.get(cid, 0) >= 8
    R["groups"] = sorted(({"campaign_id": c, "campaign": name(c), "year": N[c]["p"].get("year"), "participants": k,
                           "brands": nb.get(c, 0)} for c, k in size.items() if k >= 8), key=lambda r: -r["participants"])

    # PageRank on talent–brand ties + collaborations
    pr_nodes = sorted({x for t in ties for x in (t["s"], t["o"])} | {x for f in by_pred["COLLABORATED_WITH"] for x in (f["s"], f["o"])})
    pr_edges = [(t["s"], t["o"], t["p"]["weight"]) for t in ties] + [(f["s"], f["o"], 0.5) for f in by_pred["COLLABORATED_WITH"]]
    pr, iters = pagerank(pr_nodes, pr_edges) if pr_nodes else ({}, 0)
    rank_t = sorted((n for n in pr if n.startswith("talent:")), key=lambda n: -pr[n])
    rank_b = sorted((n for n in pr if n.startswith("brand:")), key=lambda n: -pr[n])
    for i, n in enumerate(rank_t):
        N[n]["p"]["pagerank"], N[n]["p"]["pagerank_rank"] = round(pr[n], 3), i + 1
    for i, n in enumerate(rank_b):
        N[n]["p"]["pagerank"], N[n]["p"]["pagerank_rank"] = round(pr[n], 3), i + 1
    R["central_talents"] = [{"id": n, "name": name(n), "pagerank": round(pr[n], 3)} for n in rank_t[:10]]
    R["central_brands"] = [{"id": n, "name": name(n), "pagerank": round(pr[n], 3)} for n in rank_b[:8]]
    R["pagerank_run"] = {"iterations": iters, "nodes": len(pr_nodes), "edges": len(pr_edges)}

    R["gaps"] = data_gaps(kg, acc, contents, extra_gaps)
    return R


def data_gaps(kg: KG, acc: Accounts, contents: dict[str, dict], extra: list) -> list[dict]:
    N, F = kg.nodes, kg.facts
    rows = []
    has = defaultdict(set)
    for (s, pred, o) in F:
        has[s].add(pred)
        has[o].add(pred + "<")
    owners = {a["owner_id"] for a in acc.rows.values()}
    snapped = {acc.rows[s["account_id"]]["owner_id"] for s in acc.snaps.values()}
    ids_ext = {a["owner_id"] for a in acc.rows.values() if a.get("platform_id")}
    add = lambda eid, gap, pr, detail=None, q="": rows.append({"entity_id": eid, "entity_type": N[eid]["type"] if eid in N else "",  # noqa: E731
                                                               "name": N[eid]["name"] if eid in N else eid, "gap": gap,
                                                               "detail": detail, "priority": pr, "questions": q})
    for nid, n in N.items():
        t, p = n["type"], n["p"]
        if t == "talent":
            if not ({"BRAND_TIE", "PARTICIPATED_IN"} & has[nid]):
                add(nid, "no brand or campaign evidence", 1, None, "Q1")
            if nid not in owners:
                add(nid, "no social account", 2, None, "Q1 Q6")
            elif nid not in ids_ext:
                add(nid, "no external platform id", 2, "handles only: deduplication not safe", "Q10")
            if nid not in snapped:
                add(nid, "no audience snapshot", 2, None, "Q1 Q6")
            if "ABOUT" not in has[nid]:
                add(nid, "niche / topics unknown", 1, None, "Q1")
            add(nid, "price tier unknown", 2, "no rate card in the data", "Q1") if p.get("wbt_roster") == "current" else None
        elif t == "brand":
            if not p.get("category") or p.get("category") == "Unknown":
                add(nid, "brand category unknown", 1, None, "Q2 Q4")
            elif p.get("classification_needs_review"):
                add(nid, "classification to review", 3, f"{p.get('classification_source')}, {p.get('classification_confidence')} confidence", "Q2")
            if p.get("same_as_brand_id"):
                add(nid, "duplicate entity", 1, f"same as {p['same_as_brand_id']}", "Q3 Q10")
        elif t == "campaign":
            if not p.get("start_date"):
                add(nid, "campaign dates unknown", 2, p.get("period"), "Q2 Q7")
            if "FOR_BRAND" not in has[nid]:
                add(nid, "campaign without brand", 2, None, "Q3")
            if "PARTICIPATED_IN<" not in has[nid] and not p.get("is_competitor"):
                add(nid, "campaign without talents", 2, None, "Q1")
            if not p.get("kpis") and not p.get("is_competitor"):
                add(nid, "campaign KPIs / budget unknown", 3, None, "Q4")
        elif t == "deal":
            add(nid, "deal value and exclusivity unknown", 1, "public evidence only", "Q2 Q3")
        elif t == "agency" and not p.get("agency_type"):
            add(nid, "agency type unknown", 3, None, "Q5")
        elif t == "unclear":
            add(nid, "entity type unknown", 1, p.get("description"), "Q10")
        elif t == "song" and not p.get("isrc"):
            add(nid, "song without ISRC", 2, None, "Q8")
    for (s, pred, o), f in F.items():
        if pred == "WORKED_WITH" and f["p"].get("max_evidence_tier") == 1 and f["p"]["n_sources"] == 1:
            rows.append({"entity_id": f"{s}|{pred}|{o}", "entity_type": "fact", "name": f"{N[s]['name']} × {N[o]['name']}",
                         "gap": "collaboration only on an agency post", "detail": "find the talent's own disclosed post",
                         "priority": 2, "questions": "Q10"})
    for g in extra:
        rows.append({"entity_id": g["entity_id"], "entity_type": N[g["entity_id"]]["type"] if g["entity_id"] in N else "campaign research",
                     "name": N[g["entity_id"]]["name"] if g["entity_id"] in N else g["entity_id"], "gap": g["gap"],
                     "detail": g["detail"], "priority": g["priority"], "questions": g["questions"]})
    rows += [{"entity_id": f"model:{m}", "entity_type": "model", "name": m, "gap": "no data source yet", "detail": why,
              "priority": pr, "questions": q} for m, why, pr, q in (
        ("Pitch / Opportunity", "export the sales CRM or pitch sheets", 2, "Q5 Q7"),
        ("Contract value", "internal contracts / invoicing", 1, "Q3"),
        ("Audience demographics", "platform insights with talent consent, or a paid provider (aggregates only)", 2, "Q1"),
        ("Other agencies' rosters", "public agency sites, periodic collection", 3, "Q9"),
        ("Monthly graph snapshots", "scheduled rebuild + snapshot tables", 2, "Q6"))]
    return rows


# ------------------------------------------------------------------------------------- model coverage

MODEL = [  # node type, doc name, key properties checked for coverage, doc priority
    ("talent", "Talent", ["niche", "languages", "country", "status", "price_tier"], "P1"),
    ("account", "Account", ["platform_id", "verified_badge"], "P1"),
    ("audience", "AudienceSnapshot", ["followers", "engagement_rate_median", "avg_views", "demographics"], "P1"),
    ("brand", "Brand", ["category", "subcategory", "group_id"], "P1"),
    ("brand_group", "BrandGroup", [], "done"),
    ("category", "Category", ["level"], "P3"),
    ("deal", "Contract / Deal", ["deal_type", "start_date", "value", "exclusivity_category"], "P1"),
    ("campaign", "Campaign", ["start_date", "end_date", "objective", "kpis", "budget"], "P1"),
    ("content", "Content", ["publication_date", "views", "likes", "engagement_rate"], "P1"),
    ("pitch", "Pitch / Opportunity", ["result"], "P2"),
    ("person", "Person", ["title"], "P2"),
    ("agency", "Agency", ["agency_type"], "P2"),
    ("company", "Company / Label", ["subtype"], "P3"),
    ("song", "Song / Release", ["isrc", "release_date", "plays_or_views"], "P2"),
    ("event", "Event / Festival", ["start_date", "city"], "P3"),
    ("topic", "Topic / Niche", ["family"], "P1"),
    ("market", "Market / Location", ["iso"], "P2"),
    ("award", "Award (extra)", ["level"], "—"),
]


def coverage(kg: KG, acc: Accounts, contents: dict[str, dict]) -> list[dict]:
    out = []
    for t, label, props, prio in MODEL:
        if t == "account":
            items = [dict(p=a) for a in acc.rows.values()]
        elif t == "audience":
            items = [dict(p=s) for s in acc.snaps.values()]
        elif t == "content":
            items = [dict(p=c) for c in contents.values()]
        else:
            items = [n for n in kg.nodes.values() if n["type"] == t]
        fill = {k: sum(1 for i in items if i["p"].get(k) not in (None, "", [])) for k in props}
        n = len(items)
        avg = sum(fill.values()) / (len(props) * n) if n and props else (1.0 if n else 0.0)
        status = "missing" if n == 0 else "exists" if avg >= 0.6 else "partial"
        out.append({"type": t, "label": label, "count": n, "priority": prio, "status": status,
                    "fill": {k: round(v / n, 2) if n else 0 for k, v in fill.items()}})
    return out


# ------------------------------------------------------------------------------------- output tables

def cell(v: Any) -> Any:
    if isinstance(v, (list, tuple, set)):
        return "|".join(json.dumps(x, ensure_ascii=False) if isinstance(x, dict) else str(x) for x in v)
    if isinstance(v, dict):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, bool):
        return "true" if v else "false"
    return v


def write_csv(path: Path, rows: list[dict], first: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = list(first or [])
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: cell(v) for k, v in r.items()})


LABEL = {"talent": "Talent", "account": "Account", "audience": "AudienceSnapshot", "brand": "Brand", "brand_group": "BrandGroup",
         "category": "Category", "deal": "Contract", "campaign": "Campaign", "content": "Content", "person": "Person",
         "agency": "Agency", "company": "Company", "song": "Song", "event": "Event", "topic": "Topic", "market": "Market",
         "award": "Award", "unclear": "Unclear"}


def write_tables(kg: KG, acc: Accounts, contents: dict[str, dict], R: dict, sources: list) -> str:
    for old in (KG_DIR / "nodes").glob("*.csv"):
        old.unlink()
    for old in (KG_DIR / "edges").glob("*.csv"):
        old.unlink()
    by_type = defaultdict(list)
    for n in kg.nodes.values():
        by_type[n["type"]].append({"entity_id": n["id"], "entity_type": n["type"], "name": n["name"], **n["p"]})
    by_type["account"] = [{"entity_id": a["account_id"], "entity_type": "account", "name": f"{a['platform']} {a['handle']}", **a}
                          for a in acc.rows.values()]
    by_type["audience"] = [{"entity_id": s["snapshot_id"], "entity_type": "audience",
                            "name": f"{s['account_id']} @ {s['as_of']}", **s} for s in acc.snaps.values()]
    by_type["content"] = [{"entity_id": c["content_id"], "entity_type": "content",
                           "name": f"{c.get('platform')} {c.get('publication_date') or ''}".strip(), **c} for c in contents.values()]
    node_tables = []
    for t, rows in sorted(by_type.items()):
        write_csv(KG_DIR / "nodes" / f"{t}.csv", sorted(rows, key=lambda r: r["entity_id"]), ["entity_id", "entity_type", "name"])
        node_tables.append(t)
    known = {r["entity_id"]: t for t, rows in by_type.items() for r in rows}
    edges = defaultdict(list)
    ev_rows = []
    for (s, pred, o), f in kg.facts.items():
        if s not in known or o not in known:
            continue
        fid = f"{s}|{pred}|{o}"
        edges[(pred, known[s], known[o])].append({"fact_id": fid, "subject_id": s, "object_id": o, **f["p"]})
        for i, e in enumerate(f["ev"]):
            ev_rows.append({"evidence_id": f"{fid}#{i + 1}", "fact_id": fid, **e})
    for a in acc.rows.values():
        if a["owner_id"] in known:
            edges[("HAS_ACCOUNT", known[a["owner_id"]], "account")].append(
                {"fact_id": f"{a['owner_id']}|HAS_ACCOUNT|{a['account_id']}", "subject_id": a["owner_id"],
                 "object_id": a["account_id"], "status": a.get("status"), "human_verified": a.get("human_verified")})
    for s in acc.snaps.values():
        edges[("HAS_AUDIENCE", "account", "audience")].append(
            {"fact_id": f"{s['account_id']}|HAS_AUDIENCE|{s['snapshot_id']}", "subject_id": s["account_id"],
             "object_id": s["snapshot_id"], "as_of": s["as_of"]})
    edge_tables = []
    pred_cols: dict[str, list[str]] = defaultdict(lambda: ["fact_id", "subject_id", "object_id"])
    for (pred, _, _), rows in edges.items():  # one label = one property set in BigQuery: same columns per predicate
        for r in rows:
            for k in r:
                if k not in pred_cols[pred]:
                    pred_cols[pred].append(k)
    for (pred, st, ot), rows in sorted(edges.items()):
        fn = f"{pred.lower()}__{st}__{ot}"
        write_csv(KG_DIR / "edges" / f"{fn}.csv", rows, pred_cols[pred])
        edge_tables.append((fn, pred, st, ot, len(rows)))
    write_csv(KG_DIR / "kg3_evidence.csv", ev_rows, ["evidence_id", "fact_id"])
    write_csv(KG_DIR / "kg3_data_gaps.csv", R["gaps"], ["priority", "entity_type", "entity_id", "name", "gap"])
    write_csv(KG_DIR / "kg3_sources.csv", sources)
    ddl = (f"-- Generated by graph3/scripts/build_kg3.py. Load the CSVs first (graph3/scripts/kg3_bq.py).\n"
           f"CREATE OR REPLACE PROPERTY GRAPH {GRAPH}\n  NODE TABLES (\n    "
           + ",\n    ".join(f"kg3_n_{t} AS {LABEL.get(t, t.title())} KEY (entity_id)\n      LABEL {LABEL.get(t, t.title())} "
                            f"PROPERTIES ALL COLUMNS\n      LABEL Entity PROPERTIES (entity_id, entity_type, name)"
                            for t in node_tables)
           + "\n  )\n  EDGE TABLES (\n    "
           + ",\n    ".join(f"kg3_e_{fn} AS {pred.title().replace('_', '')}_{st}_{ot} KEY (fact_id)\n"
                            f"      SOURCE KEY (subject_id) REFERENCES {LABEL.get(st, st.title())} (entity_id)\n"
                            f"      DESTINATION KEY (object_id) REFERENCES {LABEL.get(ot, ot.title())} (entity_id)\n"
                            f"      LABEL {pred} PROPERTIES ALL COLUMNS"
                            for fn, pred, st, ot, _ in edge_tables)
           + "\n  );\n")
    (KG_DIR / "create_property_graph.sql").write_text(ddl, encoding="utf-8")
    log(f"tables: {len(node_tables)} node, {len(edge_tables)} edge, {len(ev_rows)} evidence rows → {KG_DIR.relative_to(PROJECT)}")
    return ddl


# ---------------------------------------------------------------------------------------- GQL shown on the page

G = GRAPH
QUERIES = [
    ("brands", "Brands ranked by weighted ties", "BRAND_TIE = direct deal (1.0 disclosed / 0.5 otherwise) + Σ 1/participants per campaign.",
     f"""GRAPH {G}
MATCH (t:Talent)-[x:BRAND_TIE]->(b:Brand)
RETURN b.entity_id AS brand_id, b.name AS brand, COUNT(*) AS talents, ROUND(SUM(x.weight), 2) AS weighted,
  COUNTIF(x.direct) AS direct
GROUP BY brand_id, brand ORDER BY weighted DESC LIMIT 12"""),
    ("talents", "Talents ranked by weighted brand ties", "Same weights, summed per talent.",
     f"""GRAPH {G}
MATCH (t:Talent)-[x:BRAND_TIE]->(b:Brand)
RETURN t.entity_id AS talent_id, t.name AS talent, COUNT(*) AS brands, ROUND(SUM(x.weight), 2) AS weighted
GROUP BY talent_id, talent ORDER BY weighted DESC LIMIT 10"""),
    ("conflicts", "Q2 · Exclusivity conflicts with dates", "Two ties of one talent to brands of the same subcategory and different owner groups; "
     "timing compares valid_from / valid_to of the two ties (day or month precision when the evidence has it).",
     f"""GRAPH {G}
MATCH (b1:Brand)<-[e1:BRAND_TIE]-(t:Talent)-[e2:BRAND_TIE]->(b2:Brand)
WHERE b1.subcategory = b2.subcategory AND b1.entity_id < b2.entity_id
  AND COALESCE(b1.group_id, b1.entity_id) != COALESCE(b2.group_id, b2.entity_id)
RETURN t.name AS talent, b1.name AS brand_1, e1.valid_from AS from_1, e1.valid_to AS to_1,
  b2.name AS brand_2, e2.valid_from AS from_2, e2.valid_to AS to_2,
  CASE WHEN GREATEST(e1.valid_from, e2.valid_from) <= LEAST(e1.valid_to, e2.valid_to) THEN 'overlapping'
       ELSE 'separate' END AS timing"""),
    ("revenue", "Q3 · Deals and their value", "Contract nodes exist from public evidence; value stays NULL until internal contracts are loaded.",
     f"""GRAPH {G}
MATCH (t:Talent)-[:HAS_CONTRACT]->(d:Contract)-[:CONTRACT_FOR]->(b:Brand)-[:IN_GROUP]->(g:BrandGroup)
RETURN g.name AS grp, COUNT(d) AS deals, SUM(d.value) AS revenue, COUNTIF(d.value IS NULL) AS without_value
GROUP BY grp ORDER BY deals DESC"""),
    ("content_perf", "Q4 · Content performance per brand category", "Engagement rate = (likes + comments + shares) / followers of the "
     "account at crawl time; lift = post ER / the talent's median ER on that platform.",
     f"""GRAPH {G}
MATCH (t:Talent)-[:CREATED]->(c:Content)-[p:PROMOTES]->(b:Brand)-[:IN_CATEGORY]->(:Category)-[:SUBCATEGORY_OF]->(k:Category)
RETURN k.name AS category, COUNT(c) AS posts, COUNTIF(p.promotion_type = 'paid') AS paid,
  APPROX_QUANTILES(c.engagement_rate, 2)[OFFSET(1)] AS median_er
GROUP BY category ORDER BY posts DESC"""),
    ("prospects", "Q5 · Brands to approach and through whom", "Brands with no talent tie that compete with a client, use an agency, "
     "or ran a campaign; contacts via WORKS_AT on the brand or its group.",
     f"""GRAPH {G}
MATCH (b:Brand)-[:COMPETES_WITH]-(c:Brand)<-[:BRAND_TIE]-(:Talent)
WHERE NOT EXISTS {{ MATCH (b)<-[:BRAND_TIE]-(:Talent) }}
OPTIONAL MATCH (p:Person)-[w:WORKS_AT]->(b)
RETURN b.name AS prospect, ARRAY_AGG(DISTINCT c.name) AS competes_with, ARRAY_AGG(DISTINCT p.name) AS contacts
GROUP BY prospect"""),
    ("momentum", "Q6 · Momentum", "Audience growth needs two snapshots at least 20 days apart; content momentum compares median views "
     "(likes when views are missing) of the last 90 days with the 275 days before.",
     f"""GRAPH {G}
MATCH (t:Talent)-[:HAS_ACCOUNT]->(a:Account)-[:HAS_AUDIENCE]->(s:AudienceSnapshot)
RETURN t.name AS talent, a.platform AS platform, ARRAY_AGG(STRUCT(s.as_of, s.followers) ORDER BY s.as_of) AS series
GROUP BY talent, platform"""),
    ("churn", "Q7 · Brands at risk", "Brands whose newest tie ended 12+ months ago, and agency clients with no talent activity.",
     f"""GRAPH {G}
MATCH (t:Talent)-[x:BRAND_TIE]->(b:Brand)
RETURN b.name AS brand, MAX(x.valid_to) AS last_activity,
  DATE_DIFF(CURRENT_DATE(), MAX(x.valid_to), MONTH) AS months_since
GROUP BY brand HAVING months_since >= 12 ORDER BY months_since DESC"""),
    ("songs", "Q8 · Songs used in campaigns", "Song nodes from the campaign deep-dives: PERFORMS (role) and USED_IN.",
     f"""GRAPH {G}
MATCH (t:Talent)-[p:PERFORMS]->(s:Song)-[u:USED_IN]->(c:Campaign)
RETURN s.name AS song, ARRAY_AGG(DISTINCT CONCAT(t.name, ' (', p.role, ')')) AS artists, c.name AS campaign, u.role AS usage
GROUP BY song, campaign, usage"""),
    ("recommendations", "Q1 · Talents to propose to a brand", "Heuristic v0: 0.35 topic fit with the brand category + 0.25 audience "
     "(log) + 0.15 experience in the category + 0.10 engagement + 0.15 current roster; recent ties with a competitor exclude.",
     f"""GRAPH {G}
MATCH (t:Talent)-[a:ABOUT]->(:Topic)-[:SUBTOPIC_OF]->(f:Topic)
WHERE f.name IN UNNEST(@fit_families)
  AND NOT EXISTS {{ MATCH (t)-[:BRAND_TIE]->(:Brand {{entity_id: @brand_id}}) }}
RETURN t.name AS talent, SUM(a.weight) AS topic_fit, ANY_VALUE(t.audience_max) AS audience
GROUP BY talent ORDER BY topic_fit DESC, audience DESC LIMIT 5"""),
    ("confidence", "Q10 · How sure is an answer", "Every fact carries valid_from / valid_to, confidence (high / medium / low), "
     "n_sources and its evidence rows in kg3_evidence.",
     f"""GRAPH {G}
MATCH (a)-[e]->(b)
RETURN LABELS(e)[OFFSET(0)] AS predicate, COUNT(*) AS facts, COUNTIF(e.confidence = 'high') AS high,
  COUNTIF(e.valid_from IS NOT NULL) AS with_period
GROUP BY predicate ORDER BY facts DESC"""),
    ("gaps", "Data gaps", "kg3_data_gaps: one row per missing piece; priority 1 blocks an analysis.",
     """SELECT priority, entity_type, gap, COUNT(*) AS n FROM kg3_data_gaps GROUP BY 1, 2, 3 ORDER BY priority, n DESC"""),
]


# ------------------------------------------------------------------------------------------------- page

PAGE_TYPES = {"talent", "brand", "brand_group", "category", "campaign", "deal", "content", "song", "event", "person",
              "agency", "company", "topic", "market", "award", "unclear"}


def compact(d: dict) -> dict:
    return {k: v for k, v in d.items() if v is not None and v != [] and v != ""}


def page_payload(kg: KG, acc: Accounts, contents: dict[str, dict], R: dict, ddl: str, pics: dict, cov: list,
                 unresolved: list) -> dict:
    # content on the page: only brand- or campaign-linked posts (all posts are in nodes/content.csv)
    linked = {s for (s, pred, o) in kg.facts if pred in ("PROMOTES", "PART_OF_CAMPAIGN", "FEATURES") and s.startswith("content:")}
    linked |= {o for (s, pred, o) in kg.facts if pred == "USED_IN" and o.startswith("content:")}
    for cid in linked:
        c = contents.get(cid, {})
        creator = kg.nodes.get(c.get("creator_id") or "", {}).get("name", "")
        label = f"{creator} · {c.get('platform', '')} {c.get('publication_date') or ''}".strip(" ·")
        kg.node(cid, "content", label, **{k: c.get(k) for k in ("platform", "url", "publication_date", "format", "caption",
                                                               "views", "likes", "comments", "shares", "engagement_rate",
                                                               "paid_flag", "ad_disclosure", "relation")})
    nodes = [{"id": n["id"], "type": n["type"], "name": n["name"], "p": compact(n["p"])} for n in kg.nodes.values()
             if n["type"] in PAGE_TYPES and (n["type"] != "content" or n["id"] in linked)]
    ids = {n["id"] for n in nodes}
    edges, evidence = [], {}
    for (s, pred, o), f in kg.facts.items():
        if s in ids and o in ids:
            edges.append({"s": s, "o": o, "pred": pred, "p": compact(f["p"])})
            if f["ev"]:
                evidence[f"{s}|{pred}|{o}"] = [compact({k: e.get(k) for k in ("evidence_level", "evidence_type", "role", "platform",
                                                                              "valid_from", "valid_to", "source_url", "checked_at",
                                                                              "note", "origin")}) for e in f["ev"]]
    accounts, audience = defaultdict(list), defaultdict(list)
    for a in acc.rows.values():
        if a["owner_id"] in ids:
            accounts[a["owner_id"]].append(compact({"platform": a["platform"], "handle": a["handle"], "url": a.get("url"),
                                                    "platform_id": a.get("platform_id"), "status": a.get("status"),
                                                    "human_verified": a.get("human_verified"), "source": a.get("how") or a.get("found_via")}))
    for s in sorted(acc.snaps.values(), key=lambda s: s["as_of"]):
        a = acc.rows[s["account_id"]]
        if a["owner_id"] in ids:
            audience[a["owner_id"]].append(compact({"platform": a["platform"], "as_of": s["as_of"], "followers": s["followers"],
                                                    "er": s.get("engagement_rate_median"), "avg_views": s.get("avg_views"),
                                                    "source": s["source"]}))
    sample = next((e for e in edges if e["pred"] == "BRAND_TIE"), None)
    return {
        "meta": {"graph": GRAPH, "engine": "offline build (Python) · BigQuery DDL generated", "generated_at": datetime.now(UTC).isoformat(),
                 "as_of": TODAY.isoformat(),
                 "inputs": ["data_talents/graph", "data_talents/work/talents", "data_talents/collected", "data_talents/sources",
                            "data_campaigns", "graph/data/wbt"],
                 "totals": {"nodes_all": len(kg.nodes) + len(acc.rows) + len(acc.snaps) + len(contents) - len(linked),
                            "facts_all": len(kg.facts), "accounts": len(acc.rows), "snapshots": len(acc.snaps),
                            "content_all": len(contents)}},
        "nodes": nodes, "edges": edges, "evidence": evidence, "accounts": accounts, "audience": audience, "pics": pics,
        "results": R, "coverage": cov, "unresolved": unresolved, "ddl": ddl, "sample": {"edge": sample},
        "queries": [{"key": k, "title": t, "about": a, "sql": s} for k, t, a, s in QUERIES],
    }


def render(template: Path, data_path: Path, out: Path) -> None:
    blob = data_path.read_text(encoding="utf-8").replace("</", "<\\/")
    out.write_text(template.read_text(encoding="utf-8").replace("__DATA__", blob), encoding="utf-8")
    log(f"wrote {out.relative_to(PROJECT)} ({out.stat().st_size // 1024} KB)")


# ------------------------------------------------------------------------------------------------- main

def build() -> dict:
    kg, acc = KG(), Accounts()
    contents: dict[str, dict] = {}
    gaps, sources, deals = [], [], {}
    ctx = load_talent_graph(kg)
    resolve = talent_resolver(kg, ctx)

    def resolve_brand(name: str | None) -> str | None:
        return resolve(name, "brand")

    load_accounts(kg, acc, resolve)
    load_campaign_sources(kg, ctx)
    load_campaign_folders(kg, acc, contents, ctx, gaps, sources, deals)
    # content ids used inside relationships.csv may be folder ids: re-point them at the URL-based id
    for alias, cid in ctx.get("content_alias", {}).items():
        for (s, pred, o) in list(kg.facts):
            if alias in (s, o):
                f = kg.facts.pop((s, pred, o))
                for e in f["ev"]:
                    kg.fact(cid if s == alias else s, pred, cid if o == alias else o, e, **f["p"])
    apply_brand_seed(kg)
    add_categories(kg)
    matcher = BrandMatcher(kg)
    load_bundles(kg, acc, contents, matcher)
    load_social_evidence(kg, acc, contents, resolve, resolve_brand)
    unresolved_handles: Counter = Counter()
    ctx["agencies"] = load_agency_accounts(kg, acc, contents, ctx, matcher, unresolved_handles)
    ctx["unresolved_handles"] = unresolved_handles
    add_topics(kg)
    add_markets(kg, acc)
    pics = add_follows(kg)
    add_ig_profiles(kg, acc, pics)
    add_collaborations(kg, acc, contents)
    add_deals(kg, deals)
    # drop facts whose ends were never declared as nodes (content handled separately)
    for (s, pred, o) in list(kg.facts):
        for x in (s, o):
            if x not in kg.nodes and not x.startswith(("content:", "account:")):
                t = ntype(x)
                kg.node(x, t if t in PAGE_TYPES else "unclear", None, note="referenced by a relation, not described in any entity table")
    rollup(kg)
    periods = campaign_periods(kg)
    brand_ties(kg, periods)
    derived_competition(kg)
    rollup(kg)  # the derived COMPETES_WITH facts carry analyst evidence: give them the common properties
    R = indicators(kg, acc, contents, gaps)
    R["agency_rosters"] = agency_panel(kg, ctx)
    for (a, h), n in ctx.get("unresolved_handles", Counter()).most_common():
        if n >= 2:
            R["gaps"].append({"entity_id": f"handle:{h}", "entity_type": "instagram handle", "name": "@" + h,
                              "gap": "handle tagged by an agency, not identified", "detail": f"{a}, {n} posts: brand, venue or person?",
                              "priority": 3, "questions": "Q5 Q9"})
    cov = coverage(kg, acc, contents)
    ddl = write_tables(kg, acc, contents, R, sources)
    payload = page_payload(kg, acc, contents, R, ddl, pics, cov, ctx["unresolved"])
    c = Counter(n["type"] for n in kg.nodes.values())
    log("nodes: " + ", ".join(f"{k} {v}" for k, v in c.most_common()) + f"; accounts {len(acc.rows)}, snapshots {len(acc.snaps)}, content {len(contents)}")
    log("facts: " + ", ".join(f"{k} {v}" for k, v in Counter(p for (_, p, _) in kg.facts).most_common()))
    return payload


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    ap.add_argument("--template", type=Path, default=TEMPLATE)
    ap.add_argument("--render-only", action="store_true", help="skip the build, use the saved JSON")
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    data_path = args.out_dir / "kg_graph.json"
    if not args.render_only:
        payload = build()
        data_path.write_text(json.dumps(payload, ensure_ascii=False, default=str), encoding="utf-8")
        log(f"wrote {data_path.relative_to(PROJECT)} ({data_path.stat().st_size // 1024} KB)")
    if args.template.exists():
        render(args.template, data_path, args.out_dir / "index.html")
    else:
        log(f"template {args.template} missing: page not rendered")


if __name__ == "__main__":
    main()
