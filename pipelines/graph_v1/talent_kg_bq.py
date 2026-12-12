#!/usr/bin/env python3
"""Load the talent knowledge-graph export (Google Drive folder) into BigQuery and build a property graph on it.

Source folder: entities.csv, relations.csv, accounts.csv, unresolved.csv (the `accounts` Google Sheet is the
same data as accounts.csv). Reading Drive needs the gcloud user login with Drive access:
    gcloud auth login --enable-gdrive-access

Steps (all by default; pick with --steps):
  raw     download the CSVs and load them untouched (all STRING) into kg_*_raw
  model   typed tables: kg_entity, kg_evidence (one row per source), kg_fact (one row per subject-predicate-object,
          evidence rolled up), kg_account, kg_unresolved, kg_wbt_link (entity -> Instagram follow-network profile)
  enrich  kg_brand_category from data/wbt/kg_seed/brand_category.csv (category, subcategory, parent group,
          duplicates; each row says where the classification came from), kg_brand_group, and kg_data_gaps
          (one row per missing piece of information: the team's to-do list)
  graph   one view per node type and per (predicate, subject type, object type) pattern, then
          CREATE OR REPLACE PROPERTY GRAPH talent_knowledge_graph, then the view kg_v_brand_conflicts
  check   row counts and cast checks

    .venv/bin/python scripts/talent_kg_bq.py
"""

from __future__ import annotations

import argparse
import csv
import io
import shutil
import subprocess
import sys
from pathlib import Path

import requests
from google.api_core.exceptions import NotFound
from google.cloud import bigquery

FOLDER_ID = "1y3xOleHk5CbdSPk1z7kPne7GitKduksJ"
FILES = ["entities", "relations", "accounts", "unresolved"]
GRAPH = "talent_knowledge_graph"
TYPES = ["talent", "brand", "campaign", "agency", "company", "festival", "unclear"]
BRAND_SEED = Path(__file__).resolve().parents[2] / "data/graph_v1/wbt/kg_seed/brand_category.csv"


def log(msg: str) -> None:
    print(f"[kg] {msg}", file=sys.stderr, flush=True)


def gcloud_token() -> str:
    gcloud = shutil.which("gcloud") or "/opt/homebrew/bin/gcloud"
    return subprocess.run(
        [gcloud, "auth", "print-access-token"], capture_output=True, text=True, check=True
    ).stdout.strip()


def has_table(c: bigquery.Client, table: str) -> bool:
    try:
        c.get_table(table)
        return True
    except NotFound:
        return False


def run(c: bigquery.Client, sql: str, ds: str) -> list[dict]:
    job = c.query(sql, job_config=bigquery.QueryJobConfig(default_dataset=ds))
    return [dict(r.items()) for r in job.result()]


# ---------------------------------------------------------------------------------------------- raw


def drive_check(r: requests.Response, what: str) -> None:
    """Fail with the reason Google gives and the gcloud identity used, instead of a bare HTTP status."""
    if r.ok:
        return
    gcloud = shutil.which("gcloud") or "/opt/homebrew/bin/gcloud"
    account = subprocess.run(
        [gcloud, "config", "get-value", "account"], capture_output=True, text=True
    ).stdout.strip()
    try:
        reason = r.json()["error"]["message"]
    except (ValueError, KeyError):
        reason = r.text[:300]
    raise SystemExit(
        f"Drive {what} failed: HTTP {r.status_code}: {reason}\n"
        f"  gcloud: {gcloud}\n  account: {account or '(none)'}\n"
        "  The account needs read access to the folder and a login with Drive scope:\n"
        "    gcloud auth login --enable-gdrive-access"
    )


def drive_csvs(folder: str) -> dict[str, bytes]:
    h = {"Authorization": f"Bearer {gcloud_token()}"}
    r = requests.get(
        "https://www.googleapis.com/drive/v3/files",
        headers=h,
        params={
            "q": f"'{folder}' in parents and trashed=false",
            "fields": "files(id,name,mimeType)",
            "supportsAllDrives": "true",
            "includeItemsFromAllDrives": "true",
        },  # fmt: skip
        timeout=60,
    )
    drive_check(r, f"listing of folder {folder}")
    out = {}
    for f in r.json()["files"]:
        name = f["name"].removesuffix(".csv")
        if f["mimeType"] == "text/csv" and name in FILES:
            body = requests.get(
                f"https://www.googleapis.com/drive/v3/files/{f['id']}",
                headers=h,
                params={"alt": "media", "supportsAllDrives": "true"},
                timeout=60,
            )
            drive_check(body, f"download of {f['name']}")
            out[name] = body.content
    missing = set(FILES) - set(out)
    if missing:
        raise SystemExit(f"missing in Drive folder: {sorted(missing)}")
    return out


def step_raw(c: bigquery.Client, ds: str, folder: str) -> None:
    for name, data in drive_csvs(folder).items():
        header = next(csv.reader(io.StringIO(data.decode("utf-8-sig"))))
        cfg = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.CSV,
            skip_leading_rows=1,
            allow_quoted_newlines=True,
            schema=[bigquery.SchemaField(col, "STRING") for col in header],
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        )
        table = f"{ds}.kg_{name}_raw"
        c.load_table_from_file(io.BytesIO(data), table, job_config=cfg).result()
        t = c.get_table(table)
        t.description = f"{name}.csv from Drive folder {folder}, loaded untouched (all STRING)"
        c.update_table(t, ["description"])
        log(f"kg_{name}_raw: {t.num_rows} rows, {len(header)} columns")


