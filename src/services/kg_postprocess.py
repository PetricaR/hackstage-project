"""
Post-processing of Deep Research tables before they go into the talent knowledge graph.

Runs automatically after every research run (see campaign_research_service.save_outputs)
and can be re-run by hand:  python pipelines/campaign_research/run_campaign_research.py --campaign-id X --postprocess

Input:  <campaign>/research_run/raw_tables/*.csv   (agent output, never modified)
Output: <campaign>/data/*.csv                       (clean tables)
        <campaign>/research_run/id_mapping.csv      (agent ID -> graph ID)
        <campaign>/research_run/excluded_rows.csv   (rows removed, with reason)
        <campaign>/research_run/quality_report.md   (what was changed and what is left)

Steps:
  1. Repair CSV shape (extra evidence_type column, or rows that cannot be repaired).
  2. Map agent IDs to existing graph IDs (campaign_key, names, aliases, legal suffixes).
  3. Downgrade CONFIRMED facts that rest on third-party trackers to UNVERIFIED.
  4. Drop rows that do not belong in the graph (company turnover as campaign
     financials, content without a URL).
  5. Enrich from the graph: verified accounts, Instagram followers, representation,
     label and other brand partnerships of the campaign's talents.
  6. Add entity rows for every ID that is referenced but not defined.
"""
from __future__ import annotations

import csv
import io
import json
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from services import paths
from services.youtube_check import load_cache, video_id

PROJECT_ROOT = paths.ROOT
GRAPH_JSON = paths.GRAPH / "wbt" / "kg_bq" / "kg_graph.json"
SOCIAL_CSV = paths.GRAPH_V1 / "wbt" / "wbt_talent_social.csv"
GRAPH_REF = "internal:data/graph/wbt/kg_bq/kg_graph.json"
MMB_CSV = paths.CAMPAIGNS / "mmb_2026_awards.csv"  # official winners + shortlist
MMB_URL = "https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/"
MMB_DATE = "2026-11-10"
LABEL_ID, MGMT_ID = "company:global-records", "agency:wbt"
# Same company under two prefixes in different campaigns: keep one ID.
ID_ALIASES = {"agency:loops-production": "company:loops-production", "agency:loops": "company:loops-production",
              # Global Talent United is WBT's former name: one agency, one ID.
              "agency:global-talent-united": "agency:wbt", "agency:gtu": "agency:wbt",
              # The MMB / press "UM" is UM Romania (Universal McCann), not McCann.
              "agency:um": "agency:um-romania", "agency:universal-mccann": "agency:um-romania"}
PLATFORM_ID_RE = {"youtube": re.compile(r"UC[\w-]{22}"), "spotify": re.compile(r"[A-Za-z0-9]{22}")}
# Crew roles in video credits: the person worked on the shoot, not necessarily for the production company.
CREW_RE = re.compile(r"\b(dop|director of photography|1st ad|assistant director|gaffer|key grip|focus puller|photographer|"
                     r"styl(ing|ist)|make-?up|hair|editor|colou?rist|costume|set design|casting)", re.I)
SONG_LINK_RE = {
    "youtube_url": re.compile(r"//((www|m|music)\.)?(youtube\.com/(watch\?|shorts/|playlist\?|embed/|live/)|youtu\.be/)", re.I),
    "spotify_url": re.compile(r"//open\.spotify\.com/(intl-\w+/)?(track|album)/[A-Za-z0-9]{22}(?![A-Za-z0-9.])"),
}
WBT_URL_RE = re.compile(r"//(www\.)?(wbt\.ro|globaltalentunited\.com)", re.I)
SOCIAL_REF = "internal:graph/data/wbt/wbt_talent_social.csv"

U = "UNKNOWN"
RAW_SUBDIR = "research_run/raw_tables"
DATA_SUBDIR = "data"
RUN_SUBDIR = "research_run"

EVIDENCE_TYPES = {
    "official_rules", "brand_site", "agency_portfolio", "award_credit", "press_release", "trade_press",
    "news", "talent_post", "brand_post", "ad_library", "music_platform", "company_register",
    "third_party_tracker", "other",
}
TRACKER_DOMAINS = (
    "hypeauditor.", "chartmetric.", "socialblade.", "kworb.", "soundcharts.", "favikon.", "infludata.",
    "vidiq.", "songstats.", "noxinfluencer.", "starngage.", "modash.", "speakrj.", "playboard.",
)
ID_PREFIXES = ("unclear", "talent", "brand", "group", "agency", "company", "campaign", "event", "festival", "content",
               "song", "person", "account", "award", "market")
ID_RE = re.compile(r"(?<![\w-])((?:%s):[A-Za-z0-9._:-]*[A-Za-z0-9_])" % "|".join(ID_PREFIXES))
LEGAL_RE = re.compile(r"\b(s\.?\s?r\.?\s?l\.?|s\.?\s?a\.?|ltd\.?|llc|gmbh|inc\.?|plc|ag|sa)\b", re.I)
PROFILE_URL_RE = re.compile(
    r"youtube\.com/(channel/|c/|user/|@[^/?#]+/?$)|instagram\.com/[^/?#]+/?$|tiktok\.com/@[^/?#]+/?$|facebook\.com/[^/?#]+/?$",
    re.I)
GALA_RE = re.compile(r"award|gala|ceremon|premii|awards show", re.I)
SEARCH_URL_RE = re.compile(r"/search\?|/results\?search_query=|[?&]q=", re.I)
TURNOVER_RE = re.compile(r"turnover|cifr[aă] de afaceri|net profit|profit net|revenue|venituri", re.I)

# agent entity_type -> graph node types that may represent the same thing
TYPE_MAP = {
    "talent": {"talent"}, "brand": {"brand"}, "brandgroup": {"brand_group"},
    "agency": {"agency", "company"}, "company": {"company", "agency"}, "campaign": {"campaign"},
    "event": {"festival", "event"},
}
PREFIX_TYPE = {"talent": "Talent", "brand": "Brand", "group": "BrandGroup", "agency": "Agency",
               "company": "Company", "campaign": "Campaign", "festival": "Event", "event": "Event",
               "song": "Song", "person": "Person", "award": "Award", "market": "Market"}
GRAPH_TYPE_TO_ENTITY = {"talent": "Talent", "brand": "Brand", "brand_group": "BrandGroup", "agency": "Agency",
                        "company": "Company", "campaign": "Campaign", "festival": "Event", "event": "Event"}

# Canonical headers (must match the prompt appendix). Used to add missing columns.
SCHEMA = {
    "entities.csv": ["entity_id", "name", "entity_type", "subtype", "aliases", "description", "country", "city",
                     "website", "category", "subcategory", "parent_group_id", "external_ids", "campaign_role",
                     "evidence_url", "evidence_type", "confidence"],
    "relationships.csv": ["source_id", "relationship_type", "target_id", "role", "properties", "campaign_id",
                          "valid_from", "valid_to", "evidence_url", "evidence_type", "confidence", "notes"],
    "accounts.csv": ["account_id", "owner_id", "platform", "handle", "url", "platform_id", "verified", "followers",
                     "followers_observed_at", "metric_source", "evidence_url"],
    "talent_brand_history.csv": ["talent_id", "brand_id", "brand_name", "brand_category", "brand_subcategory",
                                 "parent_group_id", "partnership_type", "campaign_name", "start_date", "end_date",
                                 "is_competitor_of_campaign_brand", "overlaps_campaign_period", "evidence_url",
                                 "evidence_type", "confidence"],
}


# ── CSV helpers ─────────────────────────────────────────────────────────────


