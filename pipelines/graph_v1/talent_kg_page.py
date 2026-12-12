#!/usr/bin/env python3
"""Render an interactive page for the BigQuery property graph talent_knowledge_graph.

Every number on the page comes from a query run here through the BigQuery API (GQL, GRAPH_TABLE or SQL); each
query's text and job stats are embedded so the page can show the GQL behind every panel.
Build the graph first with scripts/talent_kg_bq.py.

    .venv/bin/python scripts/talent_kg_page.py                  # query BigQuery, write JSON + page
    .venv/bin/python scripts/talent_kg_page.py --render-only    # rebuild the page from the saved JSON
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]  # repository root
DATA = ROOT / "data" / "graph_v1"
OUT_DIR = DATA / "wbt" / "kg_bq"
TEMPLATE = Path(__file__).with_name("talent_kg_template.html")
G = "talent_knowledge_graph"

QUERIES: list[dict[str, str]] = [
    {
        "key": "nodes",
        "title": "Every entity, as graph JSON",
        "about": "All nodes carrying the shared Entity label; TO_JSON returns labels and every property.",
        "sql": f"""GRAPH {G}
MATCH (n:Entity)
RETURN TO_JSON(n) AS node""",
    },
    {
        "key": "edges",
        "title": "Every relation between entities",
        "about": "An unlabelled edge pattern matches all edge types: facts, BRAND_TIE and FOLLOWS_ON_INSTAGRAM.",
        "sql": f"""GRAPH {G}
MATCH (a:Entity)-[e]->(b:Entity)
RETURN a.entity_id AS source, b.entity_id AS target, LABELS(e)[OFFSET(0)] AS predicate, TO_JSON(e) AS edge""",
    },
    {
        "key": "accounts",
        "title": "Social accounts",
        "about": "Talent to Account over HAS_ACCOUNT, with how each mapping was verified.",
        "sql": f"""GRAPH {G}
MATCH (t:Talent)-[h:HAS_ACCOUNT]->(a:Account)
RETURN t.entity_id AS entity_id, a.platform AS platform, a.handle AS handle, a.url AS url,
  h.verification_source AS source, h.human_verified AS human_verified""",
    },
    {
        "key": "evidence",
        "title": "Evidence rows behind each fact",
        "about": "Plain SQL: one row per source in kg_evidence, keyed by the fact it supports.",
        "sql": """SELECT fact_id, rel_id, evidence_level, evidence_type, role, platform, year, as_of,
  source_url, checked_at, note
FROM kg_evidence
ORDER BY fact_id, rel_id""",
    },
    {
        "key": "pics",
        "title": "Profile pictures",
        "about": "Pictures exist only for talents linked to the Instagram follow network.",
        "sql": """SELECT l.entity_id, w.profile_pic
FROM kg_wbt_link AS l
JOIN wbt_talent AS w ON w.handle = l.wbt_handle
WHERE w.profile_pic IS NOT NULL""",
    },
    {
        "key": "brands",
        "title": "Brands ranked by weighted ties",
        "about": "BRAND_TIE adds a direct collaboration (1.0 if disclosed, 0.5 otherwise) to 1 / participants for "
        "each campaign route, so a 12-creator show counts far less than an individual deal.",
        "sql": f"""GRAPH {G}
MATCH (t:Talent)-[x:BRAND_TIE]->(b:Brand)
LET brand_id = b.entity_id
LET brand = b.name
RETURN brand_id, brand, COUNT(*) AS talents, ROUND(SUM(x.weight), 2) AS weighted,
  COUNTIF(x.direct) AS direct, COUNTIF(x.direct_tier >= 3) AS disclosed
GROUP BY brand_id, brand
ORDER BY weighted DESC, talents DESC
LIMIT 12""",
    },
    {
        "key": "talents",
        "title": "Talents ranked by weighted brand ties",
        "about": "The same weights summed per talent; disclosed = direct ties with tier 3-4 evidence.",
        "sql": f"""GRAPH {G}