# -------------------------------------------------------------------------------------------- model

ARR = "ARRAY(SELECT TRIM(x) FROM UNNEST(SPLIT({c}, '|')) AS x WHERE TRIM(x) != '')"
NUM = "SAFE_CAST(REGEXP_REPLACE({c}, r'[ ,]', '') AS INT64)"

MODEL = [
    f"""CREATE OR REPLACE TABLE kg_entity (
  entity_id STRING NOT NULL, entity_type STRING, name STRING, aliases ARRAY<STRING>,
  gtu_categories ARRAY<STRING>, industry STRING, campaign_key STRING, period STRING,
  year INT64, year_basis STRING, last_activity_year INT64, format STRING, recognition STRING, ecosystem_credit STRING,
  gtu_url STRING, position_label STRING, brand_contact_domain STRING,
  bio_as_of STRING, bio_gtu STRING, bio_youtube STRING, youtube_keywords STRING, youtube_topics ARRAY<STRING>,
  youtube_subscribers INT64, youtube_as_of STRING,
  tiktok_followers INT64, tiktok_posts INT64, tiktok_median_plays INT64, tiktok_window STRING, tiktok_as_of STRING,
  description STRING,
  PRIMARY KEY (entity_id) NOT ENFORCED
) OPTIONS(description = 'Knowledge-graph entities: talent, brand, campaign, agency, company, festival, unclear')
AS SELECT
  entity_id, entity_type, canonical_name, {ARR.format(c="aliases")},
  {ARR.format(c="gtu_categories")}, industry, campaign_key, period,
  SAFE_CAST(year AS INT64), year_basis, SAFE_CAST(last_activity_year AS INT64), format, recognition, ecosystem_credit,
  gtu_url, position_label, brand_contact_domain,
  bio_as_of, bio_gtu, bio_youtube, youtube_keywords, {ARR.format(c="youtube_topics")},
  {NUM.format(c="youtube_subscribers")}, youtube_as_of,
  {NUM.format(c="tiktok_followers")}, {NUM.format(c="tiktok_posts")}, {NUM.format(c="tiktok_median_plays")},
  tiktok_window, tiktok_as_of, description
FROM kg_entities_raw""",
    """CREATE OR REPLACE TABLE kg_evidence (
  rel_id STRING NOT NULL, fact_id STRING NOT NULL, subject_id STRING, predicate STRING, object_id STRING,
  evidence_level STRING, evidence_tier INT64 OPTIONS(description = 'N of an LN-* evidence level, else NULL'),
  evidence_type STRING, role STRING, platform STRING, first_seen DATE, last_seen DATE,
  as_of STRING OPTIONS(description = 'As written: 2026-11, <=2025-02, 2026'),
  year INT64, year_basis STRING, n_items INT64, source_url STRING, checked_at DATE, note STRING,
  PRIMARY KEY (rel_id) NOT ENFORCED,
  FOREIGN KEY (subject_id) REFERENCES kg_entity (entity_id) NOT ENFORCED,
  FOREIGN KEY (object_id) REFERENCES kg_entity (entity_id) NOT ENFORCED
) OPTIONS(description = 'One row per relation source (relations.csv, typed)')
AS SELECT
  rel_id, CONCAT(subject_id, '|', predicate, '|', object_id), subject_id, predicate, object_id,
  evidence_level, SAFE_CAST(REGEXP_EXTRACT(evidence_level, r'^L(\\d)') AS INT64),
  evidence_type, role, platform, SAFE.PARSE_DATE('%Y-%m-%d', first_seen), SAFE.PARSE_DATE('%Y-%m-%d', last_seen),
  as_of, SAFE_CAST(year AS INT64), year_basis, SAFE_CAST(n_items AS INT64), source_url,
  SAFE.PARSE_DATE('%Y-%m-%d', checked_at), note
FROM kg_relations_raw""",
    """CREATE OR REPLACE TABLE kg_fact (
  fact_id STRING NOT NULL, subject_id STRING NOT NULL, predicate STRING NOT NULL, object_id STRING NOT NULL,
  subject_type STRING, object_type STRING,
  n_evidence INT64, n_sources INT64, evidence_levels ARRAY<STRING>, evidence_types ARRAY<STRING>,
  max_evidence_tier INT64, roles ARRAY<STRING>, platforms ARRAY<STRING>,
  year_min INT64, year_max INT64, first_seen DATE, last_seen DATE, n_items INT64, last_checked_at DATE,
  recency STRING OPTIONS(description = 'current: latest evidence year >= 2025; past: older; NULL: no year'),
  PRIMARY KEY (fact_id) NOT ENFORCED,
  FOREIGN KEY (subject_id) REFERENCES kg_entity (entity_id) NOT ENFORCED,
  FOREIGN KEY (object_id) REFERENCES kg_entity (entity_id) NOT ENFORCED
) OPTIONS(description = 'One row per subject-predicate-object; evidence from kg_evidence rolled up')
AS SELECT
  fact_id, ANY_VALUE(subject_id), ANY_VALUE(predicate), ANY_VALUE(object_id),
  SPLIT(ANY_VALUE(subject_id), ':')[OFFSET(0)], SPLIT(ANY_VALUE(object_id), ':')[OFFSET(0)],
  COUNT(*), COUNT(DISTINCT source_url),
  ARRAY_AGG(DISTINCT evidence_level IGNORE NULLS ORDER BY evidence_level),
  ARRAY_AGG(DISTINCT evidence_type IGNORE NULLS ORDER BY evidence_type),
  MAX(evidence_tier),
  ARRAY_AGG(DISTINCT role IGNORE NULLS ORDER BY role),
  ARRAY_AGG(DISTINCT platform IGNORE NULLS ORDER BY platform),
  MIN(year), MAX(year), MIN(first_seen), MAX(last_seen), MAX(n_items), MAX(checked_at),
  CASE WHEN MAX(year) >= 2025 THEN 'current' WHEN MAX(year) IS NOT NULL THEN 'past' END
FROM kg_evidence GROUP BY fact_id""",
    """CREATE OR REPLACE TABLE kg_talent_brand (
  tie_id STRING NOT NULL, talent_id STRING NOT NULL, brand_id STRING NOT NULL,
  routes STRING OPTIONS(description = 'direct | campaign | direct + campaign'),
  direct BOOL OPTIONS(description = 'a WORKED_WITH fact exists'),
  direct_tier INT64 OPTIONS(description = 'max evidence tier of the WORKED_WITH fact (L1..L4)'),
  direct_year_min INT64, direct_year_max INT64,
  campaign_year_min INT64, campaign_year_max INT64 OPTIONS(description = 'years of the campaigns behind the tie'),
  year_min INT64, year_max INT64 OPTIONS(description = 'first and last year with evidence of the tie, direct or via a campaign'),
  campaigns ARRAY<STRING> OPTIONS(description = 'campaigns the talent took part in that were FOR_BRAND this brand'),
  min_campaign_size INT64 OPTIONS(description = 'participants in the smallest of those campaigns'),
  weight FLOAT64 OPTIONS(description = 'min(1, direct score (1.0 if tier >= 3, else 0.5) + sum over campaigns of 1 / participants)'),
  PRIMARY KEY (tie_id) NOT ENFORCED,
  FOREIGN KEY (talent_id) REFERENCES kg_entity (entity_id) NOT ENFORCED,
  FOREIGN KEY (brand_id) REFERENCES kg_entity (entity_id) NOT ENFORCED
) OPTIONS(description = 'Derived talent -> brand tie: direct WORKED_WITH plus PARTICIPATED_IN -> Campaign -> FOR_BRAND, group campaigns down-weighted')
AS
WITH size AS (
  SELECT object_id AS campaign_id, COUNT(*) AS n FROM kg_fact
  WHERE predicate = 'PARTICIPATED_IN' AND subject_type = 'talent' GROUP BY 1),
via AS (
  SELECT p.subject_id AS talent_id, b.object_id AS brand_id,
    ARRAY_AGG(DISTINCT p.object_id ORDER BY p.object_id) AS campaigns, MIN(size.n) AS min_size, SUM(1 / size.n) AS w,
    MIN(COALESCE(ce.year, p.year_min)) AS y0, MAX(COALESCE(ce.year, p.year_max)) AS y1
  FROM kg_fact p
  JOIN kg_fact b ON b.subject_id = p.object_id AND b.predicate = 'FOR_BRAND' AND b.object_type = 'brand'
  JOIN size ON size.campaign_id = p.object_id
  LEFT JOIN kg_entity ce ON ce.entity_id = p.object_id
  WHERE p.predicate = 'PARTICIPATED_IN' AND p.subject_type = 'talent'
  GROUP BY 1, 2),
dir AS (
  SELECT subject_id AS talent_id, object_id AS brand_id, max_evidence_tier AS tier, year_min, year_max
  FROM kg_fact WHERE predicate = 'WORKED_WITH' AND subject_type = 'talent' AND object_type = 'brand')
SELECT
  CONCAT(talent_id, '|', brand_id), talent_id, brand_id,
  CASE WHEN dir.talent_id IS NOT NULL AND via.talent_id IS NOT NULL THEN 'direct + campaign'
       WHEN dir.talent_id IS NOT NULL THEN 'direct' ELSE 'campaign' END,
  dir.talent_id IS NOT NULL, dir.tier, dir.year_min, dir.year_max, via.y0, via.y1,
  (SELECT MIN(y) FROM UNNEST([dir.year_min, via.y0]) AS y), (SELECT MAX(y) FROM UNNEST([dir.year_max, via.y1]) AS y),
  IFNULL(via.campaigns, []), via.min_size,
  ROUND(LEAST(1.0, IF(dir.talent_id IS NULL, 0, IF(dir.tier >= 3, 1.0, 0.5)) + IFNULL(via.w, 0)), 3)
FROM dir FULL OUTER JOIN via USING (talent_id, brand_id)""",
    """CREATE OR REPLACE TABLE kg_account (
  account_id STRING NOT NULL OPTIONS(description = 'platform:normalised handle'),
  entity_id STRING NOT NULL, platform STRING, handle STRING, handle_norm STRING, platform_id STRING, url STRING,
  verified_by STRING, verification_source STRING, human_verified BOOL, verified_at DATE, note STRING,
  PRIMARY KEY (account_id) NOT ENFORCED,
  FOREIGN KEY (entity_id) REFERENCES kg_entity (entity_id) NOT ENFORCED
) OPTIONS(description = 'Social accounts of entities (accounts.csv, typed)')
AS SELECT
  CONCAT(platform, ':', LOWER(REGEXP_REPLACE(TRIM(handle), r'^@', ''))),
  entity_id, platform, handle, LOWER(REGEXP_REPLACE(TRIM(handle), r'^@', '')), platform_id, url, verified_by,
  CASE
    WHEN STARTS_WITH(verified_by, 'user') AND CONTAINS_SUBSTR(verified_by, 'channels.list') THEN 'manual + YouTube API'
    WHEN STARTS_WITH(verified_by, 'user') THEN 'manual'
    WHEN STARTS_WITH(verified_by, 'gtu_site_link') THEN 'agency site (GTU)'
    WHEN STARTS_WITH(verified_by, 'tagged/mentioned') THEN 'agency Instagram tag'
    ELSE 'other' END,
  STARTS_WITH(verified_by, 'user'), SAFE.PARSE_DATE('%Y-%m-%d', verified_at), note
FROM kg_accounts_raw""",
    """CREATE OR REPLACE TABLE kg_unresolved (
  item_id INT64 NOT NULL, source_table STRING, name STRING, context STRING, reason STRING,
  context_entity_id STRING OPTIONS(description = 'context resolved to an entity id when it names one'),
  PRIMARY KEY (item_id) NOT ENFORCED
) OPTIONS(description = 'Open questions from the collection (unresolved.csv)')
AS SELECT ROW_NUMBER() OVER (ORDER BY `table`, name, context), `table`, name, context, reason,
  COALESCE((SELECT e.entity_id FROM kg_entity e WHERE e.entity_id = u.context),
           (SELECT ANY_VALUE(e.entity_id) FROM kg_entity e WHERE e.name = u.context))
FROM kg_unresolved_raw u""",
    """CREATE OR REPLACE TABLE kg_wbt_link (
  entity_id STRING NOT NULL, wbt_handle STRING NOT NULL, match_method STRING,
  PRIMARY KEY (entity_id, wbt_handle) NOT ENFORCED,
  FOREIGN KEY (entity_id) REFERENCES kg_entity (entity_id) NOT ENFORCED,
  FOREIGN KEY (wbt_handle) REFERENCES wbt_talent (handle) NOT ENFORCED
) OPTIONS(description = 'Talent entity -> Instagram follow-network profile (wbt_talent), by handle, else by name')
AS
WITH by_handle AS (
  SELECT DISTINCT a.entity_id, t.handle AS wbt_handle, 'instagram_handle' AS match_method
  FROM kg_account a JOIN wbt_talent t ON a.platform = 'instagram' AND a.handle_norm = t.handle),
norm AS (SELECT entity_id, REGEXP_REPLACE(LOWER(NORMALIZE(name, NFD)), r'[^a-z0-9]', '') AS k
         FROM kg_entity WHERE entity_type = 'talent'),
by_name AS (
  SELECT n.entity_id, t.handle AS wbt_handle, 'name' AS match_method
  FROM norm n JOIN wbt_talent t ON n.k = REGEXP_REPLACE(LOWER(NORMALIZE(t.stage_name, NFD)), r'[^a-z0-9]', '')
  WHERE n.entity_id NOT IN (SELECT entity_id FROM by_handle) AND t.handle NOT IN (SELECT wbt_handle FROM by_handle))
SELECT * FROM by_handle UNION ALL SELECT * FROM by_name""",
]


