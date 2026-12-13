"""In-memory index over the WBT talent knowledge graph (data/graph/wbt/kg_bq/kg_graph.json).

Read-only. Every answer carries the ids it rests on, so the UI can light them up in the graph
and the agent can cite them. Nothing here calls a model.
"""
from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

from wbt_agent import config
from services.kg_postprocess import normalize, slug

WBT = "agency:wbt"
TIE_PREDS = ("BRAND_TIE",)
# Relation families, as on the KG page: what kind of tie a line is.
FAMILIES = {
    "commercial": {"BRAND_TIE", "WORKED_WITH", "FOR_BRAND", "CLIENT_OF", "HAS_CONTRACT", "CONTRACT_FOR", "COMPETES_WITH"},
    "campaign": {"PARTICIPATED_IN", "CREDITED_ON", "ACTIVATED_AT", "APPEARED_AT", "PERFORMED_AT", "SPONSORS", "ORGANIZED_BY",
                 "WON_AWARD", "CREDITED_ON_AWARD"},
    "content": {"CREATED", "FEATURES", "PROMOTES", "PART_OF_CAMPAIGN", "PERFORMS", "USED_IN", "RELEASED_BY"},
    "roster": {"REPRESENTED_BY", "SIGNED_TO", "IN_POOL_OF"},
    "structure": {"IN_GROUP", "OWNED_BY", "PART_OF", "SAME_AS", "RUN_BY", "WORKS_AT"},
    "taxonomy": {"ABOUT", "IN_CATEGORY", "SUBCATEGORY_OF", "SUBTOPIC_OF", "IN_MARKET"},
    "social": {"FOLLOWS_ON_INSTAGRAM", "COLLABORATED_WITH"},
}


def family_of(pred: str) -> str:
    return next((f for f, preds in FAMILIES.items() if pred in preds), "other")


def _year(p: dict) -> int | None:
    ys = [p.get(k) for k in ("year_max", "direct_year_max", "campaign_year_max")]
    ys = [y for y in ys if isinstance(y, int)]
    return max(ys) if ys else None


def _year_min(p: dict) -> int | None:
    ys = [p.get(k) for k in ("year_min", "direct_year_min", "campaign_year_min")]
    ys = [y for y in ys if isinstance(y, int)]
    return min(ys) if ys else None


