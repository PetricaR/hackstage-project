#!/usr/bin/env python3
"""Rebuild the WBT talent network on BigQuery Graph and render a graph page from GQL query results.

Steps (all by default; pick with --steps):
  load    read the DATA blob embedded in data/wbt/graph/index.html and load it into BigQuery tables
            wbt_tier, wbt_talent, wbt_talent_follows, wbt_talent_graph_snapshot
  graph   CREATE OR REPLACE PROPERTY GRAPH wbt_talent_graph over those tables
            nodes  Talent (wbt_talent), Tier (wbt_tier)
            edges  FOLLOWS (wbt_talent_follows), IN_TIER (wbt_talent: handle -> tier)
  query   run GQL (GRAPH ... MATCH, GRAPH_TABLE, ANY SHORTEST, quantified paths) through the BigQuery API,
          materialise wbt_talent_shortest_paths and wbt_talent_graph_metrics, write talent_graph_bq.json
  render  fill scripts/talent_graph_bq_template.html with that JSON -> data/wbt/graph_bq/index.html

Needs Application Default Credentials with BigQuery access to the project:
    gcloud auth application-default login
    .venv/bin/python scripts/talent_graph_bq.py
    .venv/bin/python scripts/talent_graph_bq.py --steps render      # re-render without touching BigQuery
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
SRC_HTML = DATA / "wbt" / "graph" / "index.html"
OUT_DIR = DATA / "wbt" / "graph_bq"
TEMPLATE = Path(__file__).with_name("talent_graph_bq_template.html")
MAX_HOPS = 6  # upper bound for the ANY SHORTEST quantifier

# Affiliation tiers: the same legend the original page hard-codes, stored here as Tier nodes.
TIERS = [
    ("CONFIRMED_WBT", "Confirmed", "WBT roster", "#e5a50a", "Represented by WBT, confirmed on official channels"),
    ("INDUSTRY_ASSOCIATED", "Listed with", "Industry associates", "#a9b443", "Listed with WBT in industry directories"),
    ("PROJECT_COLLAB", "Campaign", "Collaborators", "#7dbd8c", "Worked with WBT on specific campaigns"),
    ("HISTORICAL_GTU", "Historical", "GTU roster 2018", "#4fb8c2", "On the original Global Talent United roster; current status unconfirmed"),
    ("UNKNOWN", "Other", "Talents", "#b9bec4", "No affiliation data"),
]  # fmt: skip


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def log(msg: str) -> None:
    print(f"[bq-graph] {msg}", file=sys.stderr, flush=True)


def extract_data(html: Path) -> dict:
    """The page embeds its dataset as `const DATA = {...};` - decode exactly that JSON object."""
    text = html.read_text(encoding="utf-8")
    marker = "const DATA = "
    start = text.index(marker) + len(marker)
    data, _ = json.JSONDecoder().raw_decode(text, start)
    return data


# ---------------------------------------------------------------------------------------------- DDL


def ddl(ds: str) -> list[str]:
    return [
        f"""CREATE OR REPLACE TABLE `{ds}.wbt_tier` (
  tier STRING NOT NULL OPTIONS(description = 'Affiliation tier key'),
  short_label STRING, label STRING, description STRING, color STRING, sort_order INT64,
  PRIMARY KEY (tier) NOT ENFORCED
) OPTIONS(description = 'WBT talent affiliation tiers (Tier nodes of wbt_talent_graph)')""",
        f"""CREATE OR REPLACE TABLE `{ds}.wbt_talent` (
  handle STRING NOT NULL OPTIONS(description = 'Instagram handle, lower case'),
  talent_id STRING, stage_name STRING, tier STRING, talent_type STRING, niche STRING, match_confidence STRING,
  ig_user_id INT64, ig_full_name STRING, followers INT64, following_count INT64, verified BOOL,
  following_checked BOOL OPTIONS(description = 'TRUE when every outgoing follow to the other talents was checked'),
  profile_pic STRING OPTIONS(description = 'Profile picture thumbnail as a data: URI'),
  collected_at TIMESTAMP,
  PRIMARY KEY (handle) NOT ENFORCED,
  FOREIGN KEY (tier) REFERENCES `{ds}.wbt_tier` (tier) NOT ENFORCED
) OPTIONS(description = 'WBT talents with Instagram stats (Talent nodes of wbt_talent_graph)')""",
        f"""CREATE OR REPLACE TABLE `{ds}.wbt_talent_follows` (
  src_handle STRING NOT NULL, dst_handle STRING NOT NULL,
  is_mutual BOOL, reverse_checked BOOL OPTIONS(description = 'FALSE when dst_handle following list was not checked'),
  collected_at TIMESTAMP,
  PRIMARY KEY (src_handle, dst_handle) NOT ENFORCED,
  FOREIGN KEY (src_handle) REFERENCES `{ds}.wbt_talent` (handle) NOT ENFORCED,
  FOREIGN KEY (dst_handle) REFERENCES `{ds}.wbt_talent` (handle) NOT ENFORCED
) OPTIONS(description = 'Instagram follows between WBT talents (FOLLOWS edges of wbt_talent_graph)')""",
        f"""CREATE OR REPLACE TABLE `{ds}.wbt_talent_graph_snapshot` (
  collected_at TIMESTAMP, loaded_at TIMESTAMP, talents INT64, follows INT64, unchecked_pairs INT64, source STRING
) OPTIONS(description = 'Provenance of the wbt_talent_graph load')""",
    ]


def graph_ddl(ds: str) -> str:
    return f"""CREATE OR REPLACE PROPERTY GRAPH `{ds}.wbt_talent_graph`
  NODE TABLES (
    `{ds}.wbt_talent` AS Talent
      KEY (handle)
      LABEL Talent PROPERTIES ALL COLUMNS EXCEPT (profile_pic),
    `{ds}.wbt_tier` AS Tier
      KEY (tier)
      LABEL Tier
  )
  EDGE TABLES (
    `{ds}.wbt_talent_follows` AS Follows
      KEY (src_handle, dst_handle)
      SOURCE KEY (src_handle) REFERENCES Talent (handle)
      DESTINATION KEY (dst_handle) REFERENCES Talent (handle)
      LABEL FOLLOWS,
    `{ds}.wbt_talent` AS InTier
      KEY (handle)
      SOURCE KEY (handle) REFERENCES Talent (handle)
      DESTINATION KEY (tier) REFERENCES Tier (tier)
      LABEL IN_TIER NO PROPERTIES
  )"""


# ------------------------------------------------------------------------------------------ queries


def queries() -> list[dict[str, str]]:
    """GQL / SQL+GRAPH_TABLE statements, run with the dataset as default so names stay short on the page."""
    G = "wbt_talent_graph"
    return [
        {
            "key": "talents",
            "title": "Talent nodes with their tier",
            "about": "GRAPH_TABLE turns a GQL match into rows; TO_JSON gives BigQuery's graph-element JSON. "
            "The picture is joined back from the table because the graph leaves it out of the properties.",
            "sql": f"""SELECT g.talent, g.tier, t.profile_pic