# ---------------------------------------------------------------------------------------------- enrich

ENRICH = [
    """CREATE OR REPLACE TABLE kg_brand_category (
  brand_id STRING NOT NULL, category STRING, subcategory STRING OPTIONS(description = 'competitive set used for conflict checks'),
  parent_group STRING, group_id STRING OPTIONS(description = 'group:<slug of parent_group>; NULL when independent or unknown'),
  same_as_brand_id STRING OPTIONS(description = 'set when this brand is a duplicate entity of another brand'),
  source STRING OPTIONS(description = 'data | evidence note | general knowledge | name only | none'),
  confidence STRING OPTIONS(description = 'high | medium | low'),
  needs_review BOOL OPTIONS(description = 'not taken from the source data, or not high confidence'),
  note STRING,
  PRIMARY KEY (brand_id) NOT ENFORCED,
  FOREIGN KEY (brand_id) REFERENCES kg_entity (entity_id) NOT ENFORCED
) OPTIONS(description = 'Brand category, parent group and duplicates (data/wbt/kg_seed/brand_category.csv)')
AS SELECT brand_id, category, subcategory, NULLIF(parent_group, ''),
  IF(IFNULL(parent_group, '') = '', NULL, CONCAT('group:', TRIM(REGEXP_REPLACE(
    REGEXP_REPLACE(LOWER(NORMALIZE(parent_group, NFD)), r'\\p{M}', ''), r'[^a-z0-9]+', '-'), '-'))),
  NULLIF(same_as_brand_id, ''), source, confidence, source != 'data' OR confidence != 'high', NULLIF(note, '')
FROM kg_brand_category_seed""",
    """CREATE OR REPLACE TABLE kg_brand_group (
  group_id STRING NOT NULL, name STRING, n_brands INT64,
  PRIMARY KEY (group_id) NOT ENFORCED
) OPTIONS(description = 'Corporate groups that own brands (from kg_brand_category)')
AS SELECT group_id, ANY_VALUE(parent_group), COUNT(*) FROM kg_brand_category WHERE group_id IS NOT NULL GROUP BY 1""",
    """CREATE OR REPLACE TABLE kg_data_gaps (
  entity_id STRING NOT NULL OPTIONS(description = 'entity id, or fact id for gap_kind = fact'),
  entity_type STRING, name STRING, gap STRING NOT NULL, detail STRING,
  priority INT64 OPTIONS(description = '1 = blocks an analysis, 2 = weakens one, 3 = nice to have')
) OPTIONS(description = 'One row per missing piece of information in the knowledge graph: the to-do list for the data team')
AS
WITH has AS (
  SELECT e.entity_id, e.entity_type, e.name,
    EXISTS (SELECT 1 FROM kg_talent_brand t WHERE t.talent_id = e.entity_id) AS brand_tie,
    EXISTS (SELECT 1 FROM kg_fact f WHERE f.subject_id = e.entity_id AND f.predicate = 'PARTICIPATED_IN') AS campaign,
    EXISTS (SELECT 1 FROM kg_account a WHERE a.entity_id = e.entity_id) AS account,
    EXISTS (SELECT 1 FROM kg_wbt_link l WHERE l.entity_id = e.entity_id) AS ig_network,
    EXISTS (SELECT 1 FROM kg_fact f WHERE f.subject_id = e.entity_id
            AND f.predicate IN ('REPRESENTED_BY', 'SIGNED_TO', 'IN_POOL_OF')) AS roster,
    e.youtube_subscribers IS NOT NULL OR e.tiktok_followers IS NOT NULL AS audience,
    e.year, e.description
  FROM kg_entity e),
camp AS (
  SELECT c AS entity_id, COUNTIF(predicate = 'FOR_BRAND') AS n_brands, COUNTIF(predicate = 'PARTICIPATED_IN') AS n_talents
  FROM kg_fact, UNNEST([IF(predicate = 'FOR_BRAND', subject_id, object_id)]) AS c
  WHERE predicate IN ('FOR_BRAND', 'PARTICIPATED_IN') GROUP BY 1),
gaps AS (
  SELECT entity_id, entity_type, name, 'no brand or campaign evidence' AS gap, CAST(NULL AS STRING) AS detail, 1 AS priority
  FROM has WHERE entity_type = 'talent' AND NOT brand_tie AND NOT campaign
  UNION ALL SELECT entity_id, entity_type, name, 'no social account', NULL, 2 FROM has WHERE entity_type = 'talent' AND NOT account
  UNION ALL SELECT entity_id, entity_type, name, 'no audience numbers', 'no YouTube, TikTok or Instagram follower count', 2
  FROM has WHERE entity_type = 'talent' AND NOT audience AND NOT ig_network
  UNION ALL SELECT entity_id, entity_type, name, 'not on any roster', NULL, 3 FROM has WHERE entity_type = 'talent' AND NOT roster
  UNION ALL SELECT e.entity_id, 'brand', e.name, 'brand not classified', 'not in brand_category.csv', 1
  FROM kg_entity e LEFT JOIN kg_brand_category b ON b.brand_id = e.entity_id WHERE e.entity_type = 'brand' AND b.brand_id IS NULL
  UNION ALL SELECT b.brand_id, 'brand', e.name, 'category unknown', b.note, 1
  FROM kg_brand_category b JOIN kg_entity e ON e.entity_id = b.brand_id WHERE b.category = 'Unknown'
  UNION ALL SELECT b.brand_id, 'brand', e.name, 'classification to review', CONCAT(b.source, ', ', b.confidence, ' confidence'), 3
  FROM kg_brand_category b JOIN kg_entity e ON e.entity_id = b.brand_id WHERE b.needs_review AND b.category != 'Unknown'
  UNION ALL SELECT b.brand_id, 'brand', e.name, 'duplicate entity', CONCAT('same as ', b.same_as_brand_id), 1
  FROM kg_brand_category b JOIN kg_entity e ON e.entity_id = b.brand_id WHERE b.same_as_brand_id IS NOT NULL
  UNION ALL SELECT e.entity_id, 'brand', e.name, 'client only, no talent tie', 'CLIENT_OF an agency but no talent evidence', 2
  FROM kg_entity e WHERE e.entity_type = 'brand'
    AND EXISTS (SELECT 1 FROM kg_fact f WHERE f.subject_id = e.entity_id AND f.predicate = 'CLIENT_OF')
    AND NOT EXISTS (SELECT 1 FROM kg_talent_brand t WHERE t.brand_id = e.entity_id)
  UNION ALL SELECT entity_id, entity_type, name, 'campaign year unknown', NULL, 2 FROM has WHERE entity_type = 'campaign' AND year IS NULL
  UNION ALL SELECT h.entity_id, h.entity_type, h.name, 'campaign without brand', NULL, 2
  FROM has h LEFT JOIN camp USING (entity_id) WHERE h.entity_type = 'campaign' AND IFNULL(camp.n_brands, 0) = 0
  UNION ALL SELECT h.entity_id, h.entity_type, h.name, 'campaign without talents', NULL, 2
  FROM has h LEFT JOIN camp USING (entity_id) WHERE h.entity_type = 'campaign' AND IFNULL(camp.n_talents, 0) = 0
  UNION ALL SELECT entity_id, entity_type, name, 'entity type unknown', description, 1 FROM has WHERE entity_type = 'unclear'
  UNION ALL SELECT f.fact_id, 'fact', CONCAT(s.name, ' x ', o.name), 'collaboration only on an agency post',
    "WORKED_WITH backed by one L1 source; look for the talent's own disclosed post", 2
  FROM kg_fact f JOIN kg_entity s ON s.entity_id = f.subject_id JOIN kg_entity o ON o.entity_id = f.object_id
  WHERE f.predicate = 'WORKED_WITH' AND f.max_evidence_tier = 1 AND f.n_sources = 1
  UNION ALL SELECT CAST(item_id AS STRING), 'open question', name, 'unresolved', CONCAT(context, ': ', reason), 2 FROM kg_unresolved)
SELECT * FROM gaps""",
]


