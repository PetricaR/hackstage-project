# Talent knowledge graph v2

Second version of the talent graph, built from `data_talents/` and `data_campaigns/` following
`graph/docs/talent_knowledge_graph_model.md`. It starts from `graph/` (same IDs, same BRAND_TIE weights, same page) and adds
the parts of the model that were missing.

## Open the page

`data/wbt/kg_bq/index.html`: map and columns of the graph, an inspector with evidence for every relation, and one panel per
business question (Q1–Q10) with the GQL behind it.

## Rebuild

```bash
python3 graph2/scripts/build_kg2.py                # offline: CSVs -> tables + JSON + page (no network, no BigQuery)
python3 graph2/scripts/build_kg2.py --render-only  # page only, from data/wbt/kg_bq/kg_graph.json
python3 graph2/scripts/kg2_bq.py --dry-run         # list the BigQuery tables that would be loaded
python3 graph2/scripts/kg2_bq.py                   # load into BigQuery and create talent_knowledge_graph_v2 (not run yet)
```

## What is new compared with `graph/`

| Model element | v1 (`graph/`) | v2 |
|---|---|---|
| Period on every relation | year only | `valid_from`, `valid_to`, `period_precision` (day / month / year) from first/last seen, `as_of` or campaign dates |
| Confidence | evidence level per row | one scale per relation: `confidence` high / medium / low, plus `n_sources`, `recency` |
| Contract / Deal | none | `Contract` nodes from public evidence (talent_brand_history, WBT ambassador campaigns): type, dates, status; `value` and exclusivity columns exist and are empty |
| Content | URLs inside evidence | 3,583 posts with views, likes, comments, shares, engagement rate; `CREATED`, `PROMOTES` (paid / disclosed / agency claim / organic tag), `PART_OF_CAMPAIGN` |
| AudienceSnapshot | followers for 26 talents | 354 snapshots on 491 accounts, with median engagement and views for the crawled talents |
| Topic / Niche | none | 30 topics in 11 families, `ABOUT` with weights (campaign research, GTU categories, YouTube topics, WBT niche) |
| Category | brand properties | `Category` nodes, two levels, `IN_CATEGORY` / `SUBCATEGORY_OF` |
| Song, Event, Person, Award, Market | none or festivals without dates | from the campaign deep-dives (`data_campaigns/<id>/data`) |
| Talent ↔ talent | Instagram follows | plus `COLLABORATED_WITH` from co-authored / tagged posts and shared songs |
| Indicators | ties, conflicts by year, PageRank | conflicts by date, Q1 proposal score (heuristic v0), content performance by category, momentum, churn risk, prospects with contacts, model coverage |

## Outputs

```
data/kg/nodes/<type>.csv            one table per node type (Talent, Account, AudienceSnapshot, Content, Contract, ...)
data/kg/edges/<pred>__<from>__<to>.csv   one table per relation pattern
data/kg/kg2_evidence.csv            one row per source behind a relation
data/kg/kg2_data_gaps.csv           what to collect next, with the questions it blocks
data/kg/kg2_sources.csv             source registry from the campaign deep-dives
data/kg/create_property_graph.sql   BigQuery DDL for the tables above
data/wbt/kg_bq/kg_graph.json        page payload; index.html embeds it
```

The page shows only the posts linked to a brand or campaign (348); the tables hold all of them.

## Rules kept from the model (section 8)

- No private contact data: agent emails and booking addresses in the sources are not copied. `Person` holds name, title,
  organisation and public profile only.
- Audience is aggregate only; comments are not loaded.
- Contract documents are not stored: only structured fields, empty until internal data is added.

## Known limits

- Brand ↔ post matching uses tags, mentions and (for paid or disclosed posts) brand names in the caption. Organic tags are
  kept as `PROMOTES` with `promotion_type = organic mention` and left out of performance numbers.
- The Q1 score is a heuristic with fixed weights (see `CATEGORY_FIT` and `indicators()` in `build_kg2.py`), meant to be
  replaced once contracts, prices and audience demographics exist.
- Audience growth needs snapshots at least 20 days apart; only 3 accounts have them today.
- `kg2_bq.py` has not been run against BigQuery yet.
