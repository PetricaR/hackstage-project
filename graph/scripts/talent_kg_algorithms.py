#!/usr/bin/env python3
"""Graph algorithms on the talent knowledge graph (talent_knowledge_graph), run inside BigQuery.

BigQuery Graph has no documented built-in PageRank or community detection, so each algorithm is an iterative
BigQuery script (WHILE loop over temp tables). The input is read from the property graph with GRAPH_TABLE.
Build the graph first with scripts/talent_kg_bq.py.

The network: talent - brand ties (BRAND_TIE, weighted: direct work 0.5-1.0, a group campaign 1/participants),
duplicate brands merged through SAME_AS, and each brand's subcategory (soft drinks, bank, cosmetics, ...).

Steps (all by default; pick with --steps):
  ties        kg_algo_tie: one row per talent - canonical brand, with weight and the brand's (sub)category
  pagerank    kg_algo_pagerank: weighted PageRank on the undirected talent - brand network, plus degree
  components  kg_algo_component: connected components, once on talent - brand and once on
              talent - brand - subcategory (a talent joins a component through any brand of the same subcategory)
  similarity  kg_algo_talent_similarity: talent pairs that share brands or brand subcategories, with a score
  communities kg_algo_community_label: label propagation on the similarity network
  results     kg_algo_node_metrics (one row per talent and brand: degree, PageRank, component, community)
              and kg_algo_community (one row per community: members, top subcategories and brands, modularity)
  graph       make Talent nodes carry pagerank, pagerank_rank, community_no and community_label_stable.
              The node view kg_n_talent reads kg_algo_node_metrics at query time, so once it is linked to that
              table every later run shows up in GQL without a rebuild. The graph is rebuilt (talent_kg_bq.py's
              graph step) only while the view is not linked yet, e.g. after the first run; --rebuild-graph forces it
  report      print the most central talents and brands, the communities and the components

Every iterative run is logged in kg_algo_runs (iterations, converged, last change).

    python scripts/talent_kg_algorithms.py
    python scripts/talent_kg_algorithms.py --steps report
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from google.cloud import bigquery

GRAPH = "talent_knowledge_graph"


def log(msg: str) -> None:
    print(f"[algo] {msg}", file=sys.stderr, flush=True)


def run(c: bigquery.Client, sql: str, ds: str) -> list[dict]:
    job = c.query(sql, job_config=bigquery.QueryJobConfig(default_dataset=ds))
    return [dict(r.items()) for r in job.result()]


RUNS = """CREATE TABLE IF NOT EXISTS kg_algo_runs (
  algorithm STRING, run_at TIMESTAMP, iterations INT64, converged BOOL,
  last_change FLOAT64 OPTIONS(description = 'pagerank: L1 change of the last iteration; others: nodes changed'),
  params STRING, note STRING
) OPTIONS(description = 'One row per run of an iterative graph algorithm (scripts/talent_kg_algorithms.py)')"""

TIES = f"""CREATE OR REPLACE TABLE kg_algo_tie (
  talent_id STRING NOT NULL, brand_id STRING NOT NULL OPTIONS(description = 'canonical brand (SAME_AS resolved)'),
  weight FLOAT64 OPTIONS(description = 'BRAND_TIE weight, summed over duplicate brands, capped at 1'),
  category STRING, subcategory STRING OPTIONS(description = 'NULL when the brand is unclassified or Unknown')
) OPTIONS(description = 'Input network of the graph algorithms: talent - brand ties read from {GRAPH}')
AS SELECT talent_id, brand_id, LEAST(1.0, SUM(weight)), ANY_VALUE(category), ANY_VALUE(subcategory)
FROM GRAPH_TABLE({GRAPH}
  MATCH (t:Talent)-[e:BRAND_TIE]->(b:Brand)
  RETURN t.entity_id AS talent_id, COALESCE(b.same_as_brand_id, b.entity_id) AS brand_id, e.weight AS weight,
    NULLIF(b.category, 'Unknown') AS category, NULLIF(b.subcategory, 'Unknown') AS subcategory)