def step_enrich(c: bigquery.Client, ds: str) -> None:
    schema = [bigquery.SchemaField(n, "STRING") for n in
              ("brand_id", "category", "subcategory", "parent_group", "same_as_brand_id", "source", "confidence", "note")]
    cfg = bigquery.LoadJobConfig(schema=schema, source_format=bigquery.SourceFormat.CSV, skip_leading_rows=1,
                                 write_disposition="WRITE_TRUNCATE", allow_quoted_newlines=True)  # fmt: skip
    with BRAND_SEED.open("rb") as f:
        c.load_table_from_file(f, f"{ds}.kg_brand_category_seed", job_config=cfg).result()
    for sql in ENRICH:
        run(c, sql, ds)
    log("kg_brand_category, kg_brand_group, kg_data_gaps built")


# columns each node type keeps (besides the shared Entity properties entity_id, entity_type, name)
TYPE_COLS = {
    "talent": "aliases, gtu_categories, gtu_url, position_label, brand_contact_domain, last_activity_year, "
    "bio_as_of, bio_gtu, bio_youtube, youtube_keywords, youtube_topics, youtube_subscribers, youtube_as_of, "
    "tiktok_followers, tiktok_posts, tiktok_median_plays, tiktok_window, tiktok_as_of",
    "brand": "aliases, industry, last_activity_year",
    "campaign": "aliases, campaign_key, period, year, year_basis, format, recognition, ecosystem_credit",
    "agency": "description",
    "company": "description",
    "festival": "industry, last_activity_year",
    "unclear": "description",
}