MATCH (t:Talent)-[x:BRAND_TIE]->(b:Brand)
LET talent_id = t.entity_id
LET talent = t.name
RETURN talent_id, talent, COUNT(*) AS brands, ROUND(SUM(x.weight), 2) AS weighted,
  COUNTIF(x.direct_tier >= 3) AS disclosed
GROUP BY talent_id, talent
ORDER BY weighted DESC, brands DESC
LIMIT 10""",
    },
    {
        "key": "groups",
        "title": "Group campaigns",
        "about": "Campaign nodes flagged is_group_campaign (8 or more participating talents).",
        "sql": f"""GRAPH {G}
MATCH (c:Campaign {{is_group_campaign: TRUE}})
RETURN c.entity_id AS campaign_id, c.name AS campaign, c.year AS year,
  c.n_participants AS participants, c.n_brands AS brands
ORDER BY participants DESC""",
    },
    {
        "key": "tiers",
        "title": "Evidence tier of direct collaborations",
        "about": "Highest LN evidence tier on each WORKED_WITH fact: L1 agency post, L3 disclosure, L4 paid flag.",
        "sql": f"""GRAPH {G}
MATCH (t:Talent)-[w:WORKED_WITH]->(b:Brand)
LET tier = w.max_evidence_tier
RETURN tier, COUNT(*) AS facts, COUNTIF(w.n_sources > 1) AS multi_source
GROUP BY tier
ORDER BY tier DESC""",
    },
    {
        "key": "recency",
        "title": "WBT roster: current or past",
        "about": "REPRESENTED_BY facts into the WBT agency node, split by recency (latest evidence 2025 or later).",
        "sql": f"""GRAPH {G}
MATCH (t:Talent)-[r:REPRESENTED_BY]->(a:Agency)
LET agency = a.name
LET recency = r.recency
RETURN agency, recency, COUNT(*) AS talents
GROUP BY agency, recency""",
    },
    {
        "key": "credits",
        "title": "Who gets campaign credit",
        "about": "CREDITED_ON edges reach Campaign from agencies, companies and still-unclassified names.",
        "sql": f"""GRAPH {G}
MATCH (x:Entity)-[:CREDITED_ON]->(c:Campaign)
LET who_id = x.entity_id
LET who = x.name
LET kind = x.entity_type
RETURN who_id, who, kind, COUNT(*) AS campaigns
GROUP BY who_id, who, kind
ORDER BY campaigns DESC
LIMIT 10""",
    },
    {
        "key": "overlap",
        "title": "Do talents who follow each other share brands?",
        "about": "Among the talents linked to the Instagram follow network: share of ordered pairs with a common "
        "brand, for pairs with and without a FOLLOWS_ON_INSTAGRAM edge.",
        "sql": f"""WITH net AS (
  SELECT * FROM GRAPH_TABLE({G}
    MATCH (t:Talent) WHERE t.ig_network_handle IS NOT NULL RETURN t.entity_id AS id)),
follows AS (
  SELECT * FROM GRAPH_TABLE({G}
    MATCH (a:Talent)-[:FOLLOWS_ON_INSTAGRAM]->(b:Talent) RETURN a.entity_id AS a, b.entity_id AS b)),
shared AS (
  SELECT DISTINCT * FROM GRAPH_TABLE({G}
    MATCH (a:Talent)-[:WORKED_WITH]->(:Brand)<-[:WORKED_WITH]-(b:Talent)
    WHERE a != b
    RETURN a.entity_id AS a, b.entity_id AS b))
SELECT f.a IS NOT NULL AS follows, COUNT(*) AS pairs, COUNTIF(s.a IS NOT NULL) AS share_brand,
  ROUND(COUNTIF(s.a IS NOT NULL) / COUNT(*), 3) AS rate
