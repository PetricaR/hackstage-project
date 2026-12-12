# Talent knowledge graph v3

Same data and model as v2, the former `graph2/` folder, now only in git history (including the competing agencies from `data/talents/ig_agency_accounts_*.csv`),
with a faster and more readable map:

- clusters are sized by their content and pushed apart, with empty space between them;
- the map is laid out only the first time it is opened (the page starts on Columns), with a lighter simulation
  (coarse repulsion, collisions only at the end) and the result cached per filter set;
- hover and selection only mark the neighbourhood; the fading is done in CSS instead of restyling every element;
  no CSS transitions on the thousands of lines and circles;
- two switches under **Show**: *Map: show relations* (off = only the relations of the entity you hover or select are
  drawn) and *Map: hide relations while moving* (on by default, lines are hidden while you pan or zoom);
- the same relations switch is a button on the map, under the zoom buttons (the line icon);
- *Steps from selection* (1–4, also the number button on the map): clicking an entity highlights everything up to N
  relations away (1 = direct neighbours, 2 = neighbours of neighbours, …); entities 2+ steps away are a little lighter.
  Hover always shows 1 step;
- dragging a node redraws only that node and its own lines.

Open `data/graph/wbt/kg_bq/index.html` (not `pipelines/graph/kg3_template.html`, which is the template with a `__DATA__` placeholder).

## Talent knowledge graph v2 (base)

Second version of the talent graph, built from `data/talents/` and `data/campaigns/` following
`docs/design/data-model.md`. It starts from `graph/` (same IDs, same BRAND_TIE weights, same page) and adds
the parts of the model that were missing.

## Open the page

`data/graph/wbt/kg_bq/index.html`: map and columns of the graph, an inspector with evidence for every relation, and one panel per
business question (Q1–Q10) with the GQL behind it.

## Rebuild

```bash
python3 pipelines/graph/build_kg3.py                # offline: CSVs -> tables + JSON + page (no network, no BigQuery)
python3 pipelines/graph/build_kg3.py --render-only  # page only, from data/graph/wbt/kg_bq/kg_graph.json
python3 pipelines/graph/kg3_bq.py --dry-run         # list the BigQuery tables that would be loaded
python3 pipelines/graph/kg3_bq.py                   # load into BigQuery and create talent_knowledge_graph_v3 (not run yet)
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
| Song, Event, Person, Award, Market | none or festivals without dates | from the campaign deep-dives (`data/campaigns/<id>/data`) |
| Talent ↔ talent | Instagram follows | plus `COLLABORATED_WITH` from co-authored / tagged posts and shared songs |
| Indicators | ties, conflicts by year, PageRank | conflicts by date, Q1 proposal score (heuristic v0), content performance by category, momentum, churn risk, prospects with contacts, model coverage |

## Outputs

```
data/graph/kg/nodes/<type>.csv            one table per node type (Talent, Account, AudienceSnapshot, Content, Contract, ...)
data/graph/kg/edges/<pred>__<from>__<to>.csv   one table per relation pattern
data/graph/kg/kg3_evidence.csv            one row per source behind a relation
data/graph/kg/kg3_data_gaps.csv           what to collect next, with the questions it blocks
data/graph/kg/kg3_sources.csv             source registry from the campaign deep-dives
data/graph/kg/create_property_graph.sql   BigQuery DDL for the tables above
data/graph/wbt/kg_bq/kg_graph.json        page payload; index.html embeds it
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
- The Q1 score is a heuristic with fixed weights (see `CATEGORY_FIT` and `indicators()` in `build_kg3.py`), meant to be
  replaced once contracts, prices and audience demographics exist.
- Audience growth needs snapshots at least 20 days apart; only 3 accounts have them today.
- `kg3_bq.py` has not been run against BigQuery yet.