FACT_COLS = (
    "fact_id, subject_id, object_id, n_evidence, n_sources, evidence_levels, evidence_types, max_evidence_tier, "
    "roles, platforms, year_min, year_max, first_seen, last_seen, n_items, last_checked_at, recency"
)


def views(c: bigquery.Client, ds: str) -> tuple[list[str], list[str]]:
    """Create one view per node type and per edge pattern; return graph NODE and EDGE element clauses."""
    nodes, edges = [], []
    q = {
        n: f"`{ds}.{n}`"
        for n in ("kg_entity", "kg_wbt_link", "wbt_talent", "kg_fact", "wbt_talent_follows", "kg_brand_category",
                  "kg_brand_group")
    }  # fmt: skip
    for t in TYPES:
        extra = ""
        if t == "campaign":
            sql = (
                f"SELECT e.entity_id, e.entity_type, e.name, {TYPE_COLS[t]}, s.n_participants, s.n_brands, "
                "IFNULL(s.n_participants, 0) >= 8 AS is_group_campaign "
                f"FROM {q['kg_entity']} e LEFT JOIN (SELECT c AS entity_id, "
                "COUNTIF(predicate = 'PARTICIPATED_IN' AND subject_type = 'talent') AS n_participants, "
                "COUNTIF(predicate = 'FOR_BRAND' AND object_type = 'brand') AS n_brands "
                f"FROM {q['kg_fact']}, UNNEST([IF(predicate = 'FOR_BRAND', subject_id, object_id)]) AS c "
                "WHERE predicate IN ('PARTICIPATED_IN', 'FOR_BRAND') GROUP BY c) s USING (entity_id) "
                f"WHERE e.entity_type = '{t}'"
            )
        elif t == "talent":
            # graph-algorithm results (scripts/talent_kg_algorithms.py); typed NULLs until that has run once
            algo = has_table(c, f"{ds}.kg_algo_node_metrics")
            extra = (", l.wbt_handle AS ig_network_handle, w.followers AS ig_followers, "
                     + ("m.pagerank, m.pagerank_rank, m.community_no, m.community_label_stable" if algo else
                        "CAST(NULL AS FLOAT64) AS pagerank, CAST(NULL AS INT64) AS pagerank_rank, "
                        "CAST(NULL AS INT64) AS community_no, CAST(NULL AS BOOL) AS community_label_stable")
                     + f" FROM {q['kg_entity']} e LEFT JOIN {q['kg_wbt_link']} l USING (entity_id)"
                     f" LEFT JOIN {q['wbt_talent']} w ON w.handle = l.wbt_handle"
                     + (f" LEFT JOIN `{ds}.kg_algo_node_metrics` m ON m.node_id = e.entity_id" if algo else ""))  # fmt: skip
            cols = ", ".join(f"e.{x.strip()}" for x in TYPE_COLS[t].split(","))
            sql = f"SELECT e.entity_id, e.entity_type, e.name, {cols}{extra} WHERE e.entity_type = '{t}'"
        elif t == "brand":
            cols = ", ".join(f"e.{x.strip()}" for x in TYPE_COLS[t].split(","))
            sql = (f"SELECT e.entity_id, e.entity_type, e.name, {cols}, b.category, b.subcategory, b.parent_group, "
                   "b.group_id, b.same_as_brand_id, b.source AS classification_source, "
                   "b.confidence AS classification_confidence, b.needs_review AS classification_needs_review "
                   f"FROM {q['kg_entity']} e LEFT JOIN {q['kg_brand_category']} b ON b.brand_id = e.entity_id "
                   f"WHERE e.entity_type = '{t}'")  # fmt: skip
        else:
            sql = f"SELECT entity_id, entity_type, name, {TYPE_COLS[t]} FROM {q['kg_entity']} WHERE entity_type = '{t}'"
        run(c, f"CREATE OR REPLACE VIEW kg_n_{t} AS {sql}", ds)
        label = t.capitalize()
        nodes.append(
            f"kg_n_{t} AS {label} KEY (entity_id)\n"
            f"      LABEL {label} PROPERTIES ALL COLUMNS\n"
            f"      LABEL Entity PROPERTIES (entity_id, entity_type, name)"
        )
    patterns = run(
        c,
        "SELECT predicate, subject_type, object_type, COUNT(*) AS n FROM kg_fact "
        "GROUP BY 1, 2, 3 ORDER BY predicate, n DESC",
        ds,
    )
    for p in patterns:
        pred, st, ot = p["predicate"], p["subject_type"], p["object_type"]
        v = f"kg_e_{pred.lower()}__{st}__{ot}"
        run(
            c,
            f"CREATE OR REPLACE VIEW {v} AS SELECT {FACT_COLS} FROM {q['kg_fact']} "
            f"WHERE predicate = '{pred}' AND subject_type = '{st}' AND object_type = '{ot}'",
            ds,
        )
        edges.append(
            f"{v} AS {pred.title().replace('_', '')}_{st}_{ot} KEY (fact_id)\n"
            f"      SOURCE KEY (subject_id) REFERENCES {st.capitalize()} (entity_id)\n"
            f"      DESTINATION KEY (object_id) REFERENCES {ot.capitalize()} (entity_id)\n"
            f"      LABEL {pred}"
        )
    run(
        c,
        f"""CREATE OR REPLACE VIEW kg_e_follows_on_instagram AS
SELECT ls.entity_id AS subject_id, lo.entity_id AS object_id, f.is_mutual, f.reverse_checked
FROM {q["wbt_talent_follows"]} f
JOIN {q["kg_wbt_link"]} ls ON ls.wbt_handle = f.src_handle
JOIN {q["kg_wbt_link"]} lo ON lo.wbt_handle = f.dst_handle""",
        ds,
    )
    edges.append(
        "kg_e_follows_on_instagram AS FollowsOnInstagram KEY (subject_id, object_id)\n"
        "      SOURCE KEY (subject_id) REFERENCES Talent (entity_id)\n"
        "      DESTINATION KEY (object_id) REFERENCES Talent (entity_id)\n"
        "      LABEL FOLLOWS_ON_INSTAGRAM"
    )
    edges.append(
        "kg_talent_brand AS BrandTie KEY (tie_id)\n"
        "      SOURCE KEY (talent_id) REFERENCES Talent (entity_id)\n"
        "      DESTINATION KEY (brand_id) REFERENCES Brand (entity_id)\n"
        "      LABEL BRAND_TIE"
    )
    nodes.append(
        "kg_account AS Account KEY (account_id) LABEL Account PROPERTIES ALL COLUMNS EXCEPT (entity_id)"
    )
    run(c, f"CREATE OR REPLACE VIEW kg_n_brand_group AS SELECT group_id AS entity_id, 'brand_group' AS entity_type, "
           f"name, n_brands FROM {q['kg_brand_group']}", ds)  # fmt: skip
    nodes.append(
        "kg_n_brand_group AS BrandGroup KEY (entity_id)\n"
        "      LABEL BrandGroup PROPERTIES ALL COLUMNS\n"
        "      LABEL Entity PROPERTIES (entity_id, entity_type, name)"
    )
    run(c, f"CREATE OR REPLACE VIEW kg_e_in_group AS SELECT brand_id AS subject_id, group_id AS object_id, source, "
           f"confidence FROM {q['kg_brand_category']} WHERE group_id IS NOT NULL", ds)  # fmt: skip
    edges.append(
        "kg_e_in_group AS InGroup KEY (subject_id)\n"
        "      SOURCE KEY (subject_id) REFERENCES Brand (entity_id)\n"
        "      DESTINATION KEY (object_id) REFERENCES BrandGroup (entity_id)\n"
        "      LABEL IN_GROUP"
    )
    run(c, f"CREATE OR REPLACE VIEW kg_e_same_as AS SELECT brand_id AS subject_id, same_as_brand_id AS object_id, "
           f"source, note FROM {q['kg_brand_category']} WHERE same_as_brand_id IS NOT NULL", ds)  # fmt: skip
    edges.append(
        "kg_e_same_as AS SameAs KEY (subject_id)\n"
        "      SOURCE KEY (subject_id) REFERENCES Brand (entity_id)\n"
        "      DESTINATION KEY (object_id) REFERENCES Brand (entity_id)\n"
        "      LABEL SAME_AS"
    )
    edges.append(
        "kg_account AS HasAccount KEY (account_id)\n"
        "      SOURCE KEY (entity_id) REFERENCES Talent (entity_id)\n"
        "      DESTINATION KEY (account_id) REFERENCES Account (account_id)\n"
        "      LABEL HAS_ACCOUNT PROPERTIES (verification_source, human_verified)"
    )
    return nodes, edges