FROM net AS x CROSS JOIN net AS y
LEFT JOIN follows AS f ON f.a = x.id AND f.b = y.id
LEFT JOIN shared AS s ON s.a = x.id AND s.b = y.id
WHERE x.id != y.id
GROUP BY 1""",
    },
    {
        "key": "owners",
        "title": "Brand groups by talent ties",
        "about": "Two hops: talent BRAND_TIE brand IN_GROUP group. Brands owned by the same group are counted together.",
        "sql": f"""GRAPH {G}
MATCH (t:Talent)-[e:BRAND_TIE]->(b:Brand)-[:IN_GROUP]->(g:BrandGroup)
RETURN g.entity_id AS group_id, g.name AS grp,
  COUNT(DISTINCT b.entity_id) AS brands, COUNT(DISTINCT t.entity_id) AS talents,
  ROUND(SUM(e.weight), 1) AS weighted,
  ARRAY_AGG(DISTINCT b.name ORDER BY b.name) AS brand_names
GROUP BY group_id, grp
ORDER BY weighted DESC
LIMIT 12""",
    },
    {
        "key": "conflicts",
        "title": "Possible exclusivity conflicts",
        "about": "The view kg_v_brand_conflicts wraps a GRAPH_TABLE pattern: one talent tied to two brands of the same "
        "subcategory owned by different groups, then compares the years of the two ties.",
        "sql": """SELECT talent_id, talent, category, subcategory, brand_1_id, brand_1, route_1, from_1, to_1,
  brand_2_id, brand_2, route_2, from_2, to_2, strength, timing, years_apart, latest_year
FROM kg_v_brand_conflicts
-- the view: GRAPH_TABLE(talent_knowledge_graph
--   MATCH (b1:Brand)<-[e1:BRAND_TIE]-(t:Talent)-[e2:BRAND_TIE]->(b2:Brand)
--   WHERE b1.subcategory = b2.subcategory
--     AND COALESCE(b1.group_id, b1.entity_id) != COALESCE(b2.group_id, b2.entity_id) ...)
-- timing = overlapping when GREATEST(from_1, from_2) <= LEAST(to_1, to_2)
ORDER BY CASE timing WHEN 'overlapping' THEN 1 WHEN 'unknown' THEN 2 ELSE 3 END, strength, latest_year DESC, talent""",
    },
    {
        "key": "algo_nodes",
        "optional": True,
        "title": "PageRank, components and communities per talent and brand",
        "about": "Plain SQL over kg_algo_node_metrics, written by scripts/talent_kg_algorithms.py: weighted PageRank on "
        "the talent - brand network read with GRAPH_TABLE (1.0 = an average node), connected components, and the "
        "label-propagation community of each talent.",
        "sql": """SELECT node_id, node_type, degree, weighted_degree, n_subcategories, pagerank, pagerank_rank,
  component_brand, component_category, community_no, community_label_stable
FROM kg_algo_node_metrics
ORDER BY node_type, pagerank DESC""",
    },
    {
        "key": "algo_communities",
        "optional": True,
        "title": "Communities of talents with similar brand portfolios",
        "about": "Plain SQL over kg_algo_community: label propagation on kg_algo_talent_similarity (two talents are "
        "similar when they share brands, or brands of the same subcategory at a quarter of the weight).",
        "sql": """SELECT community_no, n_talents, n_unstable, talents, top_subcategories, top_brands, internal_weight, modularity
FROM kg_algo_community
ORDER BY community_no""",
    },
    {
        "key": "algo_components",
        "optional": True,
        "title": "Connected components",
        "about": "Plain SQL over kg_algo_component: components of the talent - brand network, and of the same network "
        "with one node per brand subcategory.",
        "sql": """SELECT network, component_no, ANY_VALUE(n_talents) AS n_talents, ANY_VALUE(n_nodes) AS n_nodes