GROUP BY talent_id, brand_id"""

# Weighted PageRank on the undirected talent - brand network. Every node has at least one tie, so there are no
# dangling nodes. Stored scaled by the node count: 1.0 = an average node.
PAGERANK = """DECLARE n INT64;
DECLARE i INT64 DEFAULT 0;
DECLARE delta FLOAT64 DEFAULT 1.0;
CREATE TEMP TABLE pr_edge AS
  SELECT talent_id AS src, brand_id AS dst, weight AS w FROM kg_algo_tie
  UNION ALL SELECT brand_id, talent_id, weight FROM kg_algo_tie;
CREATE TEMP TABLE pr_node AS SELECT src AS node, SUM(w) AS strength, COUNT(*) AS degree FROM pr_edge GROUP BY src;
SET n = (SELECT COUNT(*) FROM pr_node);
CREATE TEMP TABLE pr AS SELECT node, 1 / n AS rank FROM pr_node;
WHILE i < __MAX_ITER__ AND delta > __TOL__ DO
  CREATE OR REPLACE TEMP TABLE pr_next AS
  SELECT v.node, (1 - __D__) / n + __D__ * IFNULL(SUM(p.rank * e.w / u.strength), 0) AS rank
  FROM pr_node v
  LEFT JOIN pr_edge e ON e.dst = v.node
  LEFT JOIN pr p ON p.node = e.src
  LEFT JOIN pr_node u ON u.node = e.src
  GROUP BY v.node;
  SET delta = (SELECT SUM(ABS(a.rank - b.rank)) FROM pr_next a JOIN pr b USING (node));
  CREATE OR REPLACE TEMP TABLE pr AS SELECT * FROM pr_next;
  SET i = i + 1;
END WHILE;
CREATE OR REPLACE TABLE kg_algo_pagerank (
  node_id STRING NOT NULL, degree INT64 OPTIONS(description = 'number of ties'),
  weighted_degree FLOAT64 OPTIONS(description = 'sum of tie weights'),
  pagerank FLOAT64 OPTIONS(description = 'PageRank x number of nodes: 1.0 = an average node')
) OPTIONS(description = 'Weighted PageRank (damping __D__) on the undirected talent - brand network (kg_algo_tie)')
AS SELECT v.node, v.degree, ROUND(v.strength, 4), ROUND(p.rank * n, 4) FROM pr_node v JOIN pr p USING (node);
INSERT INTO kg_algo_runs VALUES ('pagerank', CURRENT_TIMESTAMP(), i, delta <= __TOL__, delta,
  'damping=__D__, tol=__TOL__, max_iter=__MAX_ITER__', FORMAT('%d nodes', n));"""

# Connected components by min-label propagation: each node takes the smallest id among itself and its neighbours
# until nothing changes. __EDGES__ is a query returning (a, b) pairs.
COMPONENTS = """DECLARE i INT64 DEFAULT 0;
DECLARE changed INT64 DEFAULT 1;
CREATE TEMP TABLE cc_edge AS
  WITH e AS (__EDGES__) SELECT a, b FROM e UNION DISTINCT SELECT b, a FROM e;
CREATE TEMP TABLE cc AS SELECT DISTINCT a AS node, a AS comp FROM cc_edge;
WHILE changed > 0 AND i < 100 DO
  CREATE OR REPLACE TEMP TABLE cc_next AS
  SELECT c.node, LEAST(c.comp, IFNULL(MIN(m.comp), c.comp)) AS comp
  FROM cc c LEFT JOIN cc_edge e ON e.a = c.node LEFT JOIN cc m ON m.node = e.b
  GROUP BY c.node, c.comp;
  SET changed = (SELECT COUNTIF(a.comp != b.comp) FROM cc_next a JOIN cc b USING (node));
  CREATE OR REPLACE TEMP TABLE cc AS SELECT * FROM cc_next;
  SET i = i + 1;
END WHILE;
DELETE FROM kg_algo_component WHERE network = '__NETWORK__';
INSERT INTO kg_algo_component
WITH size AS (
  SELECT comp, COUNT(*) AS n_nodes, COUNTIF(STARTS_WITH(node, 'talent:')) AS n_talents FROM cc GROUP BY comp),