def graph_ddl(nodes: list[str], edges: list[str]) -> str:
    return (
        f"CREATE OR REPLACE PROPERTY GRAPH {GRAPH}\n  NODE TABLES (\n    "
        + ",\n    ".join(nodes)
        + "\n  )\n  EDGE TABLES (\n    "
        + ",\n    ".join(edges)
        + "\n  )"
    )


CONFLICTS = """CREATE OR REPLACE VIEW kg_v_brand_conflicts
OPTIONS(description = 'Talents tied to two competing brands (same subcategory, different owner group), with timing: '
  'overlapping = the year ranges of the two ties overlap; separate = they do not; unknown = a tie has no year')
AS
WITH pairs AS (
  SELECT * FROM GRAPH_TABLE(`__GRAPH__`
    MATCH (b1:Brand)<-[e1:BRAND_TIE]-(t:Talent)-[e2:BRAND_TIE]->(b2:Brand)
    WHERE b1.subcategory = b2.subcategory AND b1.subcategory != 'Unknown'
      AND COALESCE(b1.same_as_brand_id, b1.entity_id) < COALESCE(b2.same_as_brand_id, b2.entity_id)
      AND COALESCE(b1.group_id, b1.entity_id) != COALESCE(b2.group_id, b2.entity_id)
    RETURN t.entity_id AS talent_id, t.name AS talent, b1.category AS category, b1.subcategory AS subcategory,
      b1.entity_id AS brand_1_id, b1.name AS brand_1, b1.parent_group AS group_1, e1.routes AS route_1,
      e1.direct AS direct_1, e1.year_min AS from_1, e1.year_max AS to_1, e1.weight AS weight_1,
      b2.entity_id AS brand_2_id, b2.name AS brand_2, b2.parent_group AS group_2, e2.routes AS route_2,
      e2.direct AS direct_2, e2.year_min AS from_2, e2.year_max AS to_2, e2.weight AS weight_2))
SELECT *,
  CASE WHEN direct_1 AND direct_2 THEN 'both direct' WHEN direct_1 OR direct_2 THEN 'one direct' ELSE 'campaigns only' END AS strength,
  CASE WHEN from_1 IS NULL OR from_2 IS NULL THEN 'unknown'
       WHEN GREATEST(from_1, from_2) <= LEAST(to_1, to_2) THEN 'overlapping'
       ELSE 'separate' END AS timing,
  IF(from_1 IS NULL OR from_2 IS NULL, NULL, GREATEST(0, GREATEST(from_1, from_2) - LEAST(to_1, to_2))) AS years_apart,
  GREATEST(IFNULL(to_1, 0), IFNULL(to_2, 0)) AS latest_year
FROM pairs"""