FROM kg_algo_component
GROUP BY network, component_no
ORDER BY network, component_no""",
    },
    {
        "key": "algo_graph",
        "optional": True,
        "title": "Communities read back from Talent node properties",
        "about": "GQL over the graph itself: kg_n_talent, the view behind Talent nodes, reads kg_algo_node_metrics at "
        "query time, so pagerank, pagerank_rank, community_no and community_label_stable are node properties and a "
        "new run of the algorithms shows up here without rebuilding the graph.",
        "sql": f"""GRAPH {G}
MATCH (t:Talent)
WHERE t.community_no IS NOT NULL
RETURN t.community_no AS community_no, COUNT(*) AS talents,
  ARRAY_AGG(t.entity_id ORDER BY t.pagerank DESC LIMIT 1)[OFFSET(0)] AS most_central_id,
  ARRAY_AGG(t.name ORDER BY t.pagerank DESC LIMIT 1)[OFFSET(0)] AS most_central,
  ROUND(MAX(t.pagerank), 2) AS top_pagerank,
  COUNTIF(NOT t.community_label_stable) AS border
GROUP BY community_no
ORDER BY community_no""",
    },
    {
        "key": "algo_runs",
        "optional": True,
        "title": "Algorithm runs",
        "about": "Plain SQL over kg_algo_runs: the latest run of each iterative algorithm.",
        "sql": """SELECT algorithm, params, run_at, iterations, converged, last_change, note
FROM kg_algo_runs
QUALIFY ROW_NUMBER() OVER (PARTITION BY algorithm, params ORDER BY run_at DESC) = 1
ORDER BY algorithm, params""",
    },
    {
        "key": "gaps",
        "title": "Data gaps",
        "about": "Plain SQL over kg_data_gaps: one row per missing piece of information; priority 1 blocks an analysis.",
        "sql": """SELECT priority, entity_type, gap, COUNT(*) AS n,
  ARRAY_AGG(STRUCT(entity_id, name, detail) ORDER BY name) AS items
FROM kg_data_gaps
GROUP BY priority, entity_type, gap
ORDER BY priority, n DESC""",
    },
    {
        "key": "unresolved",
        "title": "Open questions",
        "about": "Plain SQL over kg_unresolved: items the collection could not settle.",
        "sql": "SELECT item_id, source_table, name, context, reason, context_entity_id FROM kg_unresolved ORDER BY item_id",
    },
    {
        "key": "ddl",
        "title": "Graph definition",
        "about": "INFORMATION_SCHEMA.PROPERTY_GRAPHS keeps the DDL of every property graph in the dataset.",
        "sql": f"""SELECT ddl FROM __DATASET__.INFORMATION_SCHEMA.PROPERTY_GRAPHS