num AS (SELECT *, ROW_NUMBER() OVER (ORDER BY n_talents DESC, n_nodes DESC, comp) AS component_no FROM size)
SELECT c.node, '__NETWORK__', num.component_no, num.n_talents, num.n_nodes FROM cc c JOIN num USING (comp);
INSERT INTO kg_algo_runs VALUES ('components', CURRENT_TIMESTAMP(), i, changed = 0, changed,
  'network=__NETWORK__', FORMAT('%d components', (SELECT COUNT(DISTINCT comp) FROM cc)));"""

COMPONENT_TABLE = """CREATE OR REPLACE TABLE kg_algo_component (
  node_id STRING NOT NULL OPTIONS(description = 'talent, brand, or subcategory:<name>'),
  network STRING OPTIONS(description = 'talent-brand | talent-brand-subcategory'),
  component_no INT64 OPTIONS(description = '1 = the component with the most talents'),
  n_talents INT64, n_nodes INT64
) OPTIONS(description = 'Connected components of the talent - brand network, with and without subcategory nodes')"""

COMPONENT_EDGES = {
    "talent-brand": "SELECT talent_id AS a, brand_id AS b FROM kg_algo_tie",
    "talent-brand-subcategory": "SELECT talent_id AS a, brand_id AS b FROM kg_algo_tie UNION ALL "
    "SELECT brand_id, CONCAT('subcategory:', subcategory) FROM kg_algo_tie WHERE subcategory IS NOT NULL",
}

# Two talents are similar when they worked with the same brand (score: the weaker of the two ties) or with
# brands of the same subcategory (score x __SUB_W__, using each talent's strongest tie in that subcategory).
SIMILARITY = """CREATE OR REPLACE TABLE kg_algo_talent_similarity (
  talent_a STRING NOT NULL, talent_b STRING NOT NULL OPTIONS(description = 'talent_a < talent_b'),
  name_a STRING, name_b STRING, shared_brands ARRAY<STRING>, shared_subcategories ARRAY<STRING>,
  brand_score FLOAT64, subcategory_score FLOAT64,
  weight FLOAT64 OPTIONS(description = 'brand_score + __SUB_W__ x subcategory_score')
) OPTIONS(description = 'Talent pairs that share brands or brand subcategories (from kg_algo_tie)')
AS
WITH bp AS (
  SELECT a.talent_id AS talent_a, b.talent_id AS talent_b,
    ARRAY_AGG(a.brand_id ORDER BY a.brand_id) AS shared_brands, SUM(LEAST(a.weight, b.weight)) AS brand_score
  FROM kg_algo_tie a JOIN kg_algo_tie b ON a.brand_id = b.brand_id AND a.talent_id < b.talent_id
  GROUP BY 1, 2),
sub AS (
  SELECT talent_id, subcategory, MAX(weight) AS w FROM kg_algo_tie WHERE subcategory IS NOT NULL GROUP BY 1, 2),
sp AS (
  SELECT a.talent_id AS talent_a, b.talent_id AS talent_b,
    ARRAY_AGG(a.subcategory ORDER BY a.subcategory) AS shared_subcategories, SUM(LEAST(a.w, b.w)) AS sub_score
  FROM sub a JOIN sub b ON a.subcategory = b.subcategory AND a.talent_id < b.talent_id
  GROUP BY 1, 2)
SELECT talent_a, talent_b, ea.name, eb.name, IFNULL(shared_brands, []), IFNULL(shared_subcategories, []),
  ROUND(IFNULL(brand_score, 0), 6), ROUND(IFNULL(sub_score, 0), 6),
  ROUND(IFNULL(brand_score, 0) + __SUB_W__ * IFNULL(sub_score, 0), 6)