FROM GRAPH_TABLE(
  {G}
  MATCH (t:Talent)-[:IN_TIER]->(tier:Tier)
  RETURN t.handle AS handle, TO_JSON(t) AS talent, tier.tier AS tier
) AS g
JOIN wbt_talent AS t USING (handle)""",
        },
        {
            "key": "tiers",
            "title": "Tier nodes",
            "about": "Every Tier node, as graph JSON.",
            "sql": f"""GRAPH {G}
MATCH (tier:Tier)
RETURN TO_JSON(tier) AS tier""",
        },
        {
            "key": "follows",
            "title": "FOLLOWS edges",
            "about": "Each directed follow between two talents.",
            "sql": f"""GRAPH {G}
MATCH (a:Talent)-[f:FOLLOWS]->(b:Talent)
RETURN a.handle AS source, b.handle AS target, f.is_mutual AS mutual, f.reverse_checked AS reverse_checked""",
        },
        {
            "key": "paths",
            "title": "Shortest follow route between every pair",
            "about": f"ANY SHORTEST over a quantified edge pattern (1 to {MAX_HOPS} hops), stored as a table. "
            "The route lists the handles along one shortest path.",
            "sql": f"""CREATE OR REPLACE TABLE wbt_talent_shortest_paths AS
SELECT * FROM GRAPH_TABLE(
  {G}
  MATCH ANY SHORTEST (a:Talent)-[e:FOLLOWS]->{{1,{MAX_HOPS}}}(b:Talent)
  WHERE a != b
  LET route = ARRAY_CONCAT([a.handle], ARRAY_AGG(e.dst_handle))
  RETURN a.handle AS source, b.handle AS target, ARRAY_LENGTH(e) AS hops, route
)""",
            "read": "SELECT source, target, hops, route FROM wbt_talent_shortest_paths",
        },
        {
            "key": "metrics",
            "title": "Centrality per talent",
            "about": "Degree from single-hop matches, 2-hop reach from a {1,2} quantified pattern, harmonic closeness "
            "from the shortest distances, and betweenness: BigQuery has no ALL SHORTEST yet, so every ACYCLIC path "
            "as long as the pair's shortest distance is enumerated, and each pair's credit is split across them. "
            "Stored as a table.",
            "sql": f"""CREATE OR REPLACE TABLE wbt_talent_graph_metrics AS