@dataclass
class Table:
    header: List[str]
    rows: List[Dict[str, str]] = field(default_factory=list)

    def col(self, name: str) -> bool:
        return name in self.header

    def add_column(self, name: str, before: Optional[str] = None, default: str = U) -> None:
        if name in self.header:
            return
        idx = self.header.index(before) if before and before in self.header else len(self.header)
        self.header.insert(idx, name)
        for r in self.rows:
            r.setdefault(name, default)


@dataclass
class Report:
    shape: List[str] = field(default_factory=list)
    mapping: List[Tuple[str, str, str]] = field(default_factory=list)  # old, new, how
    downgraded: List[str] = field(default_factory=list)
    excluded: List[Tuple[str, str, str]] = field(default_factory=list)  # table, reason, row json
    enriched: List[str] = field(default_factory=list)
    added_entities: List[str] = field(default_factory=list)
    unresolved: List[str] = field(default_factory=list)
    youtube: List[str] = field(default_factory=list)


def _blank(v: Optional[str]) -> bool:
    return v is None or str(v).strip() in ("", U, "N/A", "None", "null")


def read_table(text: str, name: str, report: Report) -> Table:
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        return Table([])
    header = [h.strip() for h in rows[0]]
    body = [r for r in rows[1:] if any(c.strip() for c in r)]
    width = len(header)
    bad = [r for r in body if len(r) != width]
    # Typical agent error: an evidence_type value inserted before confidence without a header column.
    if bad and "evidence_type" not in header and "confidence" in header:
        ci = header.index("confidence")
        if all(len(r) == width + 1 and r[ci].strip() in EVIDENCE_TYPES for r in bad):
            header.insert(ci, "evidence_type")
            body = [r if len(r) == width + 1 else r[:ci] + [U] + r[ci:] for r in body]
            report.shape.append(f"{name}: added missing `evidence_type` column ({len(bad)} rows had it)")
            width += 1
            bad = []
    table = Table(header)
    for r in body:
        if len(r) != width:
            report.excluded.append((name, f"row has {len(r)} fields, header {width}", json.dumps(r, ensure_ascii=False)))
            continue
        table.rows.append({h: (v.strip() if v.strip() else U) for h, v in zip(header, r)})
    if name in SCHEMA:
        for i, col in enumerate(SCHEMA[name]):
            if col not in table.header:
                table.add_column(col, before=SCHEMA[name][i + 1] if i + 1 < len(SCHEMA[name]) else None)
                report.shape.append(f"{name}: added missing column `{col}`")
    return table


def write_table(path: Path, table: Table) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(table.header)
        for r in table.rows:
            w.writerow([r.get(h, U) if not _blank(r.get(h)) else U for h in table.header])


def load_tables(directory: Path, report: Optional[Report] = None) -> Dict[str, Table]:
    report = report or Report()
    return {p.name: read_table(p.read_text(encoding="utf-8"), p.name, report)
            for p in sorted(directory.glob("*.csv"))}