FROM bp FULL OUTER JOIN sp USING (talent_a, talent_b)
LEFT JOIN kg_entity ea ON ea.entity_id = talent_a
LEFT JOIN kg_entity eb ON eb.entity_id = talent_b"""

# Synchronous weighted label propagation. Each talent takes the label with the highest summed similarity among
# its neighbours; it keeps its own label on a tie, other ties go to the smallest label. A synchronous update can
# end in a 2-cycle where a few talents flip between two labels (two talents tied only to each other swap labels
# forever): the loop stops there, those talents take the smaller of their last two labels (so such a pair ends
# up together) and get label_stable = FALSE.
COMMUNITIES = """DECLARE i INT64 DEFAULT 0;
DECLARE changed INT64 DEFAULT 1;
DECLARE cycled BOOL DEFAULT FALSE;
CREATE TEMP TABLE lp_edge AS
  SELECT talent_a AS src, talent_b AS dst, weight AS w FROM kg_algo_talent_similarity WHERE weight > 0
  UNION ALL SELECT talent_b, talent_a, weight FROM kg_algo_talent_similarity WHERE weight > 0;
CREATE TEMP TABLE lp AS SELECT DISTINCT talent_id AS node, talent_id AS label FROM kg_algo_tie;
CREATE TEMP TABLE lp_prev AS SELECT * FROM lp;
WHILE i < __MAX_ITER__ AND changed > 0 AND NOT cycled DO
  CREATE OR REPLACE TEMP TABLE lp_score AS
  SELECT e.src AS node, l.label, ROUND(SUM(e.w), 6) AS score
  FROM lp_edge e JOIN lp l ON l.node = e.dst GROUP BY 1, 2;
  CREATE OR REPLACE TEMP TABLE lp_next AS
  WITH best AS (
    SELECT node, ARRAY_AGG(STRUCT(label, score) ORDER BY score DESC, label LIMIT 1)[OFFSET(0)] AS b
    FROM lp_score GROUP BY node)
  SELECT l.node,
    CASE WHEN best.node IS NULL THEN l.label WHEN cur.score >= best.b.score THEN l.label ELSE best.b.label END AS label
  FROM lp l
  LEFT JOIN best USING (node)
  LEFT JOIN lp_score cur ON cur.node = l.node AND cur.label = l.label;
  SET changed = (SELECT COUNTIF(a.label != b.label) FROM lp_next a JOIN lp b USING (node));
  SET cycled = changed > 0 AND (SELECT COUNTIF(a.label != b.label) FROM lp_next a JOIN lp_prev b USING (node)) = 0;
  CREATE OR REPLACE TEMP TABLE lp_prev AS SELECT * FROM lp;
  CREATE OR REPLACE TEMP TABLE lp AS SELECT * FROM lp_next;
  SET i = i + 1;
END WHILE;
CREATE OR REPLACE TABLE kg_algo_community_label (
  talent_id STRING NOT NULL, label STRING OPTIONS(description = 'raw label: id of a talent in the community'),
  label_stable BOOL OPTIONS(description = 'FALSE: the label flipped on the last iterations; the smaller of the two was kept')
) OPTIONS(description = 'Raw output of label propagation on kg_algo_talent_similarity')
AS SELECT l.node, LEAST(l.label, p.label), l.label = p.label FROM lp l JOIN lp_prev p USING (node);
INSERT INTO kg_algo_runs VALUES ('label_propagation', CURRENT_TIMESTAMP(), i, changed = 0, changed,
  'max_iter=__MAX_ITER__', IF(cycled, FORMAT('stopped on a 2-cycle: %d border talents flip', changed), NULL));"""

RESULTS = [
    """CREATE OR REPLACE TABLE kg_algo_node_metrics (
  node_id STRING NOT NULL, node_type STRING, name STRING,
  degree INT64 OPTIONS(description = 'talent: brands tied to; brand: talents tied to'),
  weighted_degree FLOAT64 OPTIONS(description = 'sum of tie weights'),
  n_subcategories INT64 OPTIONS(description = 'distinct subcategories of the brands it is tied to (talents)'),
  subcategories ARRAY<STRING>,
  pagerank FLOAT64 OPTIONS(description = '1.0 = an average node of the talent - brand network'),
  pagerank_rank INT64 OPTIONS(description = 'rank among nodes of the same type, 1 = most central'),
  component_brand INT64 OPTIONS(description = 'component number in the talent - brand network'),
  component_category INT64 OPTIONS(description = 'component number in the talent - brand - subcategory network'),
  community_no INT64 OPTIONS(description = 'talents only: community number in kg_algo_community'),
  community_label_stable BOOL
) OPTIONS(description = 'Graph-algorithm results per talent and brand (scripts/talent_kg_algorithms.py)')
AS
WITH subs AS (
  SELECT talent_id AS node_id, COUNT(DISTINCT subcategory) AS n, ARRAY_AGG(DISTINCT subcategory IGNORE NULLS ORDER BY subcategory) AS s
  FROM kg_algo_tie GROUP BY 1),