WITH
talents AS (
  SELECT * FROM GRAPH_TABLE({G}
    MATCH (t:Talent) RETURN t.handle AS handle, t.following_checked AS checked)),
follows AS (
  SELECT * FROM GRAPH_TABLE({G}
    MATCH (a:Talent)-[f:FOLLOWS]->(b:Talent)
    RETURN a.handle AS src, b.handle AS dst, f.is_mutual AS mutual)),
reach2 AS (
  SELECT * FROM GRAPH_TABLE({G}
    MATCH (a:Talent)-[:FOLLOWS]->{{1,2}}(b:Talent)
    WHERE a != b
    RETURN DISTINCT a.handle AS src, b.handle AS dst)),
triangles AS (
  SELECT * FROM GRAPH_TABLE({G}
    MATCH (a:Talent)-[:FOLLOWS {{is_mutual: TRUE}}]->(b:Talent)-[:FOLLOWS {{is_mutual: TRUE}}]->(c:Talent)
          -[:FOLLOWS {{is_mutual: TRUE}}]->(a)
    WHERE a.handle < b.handle AND b.handle < c.handle
    RETURN a.handle AS a, b.handle AS b, c.handle AS c)),
paths AS (SELECT * FROM wbt_talent_shortest_paths),
all_shortest AS (
  SELECT g.source, g.target, g.route
  FROM GRAPH_TABLE({G}
    MATCH ACYCLIC (a:Talent)-[e:FOLLOWS]->{{1,__DIAMETER__}}(b:Talent)
    WHERE a != b
    LET route = ARRAY_CONCAT([a.handle], ARRAY_AGG(e.dst_handle))
    RETURN a.handle AS source, b.handle AS target, ARRAY_LENGTH(e) AS hops, route) AS g
  JOIN paths USING (source, target, hops)),
sigma AS (SELECT source, target, COUNT(*) AS n_paths FROM all_shortest GROUP BY source, target),
n AS (SELECT COUNT(*) - 1 AS peers FROM talents),
deg_in AS (SELECT dst AS handle, COUNT(*) AS in_degree FROM follows GROUP BY dst),
deg_out AS (SELECT src AS handle, COUNT(*) AS out_degree, COUNTIF(mutual) AS mutual_ties FROM follows GROUP BY src),
r_out AS (SELECT src AS handle, COUNT(*) AS reach_out_2 FROM reach2 GROUP BY src),
r_in AS (SELECT dst AS handle, COUNT(*) AS reach_in_2 FROM reach2 GROUP BY dst),
c_in AS (SELECT target AS handle, SUM(1 / hops) AS harmonic_in, COUNT(*) AS reached_by FROM paths GROUP BY target),
c_out AS (SELECT source AS handle, SUM(1 / hops) AS harmonic_out, COUNT(*) AS reaches FROM paths GROUP BY source),
broker AS (
  SELECT h AS handle, SUM(1 / sigma.n_paths) AS betweenness,
    COUNT(DISTINCT FORMAT('%s|%s', source, target)) AS broker_pairs
  FROM all_shortest JOIN sigma USING (source, target), UNNEST(route) AS h WITH OFFSET i
  WHERE i > 0 AND i < ARRAY_LENGTH(route) - 1
  GROUP BY h),