def step_check(c: bigquery.Client, ds: str) -> None:
    for t in [
        "kg_entity",
        "kg_evidence",
        "kg_fact",
        "kg_talent_brand",
        "kg_account",
        "kg_unresolved",
        "kg_wbt_link",
        "kg_brand_category",
        "kg_brand_group",
        "kg_data_gaps",
        "kg_v_brand_conflicts",
    ]:
        log(f"{t}: {run(c, f'SELECT COUNT(*) AS n FROM {t}', ds)[0]['n']} rows")
    lost = run(
        c,
        """SELECT
  COUNTIF(r.year IS NOT NULL AND e.year IS NULL) AS entity_year,
  COUNTIF(r.youtube_subscribers IS NOT NULL AND e.youtube_subscribers IS NULL) AS youtube_subscribers,
  COUNTIF(r.tiktok_followers IS NOT NULL AND e.tiktok_followers IS NULL) AS tiktok_followers,
  COUNTIF(r.last_activity_year IS NOT NULL AND e.last_activity_year IS NULL) AS last_activity_year
FROM kg_entities_raw r JOIN kg_entity e USING (entity_id)""",
        ds,
    )[0]
    lost |= run(
        c,
        """SELECT COUNTIF(r.year IS NOT NULL AND v.year IS NULL) AS relation_year,
  COUNTIF(r.first_seen IS NOT NULL AND v.first_seen IS NULL) AS first_seen,
  COUNTIF(r.checked_at IS NOT NULL AND v.checked_at IS NULL) AS checked_at,
  COUNTIF(r.n_items IS NOT NULL AND v.n_items IS NULL) AS n_items
FROM kg_relations_raw r JOIN kg_evidence v USING (rel_id)""",
        ds,
    )[0]
    log(f"values that failed to parse: {lost}")
    seed = run(c, """SELECT
  (SELECT COUNT(*) FROM kg_entity e WHERE entity_type = 'brand'
     AND NOT EXISTS (SELECT 1 FROM kg_brand_category b WHERE b.brand_id = e.entity_id)) AS brands_unclassified,
  (SELECT COUNT(*) FROM kg_brand_category b
     WHERE NOT EXISTS (SELECT 1 FROM kg_entity e WHERE e.entity_id = b.brand_id AND e.entity_type = 'brand')) AS seed_rows_unknown_id,
  (SELECT COUNT(*) FROM kg_brand_category b WHERE same_as_brand_id IS NOT NULL
     AND NOT EXISTS (SELECT 1 FROM kg_entity e WHERE e.entity_id = b.same_as_brand_id)) AS same_as_dangling""", ds)[0]
    log(f"brand seed checks (all should be 0): {seed}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", default="global-records-group-e-dev")
    p.add_argument("--dataset", default="warehouse_dev")
    p.add_argument("--folder", default=FOLDER_ID, help="Google Drive folder id")
    p.add_argument("--steps", default="raw,model,enrich,graph,check")
    args = p.parse_args()
    steps = {s.strip() for s in args.steps.split(",")}
    ds = f"{args.project}.{args.dataset}"
    location = bigquery.Client(project=args.project).get_dataset(ds).location
    c = bigquery.Client(project=args.project, location=location)
    if "raw" in steps:
        step_raw(c, ds, args.folder)
    if "model" in steps:
        for sql in MODEL:
            run(c, sql, ds)
        log("typed tables built")
    if "enrich" in steps:
        step_enrich(c, ds)
    if "graph" in steps:
        nodes, edges = views(c, ds)
        run(c, graph_ddl(nodes, edges), ds)
        run(c, CONFLICTS.replace("__GRAPH__", f"{ds}.{GRAPH}"), ds)
        log(f"property graph {ds}.{GRAPH}: {len(nodes)} node tables, {len(edges)} edge tables")
    if "check" in steps:
        step_check(c, ds)


if __name__ == "__main__":
    main()