comm AS (
  SELECT talent_id AS node_id, label, label_stable,
    DENSE_RANK() OVER (ORDER BY n DESC, label) AS community_no
  FROM (SELECT *, COUNT(*) OVER (PARTITION BY label) AS n FROM kg_algo_community_label))
SELECT p.node_id, e.entity_type, e.name, p.degree, p.weighted_degree, subs.n, subs.s, p.pagerank,
  RANK() OVER (PARTITION BY e.entity_type ORDER BY p.pagerank DESC),
  cb.component_no, cc.component_no, comm.community_no, comm.label_stable
FROM kg_algo_pagerank p
JOIN kg_entity e ON e.entity_id = p.node_id
LEFT JOIN subs ON subs.node_id = p.node_id
LEFT JOIN kg_algo_component cb ON cb.node_id = p.node_id AND cb.network = 'talent-brand'
LEFT JOIN kg_algo_component cc ON cc.node_id = p.node_id AND cc.network = 'talent-brand-subcategory'
LEFT JOIN comm ON comm.node_id = p.node_id""",
    """CREATE OR REPLACE TABLE kg_algo_community (
  community_no INT64 NOT NULL OPTIONS(description = '1 = largest community'),
  n_talents INT64, n_unstable INT64 OPTIONS(description = 'border talents that flip to another community'),
  talents ARRAY<STRUCT<talent_id STRING, name STRING, pagerank FLOAT64, label_stable BOOL>>
    OPTIONS(description = 'most central first'),
  top_subcategories ARRAY<STRUCT<subcategory STRING, n_talents INT64>>,
  top_brands ARRAY<STRUCT<brand_id STRING, name STRING, n_talents INT64>>,
  internal_weight FLOAT64 OPTIONS(description = 'sum of similarity between members'),
  modularity FLOAT64 OPTIONS(description = 'contribution of this community to the modularity of the partition')
) OPTIONS(description = 'Communities of talents with similar brand portfolios (label propagation on kg_algo_talent_similarity)')
AS
WITH m AS (
  SELECT node_id AS talent_id, name, pagerank, community_no, community_label_stable AS label_stable
  FROM kg_algo_node_metrics WHERE community_no IS NOT NULL),
total AS (SELECT SUM(weight) AS w FROM kg_algo_talent_similarity),
strength AS (
  SELECT t AS talent_id, SUM(weight) AS k
  FROM kg_algo_talent_similarity, UNNEST([talent_a, talent_b]) AS t GROUP BY 1),
internal AS (
  SELECT ma.community_no, SUM(s.weight) AS w
  FROM kg_algo_talent_similarity s
  JOIN m ma ON ma.talent_id = s.talent_a JOIN m mb ON mb.talent_id = s.talent_b
  WHERE ma.community_no = mb.community_no GROUP BY 1),
sub AS (
  SELECT community_no, subcategory, COUNT(DISTINCT t.talent_id) AS n
  FROM m JOIN kg_algo_tie t USING (talent_id) WHERE subcategory IS NOT NULL GROUP BY 1, 2),
brand AS (
  SELECT community_no, t.brand_id, ANY_VALUE(e.name) AS name, COUNT(DISTINCT t.talent_id) AS n
  FROM m JOIN kg_algo_tie t USING (talent_id) JOIN kg_entity e ON e.entity_id = t.brand_id GROUP BY 1, 2),