tri AS (SELECT h AS handle, COUNT(*) AS triangles FROM triangles, UNNEST([a, b, c]) AS h GROUP BY h)
SELECT
  t.handle, t.checked,
  IFNULL(deg_in.in_degree, 0) AS in_degree,
  IF(t.checked, IFNULL(deg_out.out_degree, 0), NULL) AS out_degree,
  IF(t.checked, IFNULL(deg_out.mutual_ties, 0), NULL) AS mutual_ties,
  IFNULL(r_in.reach_in_2, 0) AS reach_in_2,
  IF(t.checked, IFNULL(r_out.reach_out_2, 0), NULL) AS reach_out_2,
  IFNULL(c_in.reached_by, 0) AS reached_by,
  ROUND(IFNULL(c_in.harmonic_in, 0) / n.peers, 4) AS closeness_in,
  IF(t.checked, ROUND(IFNULL(c_out.harmonic_out, 0) / n.peers, 4), NULL) AS closeness_out,
  ROUND(IFNULL(broker.betweenness, 0), 2) AS betweenness,
  IFNULL(broker.broker_pairs, 0) AS broker_pairs,
  IFNULL(tri.triangles, 0) AS triangles
FROM talents AS t CROSS JOIN n
LEFT JOIN deg_in USING (handle) LEFT JOIN deg_out USING (handle)
LEFT JOIN r_in USING (handle) LEFT JOIN r_out USING (handle)
LEFT JOIN c_in USING (handle) LEFT JOIN c_out USING (handle)
LEFT JOIN broker USING (handle) LEFT JOIN tri USING (handle)""",
            "read": "SELECT * FROM wbt_talent_graph_metrics",
        },
        {
            "key": "triangles",
            "title": "Mutual triangles",
            "about": "Three talents who all follow each other: a cycle pattern that reuses the variable a.",
            "sql": f"""GRAPH {G}
MATCH (a:Talent)-[:FOLLOWS {{is_mutual: TRUE}}]->(b:Talent)-[:FOLLOWS {{is_mutual: TRUE}}]->(c:Talent)
      -[:FOLLOWS {{is_mutual: TRUE}}]->(a)
WHERE a.handle < b.handle AND b.handle < c.handle
RETURN a.handle AS a, b.handle AS b, c.handle AS c""",
        },
        {
            "key": "intros",
            "title": "Suggested introductions",
            "about": "Friend-of-friend: a talent does not follow b yet, but follows people who do. "
            "Only talents whose following list was checked are suggested, since for the rest a missing follow is unknown.",
            "sql": f"""GRAPH {G}
MATCH (a:Talent {{following_checked: TRUE}})-[:FOLLOWS]->(m:Talent)-[:FOLLOWS]->(b:Talent)
WHERE a != b AND NOT EXISTS {{ MATCH (x:Talent)-[:FOLLOWS]->(y:Talent) WHERE x = a AND y = b }}
LET src = a.handle
LET dst = b.handle
RETURN src, dst, COUNT(DISTINCT m.handle) AS bridges, ARRAY_AGG(DISTINCT m.handle) AS via
GROUP BY src, dst
ORDER BY bridges DESC, src, dst
LIMIT 500""",
        },
        {
            "key": "tier_mix",
            "title": "Follows between tiers",
            "about": "A five-element path through Tier nodes: Tier <- Talent -> Talent -> Tier.",
            "sql": f"""GRAPH {G}