WHERE property_graph_name = '{G}'""",
    },
]


def log(msg: str) -> None:
    print(f"[kg-page] {msg}", file=sys.stderr, flush=True)


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def as_json(v: Any) -> Any:
    return json.loads(v) if isinstance(v, str) else v


def compact(d: dict, drop: tuple[str, ...] = ()) -> dict:
    """Drop nulls, empty arrays and redundant keys so the embedded payload stays small."""
    return {k: v for k, v in d.items() if k not in drop and v is not None and v != []}


def query_all(project: str, dataset: str) -> dict:
    from google.api_core.exceptions import NotFound  # noqa: PLC0415
    from google.cloud import bigquery  # noqa: PLC0415

    ds = f"{project}.{dataset}"
    location = bigquery.Client(project=project).get_dataset(ds).location
    client = bigquery.Client(project=project, location=location)
    cfg = bigquery.QueryJobConfig(default_dataset=ds)
    results, stats = {}, []
    for q in QUERIES:
        t0 = time.perf_counter()
        q = {**q, "sql": q["sql"].replace("__DATASET__", dataset)}
        try:
            job = client.query(q["sql"], job_config=cfg)
            rows = [dict(r.items()) for r in job.result()]
        except NotFound as e:
            if not q.get("optional"):
                raise
            log(f"{q['key']:<10} skipped: {e.message} (run scripts/talent_kg_algorithms.py)")
            results[q["key"]] = []
            continue
        results[q["key"]] = rows
        stats.append({**q, "job_id": job.job_id, "bytes_processed": job.total_bytes_processed or 0,
                      "cache_hit": bool(job.cache_hit), "ms": round((time.perf_counter() - t0) * 1000),
                      "rows": len(rows)})  # fmt: skip
        log(f"{q['key']:<10} {len(rows):>4} rows  {stats[-1]['ms']} ms")

    nodes = []
    for r in results["nodes"]:
        n = as_json(r["node"])
        p = n["properties"]
        nodes.append({"id": p["entity_id"], "type": p["entity_type"], "name": p["name"],
                      "p": compact(p, ("entity_id", "entity_type", "name"))})  # fmt: skip
    edges = [
        {"s": r["source"], "o": r["target"], "pred": r["predicate"],
         "p": compact(as_json(r["edge"])["properties"], ("subject_id", "object_id", "talent_id", "brand_id", "tie_id", "fact_id"))}
        for r in results["edges"]
    ]  # fmt: skip
    evidence: dict[str, list] = {}
    for r in results["evidence"]:
        evidence.setdefault(r.pop("fact_id"), []).append(compact(r))
    accounts: dict[str, list] = {}
    for r in results["accounts"]:
        accounts.setdefault(r.pop("entity_id"), []).append(compact(r))
    ddl = results["ddl"][0]["ddl"] if results["ddl"] else ""
    sample_edge = next((as_json(r["edge"]) for r in results["edges"] if r["predicate"] == "BRAND_TIE"), None)
    return {
        "bq": {
            "project": project,
            "dataset": ds,
            "graph": f"{ds}.{G}",
            "location": location,
            "generated_at": datetime.now(UTC).isoformat(),
        },  # fmt: skip
        "nodes": nodes,
        "edges": edges,
        "evidence": evidence,
        "accounts": accounts,
        "pics": {r["entity_id"]: r["profile_pic"] for r in results["pics"]},
        "results": {
            k: results[k]
            for k in ("brands", "talents", "groups", "tiers", "recency", "credits", "overlap", "owners", "conflicts", "gaps",
                      "algo_nodes", "algo_communities", "algo_components", "algo_runs", "algo_graph")
        },
        "unresolved": results["unresolved"],
        "ddl": ddl,
        "sample": {"node": as_json(results["nodes"][0]["node"]), "edge": sample_edge},
        "queries": [
            {
                k: s[k]
                for k in (
                    "key",
                    "title",
                    "about",
                    "sql",
                    "job_id",
                    "bytes_processed",
                    "cache_hit",
                    "ms",
                    "rows",
                )
            }
            for s in stats
        ],  # fmt: skip
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", default="global-records-group-e-dev")
    p.add_argument("--dataset", default="warehouse_dev")
    p.add_argument("--out-dir", type=Path, default=OUT_DIR)
    p.add_argument("--template", type=Path, default=TEMPLATE)
    p.add_argument("--render-only", action="store_true", help="skip BigQuery, use the saved JSON")
    args = p.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    data_path = args.out_dir / "kg_graph.json"
    if not args.render_only:
        payload = query_all(args.project, args.dataset)
        data_path.write_text(json.dumps(payload, ensure_ascii=False, default=str), encoding="utf-8")
        log(f"wrote {rel(data_path)} ({data_path.stat().st_size // 1024} KB)")
    blob = data_path.read_text(encoding="utf-8").replace("</", "<\\/")
    out = args.out_dir / "index.html"
    out.write_text(args.template.read_text(encoding="utf-8").replace("__DATA__", blob), encoding="utf-8")
    log(f"wrote {rel(out)} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
