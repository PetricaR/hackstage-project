#!/usr/bin/env python3
"""Load data/graph/kg into BigQuery and create the property graph talent_knowledge_graph_v3.

Run pipelines/graph/build_kg3.py first. Every CSV becomes one table (nodes/<type>.csv -> kg3_n_<type>,
edges/<pattern>.csv -> kg3_e_<pattern>, kg3_evidence.csv -> kg3_evidence, ...), then
data/kg/create_property_graph.sql is run. Columns are typed by name (see TYPED) so that one label always has
the same property types across tables; everything else is STRING (dates are ISO strings and compare correctly).

    python3 pipelines/graph/kg3_bq.py                       # project / dataset defaults below
    python3 pipelines/graph/kg3_bq.py --dataset warehouse_dev --dry-run
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KG_DIR = ROOT / "data" / "graph" / "kg"

INT = {"followers", "views", "likes", "comments", "shares", "saves", "duration_s", "n_evidence", "n_sources", "n_items",
       "year", "year_min", "year_max", "max_evidence_tier", "direct_tier", "min_campaign_size", "n_participants", "n_brands",
       "posts_total", "likes_total", "views_total", "avg_views", "median_views", "posts_in_window", "following",
       "audience_max", "audience_total", "pagerank_rank", "level", "youtube_subscribers", "tiktok_followers",
       "tiktok_posts", "tiktok_median_plays", "last_activity_year", "plays_or_views", "priority"}
FLOAT = {"weight", "engagement_rate", "engagement_rate_median", "pagerank", "value"}
BOOL = {"direct", "derived", "is_mutual", "paid_flag", "ad_disclosure", "human_verified", "verified_badge",
        "is_group_campaign", "is_competitor", "is_family", "classification_needs_review"}
TYPED = {**{c: "INT64" for c in INT}, **{c: "FLOAT64" for c in FLOAT}, **{c: "BOOL" for c in BOOL}}


def col_type(name: str) -> str:
    if name.endswith("_followers_latest"):
        return "INT64"
    if name.endswith("_engagement_rate"):
        return "FLOAT64"
    return TYPED.get(name, "STRING")


def tables() -> list[tuple[str, Path]]:
    out = [(f"kg3_n_{p.stem}", p) for p in sorted((KG_DIR / "nodes").glob("*.csv"))]
    out += [(f"kg3_e_{p.stem}", p) for p in sorted((KG_DIR / "edges").glob("*.csv"))]
    out += [(p.stem, p) for p in sorted(KG_DIR.glob("kg3_*.csv"))]
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default="global-records-group-e-dev")
    ap.add_argument("--dataset", default="warehouse_dev")
    ap.add_argument("--dry-run", action="store_true", help="print what would be loaded, touch nothing")
    args = ap.parse_args()
    todo = tables()
    if not todo:
        sys.exit("no tables in data/graph/kg: run build_kg3.py first")
    if args.dry_run:
        for name, path in todo:
            print(f"{name:<55} {path.relative_to(ROOT)}")
        return

    from google.cloud import bigquery  # noqa: PLC0415

    ds = f"{args.project}.{args.dataset}"
    client = bigquery.Client(project=args.project)
    for name, path in todo:
        with path.open(encoding="utf-8") as f:
            header = next(csv.reader(f))
        schema = [bigquery.SchemaField(c, col_type(c)) for c in header]
        cfg = bigquery.LoadJobConfig(source_format=bigquery.SourceFormat.CSV, skip_leading_rows=1, schema=schema,
                                     write_disposition="WRITE_TRUNCATE", allow_quoted_newlines=True)
        with path.open("rb") as f:
            client.load_table_from_file(f, f"{ds}.{name}", job_config=cfg).result()
        print(f"[kg3-bq] loaded {name}", file=sys.stderr)
    ddl = (KG_DIR / "create_property_graph.sql").read_text(encoding="utf-8")
    client.query(ddl, job_config=bigquery.QueryJobConfig(default_dataset=ds)).result()
    print(f"[kg3-bq] created property graph in {ds}", file=sys.stderr)


if __name__ == "__main__":
    main()