class KnowledgeGraph:
    def __init__(self, path: Path = config.KG_PATH, social_csv: Path = config.SOCIAL_CSV):
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        self.meta = raw.get("meta") or raw.get("bq", {})
        self.nodes: dict[str, dict] = {n["id"]: n for n in raw["nodes"]}
        self.edges: list[dict] = raw["edges"]
        self.evidence: dict[str, list[dict]] = raw.get("evidence", {})
        self.accounts: dict[str, list[dict]] = raw.get("accounts", {})
        self.pics: dict[str, str] = raw.get("pics", {})
        results = raw.get("results", {})
        self.results = results
        # v1 exports list the PageRank in results.algo_nodes; from v2 on it is a property of the node.
        self.algo: dict[str, dict] = {a["node_id"]: a for a in results.get("algo_nodes", [])} or {
            i: {"node_id": i, "pagerank": p["pagerank"], "pagerank_rank": p.get("pagerank_rank")}
            for i, n in self.nodes.items()
            if (p := n.get("p") or {}).get("pagerank") is not None
        }
        self.conflicts: list[dict] = results.get("conflicts", [])
        self.out: dict[str, list[dict]] = defaultdict(list)
        self.inn: dict[str, list[dict]] = defaultdict(list)
        for e in self.edges:
            self.out[e["s"]].append(e)
            self.inn[e["o"]].append(e)
        self.wbt_roster = {e["s"] for e in self.inn[WBT] if e["pred"] == "REPRESENTED_BY"}
        self.labels = {e["s"]: e["o"] for e in self.edges if e["pred"] == "SIGNED_TO"}
        # "Now" for recency and exclusivity. Only brand ties count: an award dated next year would otherwise
        # move the window and clear real conflicts.
        as_of = str(self.meta.get("as_of") or "")[:4]
        self.ref_year = int(as_of) if as_of.isdigit() else max(
            (y for e in self.edges if e["pred"] in TIE_PREDS and (y := _year(e.get("p", {}))) is not None), default=2026
        )
        self._by_name: dict[str, list[str]] = defaultdict(list)
        for n in self.nodes.values():
            for key in {normalize(n.get("name", "")), normalize(n["id"].split(":", 1)[-1].replace("-", " "))}:
                if key:
                    self._by_name[key].append(n["id"])
        self.followers = self._load_followers(social_csv, raw.get("audience", {}))

    # ── lookup ──────────────────────────────────────────────────────────────

    def _load_followers(self, social_csv: Path, audience: dict[str, list[dict]]) -> dict[str, dict]:
        """Instagram followers: the graph's latest snapshot, then the older CSV exports for who is missing."""
        out: dict[str, dict] = {}
        for tid, snapshots in audience.items():
            ig = [s for s in snapshots if s.get("platform") == "instagram" and s.get("followers")]
            if tid.startswith("talent:") and ig:
                last = max(ig, key=lambda s: s.get("as_of") or "")
                out[tid] = {"platform": "instagram", "followers": int(last["followers"]), "observed_at": last.get("as_of")}
        if Path(social_csv).exists():
            with open(social_csv, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    tid = self.resolve(row.get("stage_name", ""), "talent")
                    if tid and tid not in out and (row.get("ig_followers") or "").isdigit():
                        out[tid] = {
                            "platform": "instagram",
                            "followers": int(row["ig_followers"]),
                            "observed_at": row.get("collection_date"),
                        }
        for acc_csv in Path(config.CAMPAIGNS_DIR).glob("*/data/accounts.csv"):
            with open(acc_csv, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    tid, fol = row.get("owner_id", ""), row.get("followers", "")
                    if tid in self.nodes and fol.isdigit() and tid not in out:
                        out[tid] = {
                            "platform": row.get("platform"),
                            "followers": int(fol),
                            "observed_at": row.get("followers_observed_at"),
                        }
        return out

    def resolve(self, name_or_id: str, type_: str | None = None) -> str | None:
        """An entity id from an id, a name, or a close spelling of one (diacritics ignored)."""
        if not name_or_id:
            return None
        s = name_or_id.strip()
        if s in self.nodes and (type_ is None or self.nodes[s]["type"] == type_):
            return s
        if type_ and f"{type_}:{slug(s)}" in self.nodes:
            return f"{type_}:{slug(s)}"
        key = normalize(s.split(":", 1)[-1] if ":" in s else s)
        cands = [i for i in self._by_name.get(key, []) if type_ is None or self.nodes[i]["type"] == type_]
        if not cands and key:
            cands = [
                i
                for k, ids in self._by_name.items()
                if (k.startswith(key + " ") or key.startswith(k + " ") or k == key) and len(k) > 2
                for i in ids
                if type_ is None or self.nodes[i]["type"] == type_
            ]
        if not cands:
            return None
        # brand nodes win over groups with the same name, then the best connected one
        return max(cands, key=lambda i: (self.nodes[i]["type"] == (type_ or "brand"), len(self.out[i]) + len(self.inn[i])))

    def name(self, node_id: str) -> str:
        return self.nodes.get(node_id, {}).get("name", node_id)

    def props(self, node_id: str) -> dict:
        return self.nodes.get(node_id, {}).get("p", {}) or {}

    def taxonomy(self) -> dict[str, list[str]]:
        tax: dict[str, set[str]] = defaultdict(set)
        for n in self.nodes.values():
            if n["type"] == "brand" and n.get("p", {}).get("category"):
                tax[n["p"]["category"]].add(n["p"].get("subcategory") or "")
        return {c: sorted(s - {""}) for c, s in sorted(tax.items())}

    def resolve_category(self, category: str | None, subcategory: str | None) -> tuple[str | None, str | None]:
        """The graph's own names for what was asked ("beauty" -> "Beauty & personal care"); None for what it does not have."""
        tax = self.taxonomy()
        subs = {s: c for c, ss in tax.items() for s in ss}

        def find(text: str | None, names: Iterable[str]) -> str | None:
            words = set(normalize(text or "").split())
            if not words:
                return None
            names = list(names)
            exact = next((n for n in names if normalize(n) == normalize(text)), None)
            # Otherwise the name that shares most words, the shortest one on a tie.
            near = [(len(words & set(normalize(n).split())), -len(n), n) for n in names]
            best = max(near, default=(0, 0, None))
            return exact or (best[2] if best[0] else None)

        sub = find(subcategory, subs)
        cat = find(category, tax)
        if not cat and not sub:  # a subcategory given as the category, or the other way round
            sub, cat = find(category, subs), find(subcategory, tax)
        return (subs[sub] if sub else cat), sub

    def group_of(self, brand_id: str) -> str | None:
        gid = self.props(brand_id).get("group_id")
        if gid:
            return gid
        return next((e["o"] for e in self.out[brand_id] if e["pred"] == "IN_GROUP"), None)

    def edge_evidence(self, e: dict, limit: int = 3) -> list[dict]:
        items = self.evidence.get(f'{e["s"]}|{e["pred"]}|{e["o"]}', [])
        return [
            {k: it.get(k) for k in ("evidence_level", "evidence_type", "role", "year", "valid_from", "source_url") if it.get(k)}
            for it in items[:limit]
        ]

    def audience(self, talent_id: str) -> dict | None:
        return self.followers.get(talent_id)

    # ── brand side ──────────────────────────────────────────────────────────

    def brands_in(self, category: str | None, subcategory: str | None) -> list[str]:
        out = []
        for n in self.nodes.values():
            if n["type"] != "brand":
                continue
            p = n.get("p", {})
            if subcategory and p.get("subcategory") == subcategory:
                out.append(n["id"])
            elif not subcategory and category and p.get("category") == category:
                out.append(n["id"])
        return out

    def competitors(self, brand_id: str) -> list[str]:
        """Brands in the same subcategory that are not in the brand's own group."""
        p = self.props(brand_id)
        sub, group = p.get("subcategory"), self.group_of(brand_id)
        if not sub:
            return []
        return [
            b
            for b in self.brands_in(None, sub)
            if b != brand_id and (group is None or self.group_of(b) != group)
        ]

    def siblings(self, brand_id: str) -> list[str]:
        group = self.group_of(brand_id)
        if not group:
            return []
        return [b for b in self.nodes if self.nodes[b]["type"] == "brand" and b != brand_id and self.group_of(b) == group]

    def campaigns_of(self, brand_id: str) -> list[str]:
        return [e["s"] for e in self.inn[brand_id] if e["pred"] == "FOR_BRAND"]

    def talents_of(self, brand_id: str) -> list[dict]:
        rows = []
        for e in self.inn[brand_id]:
            if e["pred"] in TIE_PREDS:
                p = e.get("p", {})
                rows.append(
                    {
                        "talent_id": e["s"],
                        "name": self.name(e["s"]),
                        "weight": round(p.get("weight", 0), 3),
                        "years": [_year_min(p), _year(p)],
                        "direct": bool(p.get("direct")),
                        "wbt": e["s"] in self.wbt_roster,
                    }
                )
        return sorted(rows, key=lambda r: -r["weight"])

    def wbt_client(self, brand_id: str) -> dict[str, Any] | None:
        """The brand's CLIENT_OF tie to WBT, or None. The dates are those of the sources, not of a contract."""
        for e in self.out[brand_id]:
            if e["pred"] == "CLIENT_OF" and e["o"] == WBT:
                p = e.get("p", {})
                return {
                    "first_seen": p.get("valid_from"),
                    "last_seen": p.get("valid_to"),
                    "confidence": p.get("confidence"),
                    "n_sources": p.get("n_sources"),
                    "evidence": self.edge_evidence(e, 2),
                    "note": "Datele sunt ale surselor, nu ale unui contract: confirmă intern dacă relația e activă.",
                }
        return None

    def audit_brand(self, brand: str) -> dict[str, Any]:
        bid = self.resolve(brand, "brand")
        if not bid:
            return {"status": "not_found", "brand": brand, "hint": "Brandul nu există în graf; auditul se face doar din brief și web."}
        p = self.props(bid)
        campaigns = []
        agencies: dict[str, set[str]] = defaultdict(set)
        festivals: dict[str, set[str]] = defaultdict(set)
        for cid in self.campaigns_of(bid):
            cp = self.props(cid)
            campaigns.append(
                {
                    "campaign_id": cid,
                    "name": self.name(cid),
                    "campaign_key": cp.get("campaign_key"),
                    "year": cp.get("year"),
                    "format": cp.get("format"),
                    "recognition": cp.get("recognition"),
                    "talents": [self.name(e["s"]) for e in self.inn[cid] if e["pred"] == "PARTICIPATED_IN"],
                }
            )
            for e in self.inn[cid]:
                if e["pred"] == "CREDITED_ON" and self.nodes.get(e["s"], {}).get("type") != "person":
                    agencies[e["s"]].add(self.name(cid))
            for e in self.out[cid]:
                if e["pred"] == "ACTIVATED_AT":
                    festivals[e["o"]].add(self.name(cid))
        for e in self.out[bid]:
            if e["pred"] == "CLIENT_OF":
                agencies[e["o"]].add("client")
        campaigns.sort(key=lambda c: -(c.get("year") or 0))
        talents = self.talents_of(bid)
        comps = []
        for c in self.competitors(bid):
            ct = self.talents_of(c)
            if ct or self.campaigns_of(c):
                comps.append(
                    {
                        "brand_id": c,
                        "name": self.name(c),
                        "last_activity_year": self.props(c).get("last_activity_year"),
                        "n_campaigns": len(self.campaigns_of(c)),
                        "top_talents": [t["name"] for t in ct[:4]],
                    }
                )
        comps.sort(key=lambda c: -(c.get("last_activity_year") or 0))
        return {
            "status": "success",
            "brand_id": bid,
            "brand": self.name(bid),
            "wbt_client": self.wbt_client(bid),
            "category": p.get("category"),
            "subcategory": p.get("subcategory"),
            "industry": p.get("industry"),
            "group": p.get("parent_group"),
            "sibling_brands": [self.name(b) for b in self.siblings(bid)],
            "last_activity_year": p.get("last_activity_year"),
            "campaigns": campaigns,
            "group_campaigns": [
                {"campaign_id": c, "name": self.name(c), "brand": self.name(sb), "year": self.props(c).get("year"),
                 "campaign_key": self.props(c).get("campaign_key")}
                for sb in self.siblings(bid)
                for c in self.campaigns_of(sb)
            ],
            "talents": talents[:15],
            "n_talents": len(talents),
            "n_wbt_talents": sum(t["wbt"] for t in talents),
            "agencies": [{"id": a, "name": self.name(a), "on": sorted(v)} for a, v in agencies.items()],
            "festivals": [{"id": f, "name": self.name(f), "via": sorted(v)} for f, v in festivals.items()],
            "competitors": comps[:8],
            "classification_needs_review": bool(p.get("classification_needs_review")),
        }

    # ── talent side ─────────────────────────────────────────────────────────

    def check_exclusivity(self, talent_ids: Iterable[str], brand: str, window_years: int = 1, ref_year: int | None = None) -> dict[str, Any]:
        """A talent conflicts when they worked with a competitor (same subcategory, other group)
        in a year within `window_years` of `ref_year`. The graph only knows years, not months.
        A competitor tie without a year cannot be placed in or out of the window: "unverified", never "ok" or "warning"."""
        bid = self.resolve(brand, "brand")
        if not bid:
            return {"status": "not_found", "brand": brand}
        ref = ref_year or self.ref_year
        comps = set(self.competitors(bid))
        sibs = set(self.siblings(bid))
        out = []
        for raw in talent_ids:
            tid = self.resolve(raw, "talent")
            if not tid:
                out.append({"talent": raw, "status": "not_found"})
                continue
            conflicts, notes, undated = [], [], []
            for e in self.out[tid]:
                if e["pred"] not in TIE_PREDS:
                    continue
                p, y = e.get("p", {}), _year(e.get("p", {}))
                if e["o"] in comps:
                    rec = {
                        "brand_id": e["o"],
                        "brand": self.name(e["o"]),
                        "years": [_year_min(p), y],
                        "direct": bool(p.get("direct")),
                        "route": p.get("routes"),
                        "evidence": self.edge_evidence(e, 2),
                    }
                    (undated if y is None else conflicts if ref - y <= window_years else notes).append(rec)
                elif e["o"] in sibs:
                    notes.append({"brand_id": e["o"], "brand": self.name(e["o"]), "years": [_year_min(p), y], "same_group": True})
            out.append(
                {
                    "talent_id": tid,
                    "talent": self.name(tid),
                    # conflict: a competitor inside the window; unverified: a competitor, year unknown; warning: an older competitor tie
                    "status": "conflict" if conflicts else "unverified" if undated else "warning" if any(not n.get("same_group") for n in notes) else "ok",
                    "conflicts": conflicts,
                    "undated": undated,
                    "older_or_same_group": notes,
                }
            )
        return {
            "status": "success",
            "brand_id": bid,
            "brand": self.name(bid),
            "subcategory": self.props(bid).get("subcategory"),
            "rule": f"colaborare cu un competitor din aceeași subcategorie în ultimii {window_years} ani față de {ref}",
            "results": out,
        }

    def check_creator(self, brand: str, brand_ties: Iterable[dict], talent_id: str | None = None, window_years: int = 1) -> dict[str, Any]:
        """The exclusivity rule of `check_exclusivity`, for a creator the radar read: their brands come from the posts
        it read ({brand_id, year, videos}), plus the graph's own ties when the creator is already a talent of it."""
        bid = self.resolve(brand, "brand")
        if not bid:
            return {"status": "not_found", "brand": brand}
        ref = self.ref_year
        comps, sibs = set(self.competitors(bid)), set(self.siblings(bid))
        years: dict[str, list[int]] = defaultdict(list)
        videos: dict[str, int] = defaultdict(int)
        for t in brand_ties:
            b, y = t.get("brand_id"), t.get("year")
            if self.nodes.get(b, {}).get("type") == "brand" and isinstance(y, int):
                years[b].append(y)
                videos[b] += int(t.get("videos") or 1)
        conflicts, older, same_group = [], [], []
        for b, ys in years.items():
            rec = {"brand_id": b, "brand": self.name(b), "years": [min(ys), max(ys)], "videos": videos[b]}
            if b == bid:
                continue  # the brand itself: a returning creator, not a conflict
            if b in comps:
                (conflicts if ref - max(ys) <= window_years else older).append(rec)
            elif b in sibs:
                same_group.append(rec)
        tid = talent_id if talent_id in self.nodes and self.nodes[talent_id]["type"] == "talent" else None
        graph = self.check_exclusivity([tid], bid, window_years)["results"][0] if tid else None
        in_graph = (graph or {}).get("status")
        status = ("conflict" if conflicts or in_graph == "conflict" else "unverified" if in_graph == "unverified"
                  else "warning" if older or in_graph == "warning" else "ok")
        return {
            "status": "success",
            "verdict": status,
            "brand_id": bid,
            "brand": self.name(bid),
            "subcategory": self.props(bid).get("subcategory"),
            "n_competitors": len(comps),
            "rule": f"colaborare cu un competitor din aceeași subcategorie în ultimii {window_years} ani față de {ref}",
            "from_posts": {"conflicts": conflicts, "older": older, "same_group": same_group, "brands_read": len(years)},
            "from_graph": graph,
        }

    def check_creator_all(self, brand_ties: Iterable[dict], talent_id: str | None = None, window_years: int = 1) -> dict[str, Any]:
        """`check_creator` against every graph brand that has a competitor, grouped by the brand that causes the clash:
        "worked with Pepsi" → the brands it blocks. With no graph brand seen there is nothing to compare: "unknown", not "ok"."""
        ties = list(brand_ties)
        tid = talent_id if self.nodes.get(talent_id or "", {}).get("type") == "talent" else None
        seen = {t.get("brand_id") for t in ties if self.nodes.get(t.get("brand_id"), {}).get("type") == "brand" and isinstance(t.get("year"), int)}
        seen |= {e["o"] for e in self.out[tid] if e["pred"] in TIE_PREDS} if tid else set()
        targets = [b for b, n in self.nodes.items() if n["type"] == "brand" and self.competitors(b)]
        recent: dict[str, dict] = {}
        older: dict[str, dict] = {}
        undated: dict[str, dict] = {}

        def add(groups: dict[str, dict], rec: dict, source: str, target: str) -> None:
            g = groups.setdefault(rec["brand_id"], {
                "brand_id": rec["brand_id"], "brand": rec["brand"], "subcategory": self.props(rec["brand_id"]).get("subcategory"),
                "last_year": None, "sources": [], "blocks": {}})
            g["last_year"] = max((y for y in (g["last_year"], rec["years"][1]) if y is not None), default=None)
            if source not in g["sources"]:
                g["sources"].append(source)
            g["blocks"][target] = self.name(target)

        blocked, unverified, cautioned = set(), set(), set()
        for b in targets if seen else []:
            res = self.check_creator(b, ties, tid, window_years)
            posts, graph = res["from_posts"], res["from_graph"] or {}
            if res["verdict"] == "conflict":
                blocked.add(b)
                for source, recs in (("posts", posts["conflicts"]), ("graph", graph.get("conflicts", []))):
                    for rec in recs:
                        add(recent, rec, source, b)
            elif res["verdict"] in ("unverified", "warning"):
                (unverified if res["verdict"] == "unverified" else cautioned).add(b)
                for rec in graph.get("undated", []):
                    add(undated, rec, "graph", b)
                for source, recs in (("posts", posts["older"]), ("graph", graph.get("older_or_same_group", []))):
                    for rec in recs:
                        if not rec.get("same_group"):
                            add(older, rec, source, b)

        def rows(groups: dict[str, dict]) -> list[dict]:
            out = [{**g, "blocks": sorted(({"id": i, "name": n} for i, n in g["blocks"].items()), key=lambda x: x["name"].lower())} for g in groups.values()]
            return sorted(out, key=lambda g: (-len(g["blocks"]), g["brand"].lower()))

        return {
            "status": "success",
            "verdict": "unknown" if not seen else "conflict" if blocked else "unverified" if unverified else "warning" if cautioned else "ok",
            "brands_checked": len(targets),
            "brands_seen": sorted((self.name(b) for b in seen), key=str.lower),
            "n_conflict": len(blocked),
            "n_unverified": len(unverified),
            "n_warning": len(cautioned),
            "conflicts": rows(recent),
            "undated": rows(undated),
            "older": rows(older),
            "rule": f"colaborare cu un competitor din aceeași subcategorie în ultimii {window_years} ani față de {self.ref_year}",
        }

    def prospect_layer(self, rows: Iterable[dict]) -> dict[str, Any]:
        """The radar's prospects as a layer over the graph, never part of it: a node each, tied to the graph's brands
        they were seen with, and to their own talent node when the graph already has them."""
        nodes, edges, unplaced = [], [], 0
        for p in rows:
            platform = p.get("platform", "youtube")
            pid = f"prospect:{'ig' if platform == 'instagram' else 'yt'}:{p['channel_id']}"
            ties: dict[str, dict] = {}
            for t in p.get("brand_ties") or []:
                b, y = t.get("brand_id"), t.get("year")
                if self.nodes.get(b, {}).get("type") != "brand":
                    continue
                cur = ties.setdefault(b, {"s": pid, "o": b, "pred": "SEEN_WITH", "year": y, "videos": 0})
                cur["videos"] += int(t.get("videos") or 1)
                if isinstance(y, int) and (cur["year"] is None or y > cur["year"]):
                    cur["year"] = y
            talent = p.get("graph_talent") if self.nodes.get(p.get("graph_talent") or "", {}).get("type") == "talent" else None
            if talent:
                edges.append({"s": pid, "o": talent, "pred": "SAME_AS"})
            edges += ties.values()
            if not ties and not talent:
                unplaced += 1
            nodes.append({
                "id": pid, "platform": platform, "channel_id": p["channel_id"],
                "name": p.get("name") or p.get("handle") or p["channel_id"],  # the name is blanked after 30 days
                "status": p["status"], "decision": ((p.get("radar") or {}).get("recommendation") or {}).get("decision"),
                "talent": talent, "wbt": talent in self.wbt_roster if talent else False,
                "anchors": [talent] if talent else sorted(ties),
            })
        return {"nodes": nodes, "edges": edges, "unplaced": unplaced}

    def match_talents(
        self,
        brand: str | None = None,
        category: str | None = None,
        subcategory: str | None = None,
        k: int = 6,
        roster: str = "wbt",
        exclude_conflicts: bool = True,
    ) -> dict[str, Any]:
        bid = self.resolve(brand, "brand") if brand else None
        category, subcategory = self.resolve_category(category, subcategory)
        if bid and not (category or subcategory):
            category, subcategory = self.props(bid).get("category"), self.props(bid).get("subcategory")
        if not (category or subcategory):
            return {"status": "error", "error_message": "Dă un brand din graf sau o categorie/subcategorie din taxonomie.", "taxonomy": self.taxonomy()}

        rows: dict[str, dict] = {}
        for e in self.edges:
            if e["pred"] not in TIE_PREDS:
                continue
            bp = self.props(e["o"])
            if subcategory and bp.get("subcategory") == subcategory:
                f = 1.0
            elif category and bp.get("category") == category:
                f = 0.5 if subcategory else 1.0
            else:
                continue
            tid = e["s"]
            if roster == "wbt" and tid not in self.wbt_roster:
                continue
            p = e.get("p", {})
            r = rows.setdefault(tid, {"cat": 0.0, "year": None, "brands": [], "edges": []})
            r["cat"] += float(p.get("weight", 0)) * f
            y = _year(p)
            r["year"] = max(filter(None, [r["year"], y]), default=None)
            r["brands"].append({"brand_id": e["o"], "brand": self.name(e["o"]), "year": y, "fit": "subcategorie" if f == 1.0 and subcategory else "categorie"})
            r["edges"].append({"s": e["s"], "o": e["o"], "pred": e["pred"]})

        if not rows:
            return {
                "status": "success", "brand_id": bid, "category": category, "subcategory": subcategory, "roster": roster, "scoring": "",
                "talents": [], "excluded_conflicts": [], "n_candidates": 0, "wbt_roster_without_history": len(self.wbt_roster) if roster == "wbt" else 0,
                "note": "Niciun talent cu istoric în această categorie.",
            }

        max_cat = max(r["cat"] for r in rows.values()) or 1
        max_pr = max((self.algo.get(t, {}).get("pagerank") or 0) for t in rows) or 1
        max_fol = max((self.followers.get(t, {}).get("followers") or 1) for t in rows) or 1
        weights = {"categorie": 0.5, "pagerank": 0.25, "recenta": 0.15, "audienta": 0.10}

        scored = []
        for tid, r in rows.items():
            comp = {
                "categorie": r["cat"] / max_cat,
                "pagerank": (self.algo.get(tid, {}).get("pagerank") or 0) / max_pr,
                "recenta": max(0.0, 1 - (self.ref_year - r["year"]) / 5) if r["year"] else 0.0,
            }
            aud = self.followers.get(tid)
            if aud:
                comp["audienta"] = math.log10(max(aud["followers"], 1)) / math.log10(max(max_fol, 10))
            wsum = sum(weights[c] for c in comp)
            score = sum(weights[c] * v for c, v in comp.items()) / wsum
            reasons = [
                f"{len(r['brands'])} legături în {'subcategoria ' + subcategory if subcategory else 'categoria ' + str(category)}: "
                + ", ".join(sorted({b['brand'] for b in r['brands']})[:4]),
                f"ultima activitate {r['year']}" if r["year"] else "an necunoscut",
            ]
            if bid and any(b["brand_id"] == bid for b in r["brands"]):
                reasons.insert(0, f"a mai lucrat cu {self.name(bid)}")
            scored.append(
                {
                    "talent_id": tid,
                    "name": self.name(tid),
                    "score": round(score, 3),
                    "components": {c: round(v, 3) for c, v in comp.items()},
                    "weights": {c: weights[c] / wsum for c in comp},
                    "audience": aud,
                    "wbt": tid in self.wbt_roster,
                    "label": self.name(self.labels[tid]) if tid in self.labels else None,
                    "community": self.algo.get(tid, {}).get("community_no"),
                    "brands": r["brands"],
                    "last_year": r["year"],
                    "reasons": reasons,
                    "has_pic": tid in self.pics,
                    "_edges": r["edges"],
                }
            )
        scored.sort(key=lambda x: -x["score"])

        excluded: list[dict] = []
        if bid:
            excl = {x["talent_id"]: x for x in self.check_exclusivity([s["talent_id"] for s in scored], bid)["results"]}
            for s in scored:
                x = excl.get(s["talent_id"], {})
                s["exclusivity"] = {
                    "status": x.get("status", "ok"),
                    "conflicts": x.get("conflicts", []),
                    "undated": x.get("undated", []),
                    "history": [n for n in x.get("older_or_same_group", []) if not n.get("same_group")],
                }
            if exclude_conflicts:
                excluded = [s for s in scored if s["exclusivity"]["status"] == "conflict"]
                scored = [s for s in scored if s["exclusivity"]["status"] != "conflict"]

        no_history = 0
        if roster == "wbt":
            with_ties = {e["s"] for e in self.edges if e["pred"] in TIE_PREDS}
            no_history = len(self.wbt_roster - with_ties)
        return {
            "status": "success",
            "brand_id": bid,
            "category": category,
            "subcategory": subcategory,
            "roster": roster,
            "scoring": "categorie 50% · PageRank 25% · recență 15% · audiență 10% (ponderile se renormalizează când lipsește audiența)",
            "talents": scored[:k],
            "excluded_conflicts": [
                {"talent_id": s["talent_id"], "name": s["name"], "score": s["score"], "conflicts": s["exclusivity"]["conflicts"], "_edges": s["_edges"]}
                for s in excluded
            ],
            "n_candidates": len(scored) + len(excluded),
            "wbt_roster_without_history": no_history,
        }

    def talent_profile(self, talent: str) -> dict[str, Any]:
        tid = self.resolve(talent, "talent")
        if not tid:
            return {"status": "not_found", "talent": talent}
        p = self.props(tid)
        ties = sorted(
            (
                {"brand_id": e["o"], "brand": self.name(e["o"]), "weight": round(e["p"].get("weight", 0), 3), "years": [_year_min(e["p"]), _year(e["p"])],
                 "category": self.props(e["o"]).get("category"), "subcategory": self.props(e["o"]).get("subcategory"), "direct": bool(e["p"].get("direct"))}
                for e in self.out[tid]
                if e["pred"] in TIE_PREDS
            ),
            key=lambda r: -(r["years"][1] or 0),
        )
        return {
            "status": "success",
            "talent_id": tid,
            "name": self.name(tid),
            "wbt": tid in self.wbt_roster,
            "label": self.name(self.labels[tid]) if tid in self.labels else None,
            "bio": (p.get("bio_gtu") or p.get("bio") or "")[:600] or None,
            "pagerank": self.algo.get(tid, {}).get("pagerank"),
            "pagerank_rank": self.algo.get(tid, {}).get("pagerank_rank"),
            "community": self.algo.get(tid, {}).get("community_no"),
            "audience": self.audience(tid),
            "accounts": self.accounts.get(tid, []),
            "brands": ties,
            "campaigns": [self.name(e["o"]) for e in self.out[tid] if e["pred"] == "PARTICIPATED_IN"],
            "festivals": [self.name(e["o"]) for e in self.out[tid] if e["pred"] == "APPEARED_AT"],
        }

    def community_peers(self, talent_ids: Iterable[str], limit: int = 6) -> list[dict]:
        comms = {self.algo.get(t, {}).get("community_no") for t in talent_ids} - {None}
        out = []
        for c in self.results.get("algo_communities", []):
            if c.get("community_no") in comms:
                for t in c.get("talents", [])[:limit]:
                    out.append({"talent_id": t["talent_id"], "name": t["name"], "community": c["community_no"]})
        return out

    def influence_map(self, brand: str | None, category: str | None = None, subcategory: str | None = None) -> dict[str, Any]:
        """Influence vectors around a brand: creators/artists, like-minded brands, events, agencies."""
        bid = self.resolve(brand, "brand") if brand else None
        if bid:
            category = category or self.props(bid).get("category")
            subcategory = subcategory or self.props(bid).get("subcategory")
        else:
            category, subcategory = self.resolve_category(category, subcategory)
        match = self.match_talents(brand=bid, category=category, subcategory=subcategory, k=8, roster="all")
        talents = match.get("talents", [])
        tids = [t["talent_id"] for t in talents]
        # Brands that share these talents but are not competitors: partners with a shared audience.
        comps = set(self.competitors(bid)) if bid else set()
        shared: dict[str, set[str]] = defaultdict(set)
        for t in tids:
            for e in self.out[t]:
                if e["pred"] in TIE_PREDS and e["o"] != bid and e["o"] not in comps:
                    if self.props(e["o"]).get("subcategory") != subcategory:
                        shared[e["o"]].add(self.name(t))
        partners = sorted(shared.items(), key=lambda kv: -len(kv[1]))[:8]
        festivals: dict[str, set[str]] = defaultdict(set)
        agencies: dict[str, set[str]] = defaultdict(set)
        for b in [bid, *self.brands_in(category, subcategory)] if bid or subcategory or category else []:
            if not b:
                continue
            for cid in self.campaigns_of(b):
                for e in self.out[cid]:
                    if e["pred"] == "ACTIVATED_AT":
                        festivals[e["o"]].add(self.name(b))
                for e in self.inn[cid]:
                    if e["pred"] == "CREDITED_ON" and self.nodes.get(e["s"], {}).get("type") == "agency":
                        agencies[e["s"]].add(self.name(b))
        vectors = {
            "creatori_si_artisti": [{"id": t["talent_id"], "name": t["name"], "score": t["score"], "wbt": t["wbt"]} for t in talents],
            "branduri_partenere": [{"id": b, "name": self.name(b), "category": self.props(b).get("category"), "via_talents": sorted(v)} for b, v in partners],
            "festivaluri_si_evenimente": [{"id": f, "name": self.name(f), "via_brands": sorted(v)} for f, v in festivals.items()],
            "agentii": [{"id": a, "name": self.name(a), "via_brands": sorted(v)} for a, v in list(agencies.items())[:8]],
        }
        node_ids = [x["id"] for vs in vectors.values() for x in vs] + ([bid] if bid else [])
        return {
            "status": "success",
            "brand_id": bid,
            "category": category,
            "subcategory": subcategory,
            "vectors": vectors,
            "_nodes": node_ids,
        }

    # ── graph payloads for the UI ───────────────────────────────────────────

    def subgraph_edges(self, node_ids: Iterable[str], preds: set[str] | None = None) -> list[dict]:
        ids = set(node_ids)
        return [
            {"s": e["s"], "o": e["o"], "pred": e["pred"]}
            for e in self.edges
            if e["s"] in ids and e["o"] in ids and (preds is None or e["pred"] in preds)
        ]

    def ui_payload(self) -> dict[str, Any]:
        """The graph for the UI: no pictures (served one by one), no DDL or GQL."""
        algo = {
            k: {kk: v.get(kk) for kk in ("pagerank", "pagerank_rank", "community_no", "degree") if v.get(kk) is not None}
            for k, v in self.algo.items()
        }
        return {
            "meta": self.meta,
            "nodes": [
                {
                    "id": n["id"],
                    "type": n["type"],
                    "name": n.get("name"),
                    "wbt": n["id"] in self.wbt_roster,
                    "category": (n.get("p") or {}).get("category"),
                    "subcategory": (n.get("p") or {}).get("subcategory"),
                    "year": (n.get("p") or {}).get("year") or (n.get("p") or {}).get("last_activity_year"),
                    "has_pic": n["id"] in self.pics,
                    **algo.get(n["id"], {}),
                }
                for n in self.nodes.values()
            ],
            "edges": [
                {"s": e["s"], "o": e["o"], "pred": e["pred"], "family": family_of(e["pred"]),
                 "w": round(e.get("p", {}).get("weight", 0), 3) if e["pred"] == "BRAND_TIE" else None, "year": _year(e.get("p", {}))}
                for e in self.edges
            ],
            "families": {k: sorted(v) for k, v in FAMILIES.items()},
            "conflicts": self.conflicts,
            "communities": [
                {"community_no": c.get("community_no"), "n_talents": c.get("n_talents")}
                for c in self.results.get("algo_communities", [])
            ],
        }

    def node_detail(self, node_id: str) -> dict[str, Any] | None:
        n = self.nodes.get(node_id)
        if not n:
            return None
        rels = []
        for e in self.out[node_id] + self.inn[node_id]:
            other = e["o"] if e["s"] == node_id else e["s"]
            rels.append(
                {
                    "pred": e["pred"],
                    "direction": "out" if e["s"] == node_id else "in",
                    "other_id": other,
                    "other": self.name(other),
                    "other_type": self.nodes.get(other, {}).get("type"),
                    "props": {k: v for k, v in (e.get("p") or {}).items() if k in ("weight", "year_min", "year_max", "direct", "roles", "n_sources")},
                    "evidence": self.edge_evidence(e, 3),
                }
            )
        return {
            "node": {"id": n["id"], "type": n["type"], "name": n.get("name"), "p": n.get("p") or {}},
            "wbt": node_id in self.wbt_roster,
            "algo": self.algo.get(node_id),
            "audience": self.audience(node_id),
            "accounts": self.accounts.get(node_id, []),
            "has_pic": node_id in self.pics,
            "relations": rels,
        }


@lru_cache(maxsize=1)
def get_kg() -> KnowledgeGraph:
    return KnowledgeGraph()