def save_tables(directory: Path, tables: Dict[str, Table]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for name, t in tables.items():
        write_table(directory / name, t)


# ── Graph index ─────────────────────────────────────────────────────────────


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = LEGAL_RE.sub(" ", s.replace("&", " and "))
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def slug(s: str) -> str:
    return normalize(s).replace(" ", "-")


# A news archive, author or tag listing page is not evidence of anything on it (".../page/78/", ".../author/x/page/156").
LISTING_URL_RE = re.compile(r"/(?:page/\d+|author/[^/]+|tag/[^/]+|category/[^/]+)/?$", re.I)
# Graph evidence that cannot carry a brand partnership alone: a tag or mention (L4), a name match (L2), a single unverified source.
WEAK_PARTNERSHIP_LEVELS = ("L4", "L2", "UNVERIFIED")


class GraphIndex:
    def __init__(self, path: Path = GRAPH_JSON, social_csv: Path = SOCIAL_CSV):
        self.ok = path.exists()
        self.nodes: Dict[str, dict] = {}
        self.edges: List[dict] = []
        self.evidence: Dict[str, List[dict]] = {}
        self.accounts: Dict[str, List[dict]] = {}
        self.keys: Dict[str, set] = {}
        self.social: Dict[str, dict] = {}
        if not self.ok:
            return
        g = json.loads(path.read_text(encoding="utf-8"))
        self.nodes = {n["id"]: n for n in g.get("nodes", [])}
        self.edges = g.get("edges", [])
        self.evidence = g.get("evidence", {}) if isinstance(g.get("evidence"), dict) else {}
        self.accounts = g.get("accounts", {}) if isinstance(g.get("accounts"), dict) else {}
        for nid, n in self.nodes.items():
            names = [n.get("name", ""), nid.split(":", 1)[1].replace("-", " ")]
            names += (n.get("p") or {}).get("aliases") or []
            for k in {normalize(x) for x in names if x}:
                if k:
                    self.keys.setdefault(k, set()).add(nid)
        self.social_by_name: Dict[str, dict] = {}
        if social_csv.exists():
            for r in csv.DictReader(open(social_csv, encoding="utf-8")):
                if r.get("instagram_handle"):
                    self.social[r["instagram_handle"].lstrip("@").lower()] = r
                    self.social_by_name[normalize(r.get("stage_name", ""))] = r

    def campaign_by_key(self, campaign_key: str) -> Optional[str]:
        for nid, n in self.nodes.items():
            if n.get("type") == "campaign" and (n.get("p") or {}).get("campaign_key") == campaign_key:
                return nid
        return None

    def match(self, names: Iterable[str], entity_type: str) -> Optional[str]:
        allowed = TYPE_MAP.get(entity_type.lower().replace(" ", ""), set())
        if not allowed:
            return None
        found = set()
        for name in names:
            for nid in self.keys.get(normalize(name), ()):
                if self.nodes[nid].get("type") in allowed:
                    found.add(nid)
        return found.pop() if len(found) == 1 else None

    def out_edges(self, nid: str, preds: Iterable[str]) -> List[dict]:
        preds = set(preds)
        return [e for e in self.edges if e["s"] == nid and e["pred"] in preds]

    def independent(self, e: dict, campaign_key: str, weak: tuple = ()) -> Optional[dict]:
        """The edge backed only by evidence this campaign may reuse, or None.

        The graph is also built from data/campaigns, so an edge may come from this very campaign (it would confirm
        itself) or from one whose sources nobody checked yet (no research_run/curate_data.py). `weak` lists evidence
        levels that are not enough on their own (e.g. a tag or mention is not a partnership)."""
        lst = self.evidence.get(f"{e['s']}|{e['pred']}|{e['o']}") or []
        def ok(x):
            if (weak and (x.get("evidence_level") or "").startswith(weak)) or LISTING_URL_RE.search(x.get("source_url") or ""):
                return False
            m = re.match(r"data(?:_|/)campaigns/([^/]+)", x.get("origin") or "")
            return not m or (m.group(1) != campaign_key and (paths.CAMPAIGNS / m.group(1) / "research_run" / "curate_data.py").exists())
        good = [x for x in lst if ok(x)]
        if lst and not good:
            return None
        p = dict(e.get("p") or {})
        if len(good) < len(lst):  # the edge's period also covers the evidence left out
            p.update(valid_from=min((x["valid_from"] for x in good if x.get("valid_from")), default=None),
                     valid_to=max((x["valid_to"] for x in good if x.get("valid_to")), default=None), year_min=None, year_max=None)
        return {**e, "p": p, "ev": good[0] if good else {}}

    def first_evidence(self, e: dict) -> dict:
        lst = self.evidence.get(f"{e['s']}|{e['pred']}|{e['o']}") or []
        return lst[0] if lst else {}

    def entity_row(self, nid: str) -> Dict[str, str]:
        n = self.nodes[nid]
        p = n.get("p") or {}
        return {
            "entity_id": nid, "name": n.get("name", U), "entity_type": GRAPH_TYPE_TO_ENTITY.get(n.get("type"), "Other"),
            "subtype": U, "aliases": "; ".join(p.get("aliases") or []) or U,
            "description": p.get("description") or "Existing graph node", "country": U, "city": U,
            "website": p.get("website") or U, "category": p.get("category") or U,
            "subcategory": p.get("subcategory") or U, "parent_group_id": p.get("group_id") or U,
            "external_ids": U, "campaign_role": U, "evidence_url": GRAPH_REF, "evidence_type": "other",
            "confidence": "CONFIRMED",
        }


# ── Prompt support: known graph entities ────────────────────────────────────


def _known_entities(campaign_key: str, graph: Optional[GraphIndex] = None) -> Tuple[Optional[str], str]:
    """(graph campaign id or None, markdown list of existing IDs the agent must reuse)."""
    graph = graph or GraphIndex()
    if not graph.ok:
        return None, "(graph not available)"
    cid = graph.campaign_by_key(campaign_key)
    ids = set()
    if cid:
        ids.add(cid)
        for e in graph.edges:
            if cid in (e["s"], e["o"]) and e["pred"] != "BRAND_TIE":
                ids.update((e["s"], e["o"]))
        for t in [i for i in list(ids) if i.startswith("talent:")]:
            for e in graph.out_edges(t, ("REPRESENTED_BY", "SIGNED_TO", "WORKED_WITH")):
                ids.add(e["o"])
    ids.update(nid for nid, n in graph.nodes.items() if n.get("type") in ("agency", "company", "brand_group", "festival")
               or nid.startswith("festival:"))
    lines = []
    for nid in sorted(ids, key=lambda x: (x.split(":")[0], x)):
        n = graph.nodes.get(nid)
        if n:
            lines.append(f"- `{nid}` ({n.get('type')}): {n.get('name')}")
    return cid, "\n".join(lines)


# ── Post-processing ─────────────────────────────────────────────────────────


def mmb_official(campaign_key: str) -> List[Dict[str, str]]:
    if not MMB_CSV.exists():
        return []
    with open(MMB_CSV, newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["campaign_id"] == campaign_key]


def known_entities_for_prompt(campaign_key: str, graph: Optional[GraphIndex] = None) -> Tuple[Optional[str], str]:
    """Graph IDs, plus the official MMB credit line and the brand's other campaigns (so they are not mixed up)."""
    gid, text = _known_entities(campaign_key, graph)
    official = mmb_official(campaign_key)
    if official:
        text += "\n\nOfficial MMB 2026 credit line for this campaign (participants not in it need their own source):\n"
        text += "\n".join(f"- {o['category']}: {o['result']} {o['level'].replace(U, '')} – {o['credited_as_listed']}" for o in official)
    camp_csv = MMB_CSV.parent / "campaigns.csv"
    if camp_csv.exists():
        with open(camp_csv, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        own = next((r for r in rows if r["campaign_id"] == campaign_key), None)
        if own and own.get("brand"):
            sib = [r for r in rows if r["campaign_id"] != campaign_key and r.get("brand") == own["brand"]]
            if sib:
                text += "\n\nOther campaigns of the same brand. They are researched separately: do not use their songs, talents, awards, KPIs or credits here:\n"
                text += "\n".join(f"- {r['campaign_title']}" for r in sib)
    return gid, text


def _remap_cell(v: str, mapping: Dict[str, str]) -> str:
    if "unclear:" in v:
        v = re.sub(r"unclear:[A-Za-z0-9_-]+", lambda m: mapping.get(m.group(0), m.group(0)), v)
    return ID_RE.sub(lambda m: mapping.get(m.group(1), m.group(1)), v) if v and ":" in v else v


def _is_tracker(url: str) -> bool:
    return any(d in (url or "").lower() for d in TRACKER_DOMAINS)


def _edge_period(p: dict) -> Tuple[str, str]:
    """Start/end of a graph edge, without the false precision of year or month ranges written as full dates."""
    a = p.get("first_seen") or p.get("valid_from") or str(p.get("year_min") or U)
    b = p.get("last_seen") or p.get("valid_to") or str(p.get("year_max") or U)
    n = {"year": 4, "month": 7}.get(p.get("period_precision"), 10)
    if a.endswith("-01-01") and b.endswith("-12-31"):
        n = 4
    return (a if a == U else a[:n]), (b if b == U else b[:n])


def _level_conf(level: str) -> str:
    level = level or ""
    if level in ("CORROBORATED", "UNVERIFIED", "ESTIMATED"):
        return level
    return "CONFIRMED" if level.startswith(("CONFIRMED", "L1", "L3", "fact", "credited", "source")) else "UNVERIFIED"


def _dates_overlap(a0: str, a1: str, b0: str, b1: str) -> str:
    def norm(d, end):
        if _blank(d):
            return None
        d = d.strip()[:10]
        if re.fullmatch(r"\d{4}", d):
            d += "-12-31" if end else "-01-01"
        elif re.fullmatch(r"\d{4}-\d{2}", d):
            d += "-28" if end else "-01"
        try:
            return date.fromisoformat(d)
        except ValueError:
            return None
    x0, x1, y0, y1 = norm(a0, False), norm(a1, True), norm(b0, False), norm(b1, True)
    if None in (x0, y0):
        return "unknown"
    x1, y1 = x1 or x0, y1 or y0
    return "yes" if x0 <= y1 and y0 <= x1 else "no"


def postprocess(out_dir: Path, campaign_key: str, graph: Optional[GraphIndex] = None) -> Dict:
    """Clean research_run/raw_tables into data/. Returns a summary for run_meta.json."""
    raw_dir = out_dir / RAW_SUBDIR
    if not raw_dir.exists():
        raise FileNotFoundError(f"No raw tables in {raw_dir}")
    graph = graph or GraphIndex()
    if not graph.ok:  # without it IDs stay unaligned and valid relations are dropped as "another campaign"
        raise FileNotFoundError(f"Graph not found: {GRAPH_JSON}")
    rep = Report()
    tables = load_tables(raw_dir, rep)
    ents = tables.setdefault("entities.csv", Table(SCHEMA["entities.csv"][:]))
    rels = tables.setdefault("relationships.csv", Table(SCHEMA["relationships.csv"][:]))

    # 2. ID mapping -------------------------------------------------------------
    mapping: Dict[str, str] = {}
    campaign_gid = graph.campaign_by_key(campaign_key) if graph.ok else None
    agent_campaign_ids = {r["entity_id"] for r in ents.rows if r.get("entity_type", "").lower() == "campaign"
                          and campaign_key.lower() in r["entity_id"].lower()}
    agent_campaign_ids |= {r["entity_id"] for r in ents.rows if r.get("entity_type", "").lower() == "campaign"
                           and re.search(rf"campaign_key:{re.escape(campaign_key)}(?![\w-])", r.get("external_ids") or "")}
    agent_campaign_ids.add(f"campaign:{campaign_key}")
    if campaign_gid:
        for a in agent_campaign_ids:
            mapping[a] = campaign_gid
            rep.mapping.append((a, campaign_gid, "campaign_key"))
    for r in ents.rows:
        eid = r.get("entity_id", "")
        if eid in mapping or eid in graph.nodes or ":" not in eid or eid in agent_campaign_ids:
            continue  # this campaign is matched by key only: a similar name may be another edition
        names = [r.get("name", ""), eid.split(":", 1)[1].replace("-", " ")]
        names += [a for a in (r.get("aliases") or "").split(";") if not _blank(a)]
        gid = graph.match(names, r.get("entity_type", "")) if graph.ok else None
        if gid and gid != eid:
            mapping[eid] = gid
            rep.mapping.append((eid, gid, "name/alias match"))
    # The graph has its own "unclear:" nodes (kept as they are). New ones get the prefix of the entity type the agent gave.
    type_prefix = {"agency": "agency", "company": "company", "person": "person", "talent": "talent", "brand": "brand"}
    for r in ents.rows:
        eid = r.get("entity_id", "")
        if eid.startswith("unclear:") and eid not in mapping and eid not in graph.nodes:
            new = f"{type_prefix.get((r.get('entity_type') or '').lower(), 'company')}:{eid.split(':', 1)[1]}"
            mapping[eid] = new
            rep.mapping.append((eid, new, "unclear prefix, typed from entity_type"))
    # The graph may hold the same slug under "unclear:" (GRF+, iRonic Distors…): reuse that node.
    for r in ents.rows:
        eid = r.get("entity_id", "")
        if ":" in eid and eid not in mapping and eid not in graph.nodes and f"unclear:{eid.split(':', 1)[1]}" in graph.nodes:
            mapping[eid] = f"unclear:{eid.split(':', 1)[1]}"
            rep.mapping.append((eid, mapping[eid], "existing unclear: node"))
    if "brand:ing" in graph.nodes:
        mapping.setdefault("brand:ing-bank", "brand:ing")
    for a, b in ID_ALIASES.items():
        if any(a in (v or "") for t in tables.values() for r in t.rows for v in r.values()):
            mapping[a] = b
            rep.mapping.append((a, b, "alias"))
    for t in tables.values():
        for r in t.rows:
            for h in t.header:
                r[h] = _remap_cell(r[h], mapping)
    # Merge duplicate entities created by the mapping (keep first, fill blanks from later rows).
    merged: Dict[str, Dict[str, str]] = {}
    for r in ents.rows:
        if r["entity_id"] in merged:
            base = merged[r["entity_id"]]
            for h, v in r.items():
                if _blank(base.get(h)) and not _blank(v):
                    base[h] = v
        else:
            merged[r["entity_id"]] = r
    ents.rows = list(merged.values())
    rels.rows = list({tuple(r.get(h) for h in ("source_id", "relationship_type", "target_id", "role")): r
                      for r in rels.rows}.values())
    campaign_id = campaign_gid
    if not campaign_id:  # not in the graph: the ID the agent used for this campaign (the most frequent one)
        used = Counter(r.get("campaign_id", "") for r in rels.rows if (r.get("campaign_id") or "").startswith("campaign:"))
        campaign_id = used.most_common(1)[0][0] if used else f"campaign:{campaign_key}"

    # 3. Confidence downgrade ---------------------------------------------------
    for name, t in tables.items():
        if not t.col("confidence"):
            continue
        url_col = next((c for c in ("evidence_url", "source_url", "url") if t.col(c)), None)
        for r in t.rows:
            url = r.get(url_col, "") if url_col else ""
            tracker = r.get("evidence_type") == "third_party_tracker" or _is_tracker(url) or bool(SEARCH_URL_RE.search(url))
            if tracker and r["confidence"] in ("CONFIRMED", "CORROBORATED"):
                r["confidence"] = "UNVERIFIED"
                rep.downgraded.append(f"{name}: {r.get(t.header[0])} ({r.get(url_col, '')[:60]})")

    # 4. Exclusions ---------------------------------------------------------------
    removed_ids: set = set()  # keys of excluded people/events/songs/content: their edges go too

    def exclude(name: str, pred, reason: str) -> None:
        t = tables.get(name)
        if not t:
            return
        keep = []
        for r in t.rows:
            if pred(r):
                rep.excluded.append((name, reason, json.dumps(r, ensure_ascii=False)))
                if name in ("people.csv", "events.csv", "songs.csv", "content.csv") and t.header:
                    removed_ids.add(r.get(t.header[0], ""))
            else:
                keep.append(r)
        t.rows = keep

    exclude("financials.csv", lambda r: TURNOVER_RE.search(r.get("item", "")) and not r.get("applies_to_id", "").startswith(("campaign:", "festival:", "event:")),
            "company turnover/profit, not a campaign financial")
    exclude("financials.csv", lambda r: r.get("applies_to_id", "").startswith(("talent:", "person:")),
            "money attached to a talent/person, not to the campaign")
    exclude("financials.csv", lambda r: _blank(r.get("value")), "financial item without a value")
    exclude("kpis.csv", lambda r: _blank(r.get("value")), "KPI without a value")
    for r in tables["songs.csv"].rows if "songs.csv" in tables else []:  # links must go to the named platform
        for h, ok_re in SONG_LINK_RE.items():
            v = r.get(h)
            if not _blank(v) and not ok_re.search(v):
                rep.downgraded.append(f"songs.csv: {r.get('song_id')} {h} removed, not a valid link ({v[:60]})")
                r[h] = U
    exclude("kpis.csv", lambda r: "proxy" in (r.get("kpi") or "").lower(),
            "proxy figure from another edition/campaign, not a result of this one")
    exclude("kpis.csv", lambda r: bool(PROFILE_URL_RE.search(r.get("source_url") or "")),
            "KPI sourced from a profile/channel page, not from the campaign")
    exclude("events.csv", lambda r: r.get("campaign_id") not in (campaign_id, *agent_campaign_ids),
            "event not part of this campaign (e.g. award gala)")
    exclude("events.csv", lambda r: bool(GALA_RE.search(f"{r.get('event_type', '')} {r.get('name', '')}")),
            "award show/gala, not a campaign event")
    exclude("people.csv", lambda r: (r.get("campaign_role") or "").strip().lower() in ("none", "none known", "n/a"),
            "person with no role in this campaign")
    exclude("content.csv", lambda r: _blank(r.get("content_url")), "content item without URL")
    exclude("content.csv", lambda r: bool(PROFILE_URL_RE.search(r.get("content_url") or "")),
            "profile/channel URL, not an individual content item")
    exclude("relationships.csv", lambda r: r["relationship_type"] == "WORKS_AT" and bool(CREW_RE.search(r.get("properties") or "")),
            "shoot crew credited on a video, not an employee of the company")
    for r in tables["people.csv"].rows if "people.csv" in tables else []:
        if CREW_RE.search(r.get("title") or ""):
            r["organization_id"] = U

    def bad_platform_id(r: Dict[str, str]) -> bool:
        ok_re = PLATFORM_ID_RE.get((r.get("platform") or "").lower())
        return bool(ok_re) and not _blank(r.get("platform_id")) and not ok_re.fullmatch(r["platform_id"])

    bad_accounts = {r["account_id"] for r in tables["accounts.csv"].rows if bad_platform_id(r)} if "accounts.csv" in tables else set()
    exclude("accounts.csv", lambda r: r["account_id"] in bad_accounts, "platform ID is not a valid YouTube/Spotify ID (invented or from a tracker)")
    exclude("relationships.csv", lambda r: r["target_id"] in bad_accounts, "edge to an account with an invalid platform ID")
    # Facts about other campaigns belong to those campaigns' datasets (kept in raw_tables).
    exclude("relationships.csv", lambda r: r.get("campaign_id", U).startswith("campaign:") and r["campaign_id"] != campaign_id,
            "relationship belongs to another campaign")
    used_songs = {r["source_id"] for r in rels.rows if r["relationship_type"] == "USED_IN"}
    exclude("songs.csv", lambda r: r.get("song_id") not in used_songs and _blank(r.get("usage_in_campaign")),
            "song not linked to this campaign (artist catalogue)")
    # Talents mentioned only for context (not PARTICIPATED_IN this campaign) stay out of the talent tables.
    core = {r["source_id"] for r in rels.rows if r["relationship_type"] == "PARTICIPATED_IN"
            and r["target_id"] == campaign_id and r["source_id"].startswith("talent:")}
    if core:
        why = "talent not part of this campaign (context only)"
        exclude("talents.csv", lambda r: r.get("talent_id") not in core, why)
        exclude("accounts.csv", lambda r: r.get("owner_id", "").startswith("talent:") and r["owner_id"] not in core, why)
        exclude("talent_brand_history.csv", lambda r: r.get("talent_id") not in core, why)
        exclude("relationships.csv", lambda r: r["source_id"].startswith("talent:") and r["source_id"] not in core, why)
    _apply_youtube(tables, load_cache(out_dir / RUN_SUBDIR), campaign_id, exclude, rep)
    removed_ids.discard("")
    exclude("relationships.csv", lambda r: r["source_id"] in removed_ids or r["target_id"] in removed_ids,
            "edge of an excluded person/event/song/content item")
    for t in tables.values():  # strip removed IDs from ID-list cells (timeline entity_ids, talent_ids…)
        for h in [h for h in t.header if h.endswith("_ids")]:
            for r in t.rows:
                if any(x in (r.get(h) or "") for x in removed_ids):
                    kept = [x for x in r[h].split(";") if x.strip() not in removed_ids]
                    r[h] = ";".join(kept) or U
    _link_awards(tables, campaign_id, campaign_key, exclude, rep)
    won = {r["target_id"] for r in rels.rows if r["relationship_type"] == "WON_AWARD"}
    exclude("awards.csv", lambda r: r.get("award_id") not in won, "award not linked to this campaign or its brand/talents")

    for r in tables["awards.csv"].rows if "awards.csv" in tables else []:
        if (r.get("result") or "").upper() == "SHORTLIST":  # a shortlist has no Gold/Silver/Bronze
            r["level"] = U

    # 5. Graph enrichment ------------------------------------------------------
    ent_ids = {r["entity_id"] for r in ents.rows}
    # Enrich only the campaign's own talents (core, computed above); others would flood the tables.
    talents =sorted(i for i in (core or ent_ids) if i.startswith("talent:") and i in graph.nodes)
    for_brand = next((r for r in rels.rows if r["relationship_type"] == "FOR_BRAND" and r["source_id"] == campaign_id), None)
    camp_brand = for_brand["target_id"] if for_brand else U
    camp_from, camp_to = (for_brand["valid_from"], for_brand["valid_to"]) if for_brand else (U, U)
    cb = graph.nodes.get(camp_brand, {}).get("p", {}) if graph.ok else {}
    camp_sub, camp_group = cb.get("subcategory"), cb.get("group_id")

    acc = tables.setdefault("accounts.csv", Table(SCHEMA["accounts.csv"][:]))
    rel_keys = {(r["source_id"], r["relationship_type"], r["target_id"]) for r in rels.rows}
    tbh = tables.setdefault("talent_brand_history.csv", Table(SCHEMA["talent_brand_history.csv"][:]))
    tbh_keys = {(r["talent_id"], r["brand_id"], (r.get("campaign_name") or "").lower()) for r in tbh.rows}
    tbh_pairs = {(r["talent_id"], r["brand_id"]) for r in tbh.rows}

    for t in talents:
        # Accounts: graph accounts win for the same platform; fall back to the Instagram snapshot by name.
        graph_accounts = list(graph.accounts.get(t, []))
        if not any(a.get("platform") == "instagram" for a in graph_accounts):
            snap = graph.social_by_name.get(normalize(graph.nodes[t].get("name", "")))
            if snap:
                h = snap["instagram_handle"].lstrip("@")
                graph_accounts.append({"platform": "instagram", "handle": h, "url": f"https://www.instagram.com/{h}/"})
        for a in graph_accounts:
            plat, handle = a.get("platform", ""), (a.get("handle") or "").lstrip("@")
            if not plat or not handle:
                continue
            acc.rows = [r for r in acc.rows if not (r["owner_id"] == t and r["platform"].lower() == plat)]
            soc = graph.social.get(handle.lower()) if plat == "instagram" else None
            m = re.search(r"/channel/(UC[\w-]{22})", a.get("url") or "")
            acc.rows.append({
                "account_id": f"account:{plat}:{handle.lower()}", "owner_id": t, "platform": plat, "handle": handle,
                "url": a.get("url") or U, "platform_id": a.get("platform_id") or (m.group(1) if m else U),
                "verified": "yes" if (soc or {}).get("ig_verified") == "True" else U,
                "followers": (soc or {}).get("ig_followers") or U,
                "followers_observed_at": (soc or {}).get("collection_date") or U,
                "metric_source": "platform" if soc else U,
                "evidence_url": SOCIAL_REF if soc else GRAPH_REF,
            })
            rep.enriched.append(f"account {plat}:{handle} for {t}" + (" (+followers)" if soc else ""))
        # Representation and label.
        for e in graph.out_edges(t, ("REPRESENTED_BY", "SIGNED_TO")):
            key = (t, e["pred"], e["o"])
            if key in rel_keys:
                continue
            e = graph.independent(e, campaign_key)
            if not e:
                continue
            ev, p = e["ev"], e["p"]
            lvl, period = ev.get("evidence_level") or "", _edge_period(p)
            rels.rows.append({
                "source_id": t, "relationship_type": e["pred"], "target_id": e["o"], "role": U, "properties": U,
                "campaign_id": U, "valid_from": period[0], "valid_to": period[1],
                "evidence_url": ev.get("source_url") or GRAPH_REF, "evidence_type": "agency_portfolio",
                "confidence": lvl if lvl in ("CORROBORATED", "UNVERIFIED") else "CONFIRMED", "notes": "from existing graph",
            })
            rel_keys.add(key)
            rep.enriched.append(f"{t} {e['pred']} {e['o']}")
        # Other brand partnerships.
        for e in graph.out_edges(t, ("WORKED_WITH",)):
            b = e["o"]
            if (t, b) in tbh_pairs:
                continue
            bn = graph.nodes.get(b, {})
            e = graph.independent(e, campaign_key, weak=WEAK_PARTNERSHIP_LEVELS)
            if not e:
                continue
            bp, p, ev = bn.get("p") or {}, e["p"], e["ev"]
            start, end = _edge_period(p)
            competitor = "yes" if (camp_sub and bp.get("subcategory") == camp_sub and bp.get("group_id") != camp_group) else "no"
            if b == camp_brand:
                competitor = "no"
            tbh.rows.append({
                "talent_id": t, "brand_id": b, "brand_name": bn.get("name", U), "brand_category": bp.get("category") or U,
                "brand_subcategory": bp.get("subcategory") or U, "parent_group_id": bp.get("group_id") or U,
                "partnership_type": "campaign" if (ev.get("evidence_level") or "").startswith("L1") else "sponsored_post",
                "campaign_name": U, "start_date": start, "end_date": end,
                "is_competitor_of_campaign_brand": competitor,
                "overlaps_campaign_period": _dates_overlap(start, end, camp_from, camp_to),
                "evidence_url": ev.get("source_url") or GRAPH_REF, "evidence_type": "talent_post" if (ev.get("evidence_level") or "").startswith("L3") else "agency_portfolio",
                "confidence": _level_conf(ev.get("evidence_level")),
            })
            tbh_pairs.add((t, b))
            rep.enriched.append(f"{t} WORKED_WITH {b}")
    # Global Records is the label; talent management is WBT (former Global Talent United).
    gr_rep = [r for r in rels.rows if r["relationship_type"] == "REPRESENTED_BY" and r["target_id"] == LABEL_ID]
    wbt_reps = {r["source_id"] for r in rels.rows if r["relationship_type"] == "REPRESENTED_BY" and r["target_id"] == MGMT_ID}
    for r in gr_rep:
        if r["source_id"] not in wbt_reps and WBT_URL_RE.search(r.get("evidence_url") or ""):
            r["target_id"] = MGMT_ID  # the cited page is the WBT/GTU roster
            wbt_reps.add(r["source_id"])
    exclude("relationships.csv", lambda r: r["relationship_type"] == "REPRESENTED_BY" and r["target_id"] == LABEL_ID,
            "Global Records is the label, not the management agency")
    for r in tables["talents.csv"].rows if "talents.csv" in tables else []:
        if r.get("management_agency_id") == LABEL_ID or (_blank(r.get("management_agency_id")) and r["talent_id"] in wbt_reps):
            r["management_agency_id"] = MGMT_ID if r["talent_id"] in wbt_reps else U
    # Recompute overlap/competitor flags for agent rows when blank.
    for r in tbh.rows:
        if r.get("overlaps_campaign_period") in (U, "unknown"):
            r["overlaps_campaign_period"] = _dates_overlap(r["start_date"], r["end_date"], camp_from, camp_to)
    # HAS_ACCOUNT edges.
    for a in acc.rows:
        key = (a["owner_id"], "HAS_ACCOUNT", a["account_id"])
        if key not in rel_keys and not _blank(a["owner_id"]):
            rels.rows.append({"source_id": a["owner_id"], "relationship_type": "HAS_ACCOUNT", "target_id": a["account_id"],
                              "role": U, "properties": f"verified={a.get('verified') or U}", "campaign_id": U,
                              "valid_from": U, "valid_to": U, "evidence_url": a.get("evidence_url") or U,
                              "evidence_type": "other", "confidence": "CONFIRMED" if a.get("verified") == "yes" else "UNVERIFIED",
                              "notes": U})
            rel_keys.add(key)

    # Accounts live in accounts.csv only; graph accounts may have replaced the agent's rows above.
    acc_ids = {r["account_id"] for r in acc.rows}
    exclude("relationships.csv", lambda r: r["relationship_type"] == "HAS_ACCOUNT" and r["target_id"] not in acc_ids,
            "edge to an account that is not in accounts.csv (replaced by the graph account)")
    ents.rows = [r for r in ents.rows if not r["entity_id"].startswith("account:")]

    # 6. Referenced-but-undefined IDs ------------------------------------------
    referenced = set()
    for name, t in tables.items():
        if name in ("entities.csv", "accounts.csv", "sources.csv"):
            continue
        for r in t.rows:
            for h in t.header:  # every column: IDs also appear in e.g. competitor_campaigns.market
                referenced.update(ID_RE.findall(r.get(h) or ""))
    for name in ("relationships.csv",):
        for r in tables[name].rows:
            referenced.update(ID_RE.findall(r["source_id"]) + ID_RE.findall(r["target_id"]))
    defined = {r["entity_id"] for r in ents.rows}
    # Rows where the ID is the table's own key (people.csv, events.csv, awards.csv, songs.csv…).
    own_rows = {}
    for name, t in tables.items():
        if name in ("entities.csv", "relationships.csv") or not t.header:
            continue
        for r in t.rows:
            own_rows.setdefault(r.get(t.header[0], ""), (name, r))
    for rid in sorted(referenced - defined):
        if rid.startswith(("account:", "content:")):
            continue
        if rid == "market:ro":
            ents.rows.append({h: U for h in ents.header} | {
                "entity_id": rid, "name": "Romania", "entity_type": "Market", "subtype": "country",
                "country": "Romania", "confidence": "CONFIRMED"})
            rep.added_entities.append(f"{rid} (standard market)")
            continue
        if rid in graph.nodes:
            ents.rows.append(graph.entity_row(rid))
            rep.added_entities.append(f"{rid} (from graph)")
            continue
        prefix, rest = rid.split(":", 1)
        row = {h: U for h in ents.header} | {"entity_id": rid, "entity_type": PREFIX_TYPE.get(prefix, "Other")}
        src = own_rows.get(rid)
        if src:
            tname, r = src
            label = r.get("name") or r.get("title") or " – ".join(
                x for x in (r.get("award_show"), r.get("category"), r.get("level")) if not _blank(x))
            desc = " | ".join(x for x in (r.get("title") if r.get("name") else None, r.get("campaign_role"),
                                          r.get("organization_id")) if not _blank(x))
            row |= {"name": label or rest.replace("-", " ").title(), "description": desc or f"From {tname}",
                    "campaign_role": r.get("campaign_role") or U,
                    "evidence_url": r.get("evidence_url") or r.get("source_url") or U,
                    "evidence_type": r.get("evidence_type") or U, "confidence": r.get("confidence") or "UNVERIFIED"}
            rep.added_entities.append(f"{rid} (from {tname})")
        else:
            row |= {"name": rest.replace("-", " ").title(),
                    "description": "Referenced in the research tables but not described anywhere",
                    "confidence": "UNVERIFIED"}
            rep.unresolved.append(rid)
        ents.rows.append(row)

    # 7. Drop orphan entities (referenced by no other row: context from other campaigns) ----
    used = set()
    for name, t in tables.items():
        if name == "entities.csv":
            continue
        for r in t.rows:
            for h in t.header:
                used.update(ID_RE.findall(r.get(h) or ""))
    for r in ents.rows:  # parent groups of kept entities stay
        used.update(ID_RE.findall(r.get("parent_group_id") or ""))
    keep = []
    for r in ents.rows:
        eid = r["entity_id"]
        if eid not in used and eid != campaign_id and not eid.startswith("market:"):
            rep.excluded.append(("entities.csv", "orphan context entity (referenced by no other row)", json.dumps(r, ensure_ascii=False)))
        else:
            keep.append(r)
    ents.rows = keep

    # Write outputs ----------------------------------------------------------------
    data_dir = out_dir / DATA_SUBDIR
    if data_dir.exists():
        for p in data_dir.glob("*.csv"):
            p.unlink()
    save_tables(data_dir, tables)
    run_dir = out_dir / RUN_SUBDIR
    with open(run_dir / "id_mapping.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["agent_id", "graph_id", "method"])
        w.writerows(rep.mapping)
    with open(run_dir / "excluded_rows.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["table", "reason", "row"])
        w.writerows(rep.excluded)
    (run_dir / "quality_report.md").write_text(_report_md(campaign_key, campaign_id, tables, rep), encoding="utf-8")
    return {
        "graph_campaign_id": campaign_id,
        "ids_mapped": len(rep.mapping), "rows_excluded": len(rep.excluded),
        "confidence_downgraded": len(rep.downgraded), "graph_enrichments": len(rep.enriched),
        "entities_added": len(rep.added_entities), "unresolved_ids": rep.unresolved,
        "shape_repairs": rep.shape,
    }


def _far(given: Optional[str], real: str, days: int = 60) -> bool:
    try:
        return abs((date.fromisoformat(given or "") - date.fromisoformat(real)).days) > days
    except ValueError:
        return False


def _award_cat(s: str) -> str:
    s = normalize(re.sub(r"[×x&]", " ", (s or "").lower()))
    return " ".join(w for w in s.split() if w not in ("award", "best", "and", "x") and not w.isdigit())


def _link_awards(tables: Dict[str, Table], campaign_id: str, campaign_key: str, exclude, rep: Report) -> None:
    """Make awards.csv and WON_AWARD agree, and take MMB 2026 results from the official list."""
    rels, aw = tables["relationships.csv"], tables.setdefault("awards.csv", Table(
        "award_id,award_show,year,category,result,level,credited_entity_ids,credited_as_listed,source_url".split(",")))
    is_mmb = lambda r: bool(re.search(r"mmb|music\s*(x|×)\s*brands", r.get("award_show") or "", re.I))  # noqa: E731
    official = []
    if MMB_CSV.exists():
        official = mmb_official(campaign_key)
    fixed = set()
    if official:
        by_cat = {_award_cat(o["category"]): o for o in official}
        artist_award = re.compile(r"special|best (artist|brand|agency)( advocate)?\W*($|\()|favourite|ally|excellence", re.I)
        exclude("awards.csv", lambda r: is_mmb(r) and not artist_award.search(r.get("category") or "") and _award_cat(r.get("category")) not in by_cat,
                "MMB award of another campaign (not in the official list for this one)")
        seen = set()
        for r in [r for r in aw.rows if is_mmb(r)]:
            o = by_cat.get(_award_cat(r.get("category")))
            if not o:
                continue
            if o["category"] in seen:
                exclude("awards.csv", lambda x: x is r, "duplicate of the same MMB category")
                continue
            seen.add(o["category"])
            if (r["result"], (r["level"] or U).title()) not in ((o["result"], o["level"].title()), (o["result"], U.title())) or o["level"] != r["level"]:
                rep.shape.append(f"awards.csv: {r['award_id']} set to {o['result']} {o['level']} (official MMB list)")
                r.update(result=o["result"], level=o["level"])
            fixed.add(r["award_id"])
        for o in official:
            if o["category"] not in seen:
                aid = f"award:mmb-2026-{slug(o['category'])}"
                aw.rows.append(new_row(aw, award_id=aid, award_show="MMB Music x Brands Awards", year="2026", category=o["category"], result=o["result"],
                                       level=o["level"], credited_entity_ids=campaign_id, credited_as_listed=o["credited_as_listed"], source_url=MMB_URL))
                rep.shape.append(f"awards.csv: added {o['category']} {o['result']} {o['level']} (official MMB list)")
                fixed.add(aid)
        line = " " + normalize(" ".join(o["credited_as_listed"] for o in official)) + " "
        names = {r["entity_id"]: [r.get("name") or ""] + (r.get("aliases") or "").split(";") for r in tables["entities.csv"].rows}
        for r in rels.rows:
            if r["relationship_type"] in ("PARTICIPATED_IN", "CREDITED_ON") and r["target_id"] == campaign_id:
                ns = [normalize(n) for n in names.get(r["source_id"], []) if not _blank(n)]
                if not any(n and (f" {n} " in line or n.split()[0] in line.split()) for n in ns):
                    rep.youtube.append(f"CHECK `{r['source_id']}` {r['relationship_type']}: not in the official MMB credit line, needs its own source")
    ids = {r["award_id"] for r in aw.rows}
    linked = {r["target_id"] for r in rels.rows if r["relationship_type"] == "WON_AWARD"}
    for r in aw.rows:
        if r["award_id"] in linked or not (r["award_id"] in fixed or campaign_id in (r.get("credited_entity_ids") or "")):
            continue
        rels.rows.append(new_row(rels, source_id=campaign_id, relationship_type="WON_AWARD", target_id=r["award_id"],
                                 properties=f"result={r['result'].lower()};level={r['level']}", campaign_id=campaign_id,
                                 valid_from=MMB_DATE if r["award_id"] in fixed else r.get("year") or U, valid_to=MMB_DATE if r["award_id"] in fixed else r.get("year") or U,
                                 evidence_url=r.get("source_url") or U, evidence_type="award_credit", confidence="CONFIRMED", notes="linked from awards.csv"))
    exclude("relationships.csv", lambda r: r["relationship_type"] == "WON_AWARD" and r["target_id"] not in ids, "award edge without a row in awards.csv")


def _apply_youtube(tables: Dict[str, Table], videos: Dict[str, dict], campaign_id: str, exclude, rep: Report) -> None:
    """Overwrite dates and views with what the watch page says; remove dead videos; flag channels nobody in the campaign owns."""
    if not videos:
        return
    names = set()
    for r in tables["entities.csv"].rows:
        if r["entity_id"].split(":", 1)[0] in ("talent", "brand", "company", "agency", "festival"):
            names |= {normalize(n) for n in [r.get("name", "")] + (r.get("aliases") or "").split(";") if not _blank(n)}
    names = {n for n in names if len(n) > 2}
    talent_names = {}  # talent ID -> normalized names, to check that the video names its performer
    for r in tables["entities.csv"].rows:
        if r["entity_id"].startswith("talent:"):
            ns = {normalize(n) for n in [r.get("name", "")] + (r.get("aliases") or "").split(";") if not _blank(n)}
            talent_names[r["entity_id"]] = {n for n in ns if len(n) > 1}

    def known(v: dict) -> bool:
        ch = f" {normalize(re.sub(r' - Topic$', '', v['channel']))} "
        joined = ch.replace(" ", "")  # "LidlRomania", "cojo10kyu"
        return any(f" {n} " in ch or (len(n) > 3 and joined.startswith(n.replace(" ", ""))) for n in names)

    def missing(url: Optional[str]) -> bool:
        return videos.get(video_id(url) or "", {}).get("status") == "missing"

    for vid, v in sorted(videos.items()):
        if v["status"] != "ok":
            rep.youtube.append(f"`{vid}`: {v['status']}")
    exclude("content.csv", lambda r: missing(r.get("content_url")), "YouTube video does not exist")
    exclude("kpis.csv", lambda r: missing(r.get("source_url")), "KPI from a YouTube video that does not exist")
    for r in tables["content.csv"].rows if "content.csv" in tables else []:
        v = videos.get(video_id(r.get("content_url")) or "", {})
        if v.get("status") != "ok":
            continue
        if v["published"] and r.get("publication_date") != v["published"]:
            rep.youtube.append(f"`{r['content_id']}`: date {r.get('publication_date')} → {v['published']}")
        if _far(r.get("publication_date"), v["published"]):
            rep.youtube.append(f"CHECK `{r['content_id']}`: \"{v['title']}\" is from {v['published']}, far from the date given; probably another video")
        r.update(publication_date=v["published"] or r.get("publication_date") or U, views=v["views"] or U, metrics_checked_at=v["checked"])
        if not known(v):
            rep.youtube.append(f"CHECK `{r['content_id']}`: uploaded by \"{v['channel']}\", not a channel of this campaign's brand, talents or label")
        creator = r.get("creator_id") or ""
        if creator.startswith("talent:") and talent_names.get(creator):
            page = f" {normalize(' '.join((v.get('title') or '', v.get('description') or '', v.get('channel') or '')))} "
            if not any(f" {n} " in page for n in talent_names[creator]):
                rep.youtube.append(f"CHECK `{r['content_id']}`: \"{v['title']}\" does not name `{creator}` in its title, description or channel; probably another performer")
    for r in tables["songs.csv"].rows if "songs.csv" in tables else []:
        v = videos.get(video_id(r.get("youtube_url")) or "", {})
        if v.get("status") == "missing":
            rep.youtube.append(f"`{r['song_id']}`: video does not exist, link removed")
            r["youtube_url"] = U
        elif v.get("status") == "ok":
            r.update(plays_or_views=v["views"] or U, metrics_checked_at=v["checked"])
            if not known(v):
                r["confidence"] = "UNVERIFIED"
                rep.youtube.append(f"CHECK `{r['song_id']}`: video uploaded by \"{v['channel']}\" ({v['views']} views), song marked UNVERIFIED")
    # Views read from the page replace the agent's view counts for the same videos.
    kpis = tables.setdefault("kpis.csv", Table("kpi,value,unit,measurement_period,source_url,data_classification,confidence".split(",")))
    for r in tables["content.csv"].rows if "content.csv" in tables else []:
        vid = video_id(r.get("content_url"))
        v = videos.get(vid or "", {})
        if v.get("status") != "ok" or not v["views"] or r.get("campaign_id") != campaign_id or not known(v):
            continue
        exclude("kpis.csv", lambda k: video_id(k.get("source_url")) == vid and re.search(r"view|vizualiz", f"{k.get('kpi')} {k.get('unit')}", re.I)
                and not re.search(r"first|primele|day|week|target", f"{k.get('kpi')} {k.get('measurement_period')}", re.I)
                and k.get("data_classification") != "TARGET", "view count replaced by the one read from the video page")
        kpis.rows.append(new_row(kpis, kpi=f"YouTube views – {v['title']}", value=v["views"], unit="views", measurement_period=f"{v['published']}/{v['checked']}",
                                 source_url=f"https://www.youtube.com/watch?v={vid}", data_classification="ACTUAL", confidence="CONFIRMED"))


def _report_md(key: str, cid: str, tables: Dict[str, Table], rep: Report) -> str:
    def bullets(items, empty="none"):
        return "\n".join(f"- {x}" for x in items) if items else f"- {empty}"
    rows = "\n".join(f"| `{n}` | {len(t.rows)} |" for n, t in sorted(tables.items()))
    return f"""# Quality report – {key}

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `{cid}`.

## Tables in data/

| Table | Rows |
|---|---:|
{rows}

## CSV repairs
{bullets(rep.shape)}

## IDs mapped to the existing graph ({len(rep.mapping)})
{bullets([f"`{a}` → `{b}` ({how})" for a, b, how in rep.mapping])}

## Confidence downgraded to UNVERIFIED (third-party trackers) ({len(rep.downgraded)})
{bullets(rep.downgraded)}

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) ({len(rep.youtube)} notes)
{bullets(rep.youtube)}

## Rows excluded ({len(rep.excluded)}) – full rows in excluded_rows.csv
{bullets([f"{t}: {why}" for t, why, _ in rep.excluded])}

## Added from the graph ({len(rep.enriched)})
{bullets(rep.enriched)}

## Entities added for referenced IDs
{bullets(rep.added_entities)}

## Referenced IDs not found anywhere (need a manual check)
{bullets(rep.unresolved)}
"""


# ── Helpers for per-campaign manual curation scripts (research_run/curate_data.py) ──


def new_row(t: Table, **kw) -> Dict[str, str]:
    return {h: U for h in t.header} | {k: v for k, v in kw.items() if k in t.header}


def upsert(t: Table, key: str, value: str, **kw) -> None:
    """Update the row whose `key` column equals `value`, or append a new one."""
    for r in t.rows:
        if r.get(key) == value:
            r.update({k: v for k, v in kw.items() if k in t.header})
            return
    t.rows.append(new_row(t, **{key: value}, **kw))


def drop(t: Table, pred) -> None:
    t.rows = [r for r in t.rows if not pred(r)]


def set_rel(t: Table, s: str, typ: str, o: str, **kw) -> None:
    """Replace any (s, typ, o) relationship with a single row built from kw."""
    drop(t, lambda r: (r["source_id"], r["relationship_type"], r["target_id"]) == (s, typ, o))
    t.rows.append(new_row(t, source_id=s, relationship_type=typ, target_id=o, **kw))


def set_sources(t: Table, campaign_id: str, verified: str, items: Iterable[tuple]) -> None:
    """Add or replace source rows by URL. items: (title, url, publisher, date, evidence_type, evidence, confidence)."""
    for i, (title, url, pub, d, et, ev, conf) in enumerate(items, start=1):
        drop(t, lambda r: r.get("url") == url)
        t.rows.append(new_row(t, source_id=f"SRC-V{i:02d}", title=title, url=url, publisher=pub, publication_date=d, evidence_type=et,
                              evidence=ev, confidence=conf, related_entity_ids=campaign_id, last_verified=verified))


def set_timeline(t: Table, items: Iterable[tuple]) -> None:
    """Replace the timeline. items: (date, activity, location, entity_ids, description, source_url); all dates confirmed."""
    t.rows = [new_row(t, date=d, date_status="CONFIRMED", activity=a, location=loc, entity_ids=ids, description=desc, source_url=url)
              for d, a, loc, ids, desc, url in items]


def set_youtube(t: Table, campaign_id: str, checked: str, items: Iterable[tuple]) -> None:
    """Add or replace YouTube rows read from the video page. items: (video_id, date, views, account_id, creator_id, brand_id, promotion, song_id)."""
    for vid, d, views, acc, creator, brand, promo, song in items:
        url = f"https://www.youtube.com/watch?v={vid}"
        drop(t, lambda r: vid in (r.get("content_url") or ""))
        t.rows.append(new_row(t, content_id=f"content:youtube:{vid.lower()}", platform="youtube", account_id=acc, creator_id=creator,
                              content_url=url, publication_date=d, format="youtube_video", brand_id=brand, campaign_id=campaign_id,
                              promotion_type=promo, song_id=song, views=str(views), metrics_checked_at=checked, evidence_type="music_platform"))


def set_period(tables: Dict[str, Table], campaign_id: str, start: str, end: str) -> None:
    """Set the verified campaign period on campaign-level edges and recompute the brand-history overlap flags."""
    for r in tables["relationships.csv"].rows:
        if campaign_id in (r["source_id"], r["target_id"]) and r["relationship_type"] in (
                "FOR_BRAND", "RUN_BY", "CREDITED_ON", "CREDITED_PERSON_ON", "PARTICIPATED_IN", "IN_MARKET", "USED_IN"):
            r.update(campaign_id=campaign_id, valid_from=start, valid_to=end)
    for r in tables["talent_brand_history.csv"].rows:
        r["overlaps_campaign_period"] = _dates_overlap(r["start_date"], r["end_date"], start, end)


def prune_orphans(tables: Dict[str, Table], campaign_id: str) -> None:
    """After manual fixes: drop entities nothing refers to any more."""
    used = {campaign_id}
    for name, t in tables.items():
        if name not in ("entities.csv", "sources.csv"):
            for r in t.rows:
                for v in r.values():
                    used.update(ID_RE.findall(v or ""))
    for r in tables["entities.csv"].rows:
        if r["entity_id"] in used:
            used.update(ID_RE.findall(r.get("parent_group_id") or ""))
    drop(tables["entities.csv"], lambda r: r["entity_id"] not in used and not r["entity_id"].startswith("market:"))