base AS (
  SELECT community_no, COUNT(*) AS n_talents, COUNTIF(NOT label_stable) AS n_unstable,
    ARRAY_AGG(STRUCT(m.talent_id, m.name, m.pagerank, m.label_stable) ORDER BY m.pagerank DESC) AS talents,
    SUM(IFNULL(strength.k, 0)) AS k
  FROM m LEFT JOIN strength USING (talent_id) GROUP BY 1),
top_sub AS (
  SELECT community_no,
    ARRAY_AGG(STRUCT(subcategory, n AS n_talents) ORDER BY n DESC, subcategory LIMIT 5) AS a
  FROM sub GROUP BY 1),
top_brand AS (
  SELECT community_no, ARRAY_AGG(STRUCT(brand_id, name, n AS n_talents) ORDER BY n DESC, name LIMIT 5) AS a
  FROM brand GROUP BY 1)
SELECT b.community_no, b.n_talents, b.n_unstable, b.talents, IFNULL(ts.a, []), IFNULL(tb.a, []),
  ROUND(IFNULL(i.w, 0), 4),
  ROUND(SAFE_DIVIDE(IFNULL(i.w, 0), total.w) - POW(SAFE_DIVIDE(b.k, 2 * total.w), 2), 4)
FROM base b CROSS JOIN total
LEFT JOIN internal i ON i.community_no = b.community_no
LEFT JOIN top_sub ts ON ts.community_no = b.community_no
LEFT JOIN top_brand tb ON tb.community_no = b.community_no""",
]


def step_report(c: bigquery.Client, ds: str) -> None:
    print("\nMost central talents (PageRank on the talent - brand network; 1.0 = average node)")
    for r in run(c, "SELECT * FROM kg_algo_node_metrics WHERE node_type = 'talent' "
                    "ORDER BY pagerank DESC LIMIT 15", ds):  # fmt: skip
        print(f"  {r['pagerank_rank']:>3}. {r['name']:<28} pagerank {r['pagerank']:>6.2f}  brands {r['degree']:>3}  "
              f"subcategories {r['n_subcategories'] or 0:>3}  community {r['community_no']}")
    print("\nMost central brands")
    for r in run(c, "SELECT * FROM kg_algo_node_metrics WHERE node_type = 'brand' "
                    "ORDER BY pagerank DESC LIMIT 10", ds):  # fmt: skip
        print(f"  {r['pagerank_rank']:>3}. {r['name']:<28} pagerank {r['pagerank']:>6.2f}  talents {r['degree']:>3}")
    q = run(c, "SELECT ROUND(SUM(modularity), 3) AS q, COUNT(*) AS n, COUNTIF(n_talents = 1) AS singles "
               "FROM kg_algo_community", ds)[0]  # fmt: skip
    print(f"\nCommunities: {q['n']} ({q['singles']} single talents), modularity {q['q']}")
    for r in run(c, "SELECT * FROM kg_algo_community WHERE n_talents > 1 ORDER BY community_no", ds):
        subs = ", ".join(f"{s['subcategory']} ({s['n_talents']})" for s in r["top_subcategories"][:3])
        names = ", ".join(t["name"] + ("" if t["label_stable"] else "*") for t in r["talents"][:6])
        print(f"  #{r['community_no']:<3} {r['n_talents']:>3} talents | {subs}\n        {names}"
              + (" ..." if r["n_talents"] > 6 else ""))  # fmt: skip
    print("  (* = label flipped on the last iterations, see label_stable)")
    print("\nConnected components (talents per component)")
    for r in run(c, "SELECT network, ARRAY_AGG(n_talents ORDER BY component_no LIMIT 10) AS sizes, "
                    "COUNT(*) AS n FROM (SELECT DISTINCT network, component_no, n_talents FROM kg_algo_component "
                    "WHERE n_talents > 0) GROUP BY 1 ORDER BY 1", ds):  # fmt: skip
        print(f"  {r['network']:<26} {r['n']} components: {r['sizes']}")
    print("\nLast runs")
    for r in run(c, "SELECT * FROM kg_algo_runs QUALIFY ROW_NUMBER() OVER (PARTITION BY algorithm, params "
                    "ORDER BY run_at DESC) = 1 ORDER BY algorithm, params", ds):  # fmt: skip
        print(f"  {r['algorithm']:<18} {r['params']:<40} iterations {r['iterations']:>3}  converged {r['converged']}"
              + (f"  ({r['note']})" if r["note"] else ""))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", default="global-records-group-e-dev")
    p.add_argument("--dataset", default="warehouse_dev")
    p.add_argument("--steps", default="ties,pagerank,components,similarity,communities,results,graph,report")
    p.add_argument("--damping", type=float, default=0.85, help="PageRank damping factor")
    p.add_argument("--tol", type=float, default=1e-6, help="PageRank: stop when the L1 change is below this")
    p.add_argument("--max-iter", type=int, default=100)
    p.add_argument("--subcategory-weight", type=float, default=0.25,
                   help="similarity: weight of a shared subcategory relative to a shared brand")  # fmt: skip
    p.add_argument("--rebuild-graph", action="store_true",
                   help="rebuild the property graph even when kg_n_talent already reads the results")  # fmt: skip
    args = p.parse_args()
    steps = {s.strip() for s in args.steps.split(",")}
    ds = f"{args.project}.{args.dataset}"
    location = bigquery.Client(project=args.project).get_dataset(ds).location
    c = bigquery.Client(project=args.project, location=location)
    run(c, RUNS, ds)
    if "ties" in steps:
        run(c, TIES, ds)
        n = run(c, "SELECT COUNT(*) AS n, COUNT(DISTINCT talent_id) AS t, COUNT(DISTINCT brand_id) AS b "
                   "FROM kg_algo_tie", ds)[0]  # fmt: skip
        log(f"kg_algo_tie: {n['n']} ties, {n['t']} talents, {n['b']} brands")
    if "pagerank" in steps:
        sql = (PAGERANK.replace("__MAX_ITER__", str(args.max_iter)).replace("__TOL__", repr(args.tol))
               .replace("__D__", repr(args.damping)))  # fmt: skip
        run(c, sql, ds)
        log("kg_algo_pagerank built")
    if "components" in steps:
        run(c, COMPONENT_TABLE, ds)
        for network, edges in COMPONENT_EDGES.items():
            run(c, COMPONENTS.replace("__EDGES__", edges).replace("__NETWORK__", network), ds)
        log("kg_algo_component built")
    if "similarity" in steps:
        run(c, SIMILARITY.replace("__SUB_W__", repr(args.subcategory_weight)), ds)
        log("kg_algo_talent_similarity built")
    if "communities" in steps:
        run(c, COMMUNITIES.replace("__MAX_ITER__", str(args.max_iter)), ds)
        log("kg_algo_community_label built")
    if "results" in steps:
        for sql in RESULTS:
            run(c, sql, ds)
        log("kg_algo_node_metrics, kg_algo_community built")
    if "graph" in steps:
        linked = "kg_algo_node_metrics" in (c.get_table(f"{ds}.kg_n_talent").view_query or "")
        if linked and not args.rebuild_graph:
            log("graph not rebuilt: kg_n_talent already reads kg_algo_node_metrics")
        else:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            import talent_kg_bq as kg  # noqa: PLC0415

            nodes, edges = kg.views(c, ds)
            run(c, kg.graph_ddl(nodes, edges), ds)
            run(c, kg.CONFLICTS.replace("__GRAPH__", f"{ds}.{GRAPH}"), ds)
            log("property graph rebuilt" + ("" if linked else ": kg_n_talent now reads kg_algo_node_metrics"))
        n = run(c, f"""GRAPH {GRAPH}
MATCH (t:Talent) WHERE t.pagerank IS NOT NULL
RETURN COUNT(*) AS talents, COUNT(DISTINCT t.community_no) AS communities""", ds)[0]
        log(f"GQL check: {n['talents']} Talent nodes carry pagerank, {n['communities']} communities")
    if "report" in steps:
        step_report(c, ds)


if __name__ == "__main__":
    main()