MATCH (ta:Tier)<-[:IN_TIER]-(a:Talent)-[:FOLLOWS]->(b:Talent)-[:IN_TIER]->(tb:Tier)
LET from_tier = ta.tier
LET to_tier = tb.tier
RETURN from_tier, to_tier, COUNT(*) AS follows
GROUP BY from_tier, to_tier""",
        },
        {
            "key": "snapshot",
            "title": "Load provenance",
            "about": "Plain SQL over the snapshot table.",
            "sql": "SELECT * FROM wbt_talent_graph_snapshot",
        },
    ]


# ---------------------------------------------------------------------------------------- BigQuery


def bq_client(project: str, dataset: str):
    from google.cloud import bigquery  # noqa: PLC0415 - only needed when talking to BigQuery

    location = bigquery.Client(project=project).get_dataset(f"{project}.{dataset}").location
    return bigquery, bigquery.Client(project=project, location=location)


def run(client, sql: str, ds: str | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    from google.cloud import bigquery  # noqa: PLC0415

    t0 = time.perf_counter()
    job = client.query(sql, job_config=bigquery.QueryJobConfig(default_dataset=ds) if ds else None)
    rows = [dict(r.items()) for r in job.result()]
    stats = {
        "job_id": job.job_id,
        "location": job.location,
        "bytes_processed": job.total_bytes_processed or 0,
        "slot_ms": job.slot_millis or 0,
        "ms": round((time.perf_counter() - t0) * 1000),
        "statement": job.statement_type,
        "cache_hit": bool(job.cache_hit),
    }
    return rows, stats


def as_json(v: Any) -> Any:
    """JSON columns arrive parsed in recent clients and as strings in older ones."""
    return json.loads(v) if isinstance(v, str) else v


def step_load(bq, client, ds: str, data: dict) -> None:
    for stmt in ddl(ds):
        run(client, stmt)
    collected = (
        datetime.fromisoformat(data["collected_at"]).astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S.%f UTC")
    )
    known = {t[0] for t in TIERS}
    tiers = [
        {"tier": k, "short_label": s, "label": b, "color": c, "description": d, "sort_order": i}
        for i, (k, s, b, c, d) in enumerate(TIERS)
    ]
    talents = [
        {
            "handle": n["id"],
            "talent_id": n.get("talent_id"),
            "stage_name": n.get("name"),
            "tier": n.get("group") if n.get("group") in known else "UNKNOWN",
            "talent_type": n.get("talent_type"),
            "niche": n.get("niche"),
            "match_confidence": n.get("match_confidence"),
            "ig_user_id": n.get("user_id"),
            "ig_full_name": n.get("ig_name"),
            "followers": n.get("followers"),
            "following_count": n.get("following"),
            "verified": n.get("verified"),
            "following_checked": n.get("checked", True),
            "profile_pic": n.get("pic") or None,
            "collected_at": collected,
        }
        for n in data["nodes"]
    ]
    follows = [
        {
            "src_handle": e["source"],
            "dst_handle": e["target"],
            "is_mutual": bool(e.get("mutual")),
            "reverse_checked": e.get("reverse_checked", True),
            "collected_at": collected,
        }
        for e in data["edges"]
    ]
    snapshot = [
        {
            "collected_at": collected,
            "loaded_at": datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S.%f UTC"),
            "talents": len(talents),
            "follows": len(follows),
            "unchecked_pairs": data.get("unchecked_pairs", 0),
            "source": rel(SRC_HTML),
        }
    ]
    for name, rows in [("wbt_tier", tiers), ("wbt_talent", talents), ("wbt_talent_follows", follows),
                       ("wbt_talent_graph_snapshot", snapshot)]:  # fmt: skip
        table = client.get_table(f"{ds}.{name}")  # keep the DDL schema and its key constraints
        cfg = bq.LoadJobConfig(schema=table.schema, write_disposition=bq.WriteDisposition.WRITE_APPEND)
        client.load_table_from_json(rows, table, job_config=cfg).result()
        log(f"loaded {len(rows):>3} rows into {name}")


def step_query(client, ds: str, project: str) -> dict:
    out: dict[str, Any] = {"queries": []}
    results: dict[str, list[dict]] = {}
    for q in queries():
        if "__DIAMETER__" in q["sql"]:  # bound the all-paths enumeration by the longest shortest route
            q["sql"] = q["sql"].replace(
                "__DIAMETER__", str(max((r["hops"] for r in results["paths"]), default=1))
            )
        rows, stats = run(client, q["sql"], ds)
        if q.get("read"):
            rows, _ = run(client, q["read"], ds)
        results[q["key"]] = rows
        out["queries"].append(
            {**{k: q[k] for k in ("key", "title", "about", "sql")}, **stats, "rows": len(rows)}
        )
        log(
            f"{q['key']:<10} {len(rows):>4} rows  {stats['bytes_processed'] / 1024:,.0f} KiB  {stats['ms']} ms"
        )

    tiers = sorted(
        (as_json(r["tier"]) for r in results["tiers"]), key=lambda t: t["properties"]["sort_order"]
    )
    out["tiers"] = [t["properties"] for t in tiers]
    out["element_sample"] = as_json(results["talents"][0]["talent"]) if results["talents"] else None
    metrics = {
        r["handle"]: {k: v for k, v in r.items() if k not in ("handle", "checked")}
        for r in results["metrics"]
    }
    nodes = []
    for r in results["talents"]:
        p = as_json(r["talent"])["properties"]
        nodes.append({
            "id": p["handle"], "talent_id": p.get("talent_id"), "name": p.get("stage_name"), "group": r["tier"],
            "talent_type": p.get("talent_type"), "niche": p.get("niche"), "match_confidence": p.get("match_confidence"),
            "user_id": p.get("ig_user_id"), "ig_name": p.get("ig_full_name"), "followers": p.get("followers") or 0,
            "following": p.get("following_count") or 0, "verified": p.get("verified"), "checked": p.get("following_checked"),
            "pic": r.get("profile_pic") or "", "m": metrics.get(p["handle"], {}),
        })  # fmt: skip
    out["nodes"] = sorted(nodes, key=lambda n: n["talent_id"] or n["id"])
    out["edges"] = results["follows"]
    out["paths"] = [[r["source"], r["target"], r["hops"], list(r["route"])] for r in results["paths"]]
    out["triangles"] = [[r["a"], r["b"], r["c"]] for r in results["triangles"]]
    out["intros"] = [{**r, "via": list(r["via"])} for r in results["intros"]]
    out["tier_mix"] = results["tier_mix"]
    snap = results["snapshot"][0] if results["snapshot"] else {}
    out["collected_at"] = snap["collected_at"].isoformat() if snap.get("collected_at") else None
    out["unchecked_pairs"] = snap.get("unchecked_pairs", 0)
    out["bq"] = {"project": project, "dataset": ds, "graph": f"{ds}.wbt_talent_graph",
                 "generated_at": datetime.now(UTC).isoformat(), "max_hops": MAX_HOPS}  # fmt: skip
    if any(p[2] == MAX_HOPS for p in out["paths"]):
        log(f"warning: some routes need {MAX_HOPS} hops; longer ones would be cut off - raise MAX_HOPS")
    return out


def step_render(payload: dict, template: Path, out: Path) -> None:
    blob = json.dumps(payload, ensure_ascii=False, default=str).replace("</", "<\\/")
    out.write_text(template.read_text(encoding="utf-8").replace("__DATA__", blob), encoding="utf-8")
    log(f"wrote {rel(out)} ({out.stat().st_size // 1024} KB)")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", default="global-records-group-e-dev")
    p.add_argument("--dataset", default="warehouse_dev")
    p.add_argument("--source", type=Path, default=SRC_HTML, help="page whose embedded DATA is loaded")
    p.add_argument("--out-dir", type=Path, default=OUT_DIR)
    p.add_argument("--template", type=Path, default=TEMPLATE)
    p.add_argument(
        "--steps", default="load,graph,query,render", help="comma list of load, graph, query, render"
    )
    args = p.parse_args()
    steps = {s.strip() for s in args.steps.split(",")}
    ds = f"{args.project}.{args.dataset}"
    args.out_dir.mkdir(parents=True, exist_ok=True)
    payload_path = args.out_dir / "talent_graph_bq.json"

    if steps & {"load", "graph", "query"}:
        bq, client = bq_client(args.project, args.dataset)
        if "load" in steps:
            data = extract_data(args.source)
            log(f"{rel(args.source)}: {len(data['nodes'])} talents, {len(data['edges'])} follows")
            step_load(bq, client, ds, data)
        if "graph" in steps:
            run(client, graph_ddl(ds))
            log(f"property graph {ds}.wbt_talent_graph is ready")
        if "query" in steps:
            payload = step_query(client, ds, args.project)
            payload["graph_ddl"] = graph_ddl(args.dataset)
            payload_path.write_text(
                json.dumps(payload, ensure_ascii=False, default=str, indent=1), encoding="utf-8"
            )
            log(f"wrote {rel(payload_path)}")
    if "render" in steps:
        step_render(
            json.loads(payload_path.read_text(encoding="utf-8")), args.template, args.out_dir / "index.html"
        )


if __name__ == "__main__":
    main()
