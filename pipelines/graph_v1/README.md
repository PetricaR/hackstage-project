# Talent / influencer graph (copied from stage-proof)

Influencers, brands, campaigns, agencies and festivals as a graph.
Copied from the `stage-proof` project. This is the legacy v1 graph: the current one is built by `pipelines/graph/`.
The scripts live here, and they read and write `data/graph_v1/` (resolved from the repository root).
`data/graph_v1/wbt/` is still used: it supplies the known IDs for the campaign research post-processing.

## Open the finished pages

| Page | What it shows |
|---|---|
| `data/graph_v1/wbt/kg_bq/index.html` | Talent knowledge graph: talents, brands, campaigns, agencies, festivals, with the GQL behind every panel |
| `data/graph_v1/wbt/kg_bq_competiton/index.html` | The same graph plus the roster of competitor Influence Room (influenceroom.ro) as a second agency hub |
| `data/graph_v1/wbt/reports/coca-cola/index.html` | Campaign report for one brand, with public YouTube numbers |

## Scripts

| Script | Does | Needs |
|---|---|---|
| `talent_kg_bq.py` | Loads the knowledge-graph CSV export (Drive) into BigQuery and creates the property graph `talent_knowledge_graph` | `gcloud auth login --enable-gdrive-access`, BigQuery |
| `talent_kg_page.py` | Queries that graph and renders `data/graph_v1/wbt/kg_bq/index.html` (`--render-only` reuses the saved JSON) | BigQuery |
| `talent_kg_algorithms.py` | Graph algorithms on that graph, run in BigQuery: PageRank and degree on talents and brands, connected components, talent communities by brand portfolio (tables `kg_algo_*`); then rebuilds the graph so `Talent` nodes carry `pagerank`, `pagerank_rank`, `community_no` | BigQuery |
| `talent_graph_bq.py` | Loads the follow network into BigQuery Graph, runs GQL, renders `graph_bq/`. Its input, `data/graph_v1/wbt/graph/index.html`, stayed in `stage-proof`, so it does not run from this repo as is | BigQuery |
| `kg_add_influenceroom.py` | Scrapes the Influence Room roster (bio, category, follower counts, social links) to `data/graph_v1/competitors/influenceroom/roster.json`, merges it onto `kg_bq/kg_graph.json` and renders `kg_bq_competiton/` (`--steps merge,render` is offline). Not loaded into BigQuery | network |
| `campaign_report.py` | Report on what talents did for one brand (`--brand brand:coca-cola --since 2025`) | BigQuery, optional `YOUTUBE_API_KEY` |

The dataset defaults to `warehouse_dev` (`--dataset` overrides it). Python dependencies: `google-cloud-bigquery`, `requests` (`requirements.txt`).

```bash
python pipelines/graph_v1/talent_kg_page.py --render-only      # offline rebuild of the knowledge-graph page
```

Model and gaps of the knowledge graph (Romanian): `docs/design/data-model.md`.
