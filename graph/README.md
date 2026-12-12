# Talent / influencer graph (copied from stage-proof)

Influencers, brands, campaigns, agencies and festivals as a graph, plus the Instagram follow network between talents.
Copied from `PFA/Projects/stage-proof` (`scripts/`, `docs/`, `data/wbt`, `data/instagram/artist_graph`).
Scripts resolve paths from this folder (`ROOT = graph/`), so keep the `scripts/` + `data/` layout.

## Open the finished pages

| Page | What it shows |
|---|---|
| `data/wbt/kg_bq/index.html` | Talent knowledge graph: talents, brands, campaigns, agencies, festivals, with the GQL behind every panel |
| `data/wbt/kg_bq_competiton/index.html` | The same graph plus the roster of competitor Influence Room (influenceroom.ro) as a second agency hub |
| `data/wbt/graph_bq/index.html` | Instagram follow network between talents, rebuilt on BigQuery Graph (shortest paths, metrics) |
| `data/wbt/graph/index.html` | Original Instagram follow network between talents |
| `data/instagram/artist_graph/index.html` | Artist-to-artist follow graph |
| `data/wbt/reports/coca-cola/index.html` | Campaign report for one brand, with public YouTube numbers |

## Scripts

| Script | Does | Needs |
|---|---|---|
| `talent_kg_bq.py` | Loads the knowledge-graph CSV export (Drive) into BigQuery and creates the property graph `talent_knowledge_graph` | `gcloud auth login --enable-gdrive-access`, BigQuery |
| `talent_kg_page.py` | Queries that graph and renders `data/wbt/kg_bq/index.html` (`--render-only` reuses the saved JSON) | BigQuery |
| `talent_kg_algorithms.py` | Graph algorithms on that graph, run in BigQuery: PageRank and degree on talents and brands, connected components, talent communities by brand portfolio (tables `kg_algo_*`); then rebuilds the graph so `Talent` nodes carry `pagerank`, `pagerank_rank`, `community_no` | BigQuery |
| `talent_graph_data.py` | Collects who-follows-whom on Instagram between talents | instaloader + Instagram login |
| `talent_graph_bq.py` | Loads the follow network into BigQuery Graph, runs GQL, renders `graph_bq/` (`--steps render` is offline) | BigQuery |
| `artist_graph_data.py` / `artist_graph_render.py` | Same follow graph for an arbitrary list of artists | instaloader |
| `kg_add_influenceroom.py` | Scrapes the Influence Room roster (bio, category, follower counts, social links) to `data/competitors/influenceroom/roster.json`, merges it onto `kg_bq/kg_graph.json` and renders `kg_bq_competiton/` (`--steps merge,render` is offline). Not loaded into BigQuery | network |
| `campaign_report.py` | Report on what talents did for one brand (`--brand brand:coca-cola --since 2025`) | BigQuery, optional `YOUTUBE_API_KEY` |

The dataset defaults to `warehouse_dev` (`--dataset` overrides it). Python dependencies: `google-cloud-bigquery`, `instaloader`, `requests`.

```bash
python scripts/talent_kg_page.py --render-only      # offline rebuild of the knowledge-graph page
python scripts/talent_graph_bq.py --steps render     # offline rebuild of the follow-network page
```

Model and gaps of the knowledge graph (Romanian): `docs/talent_knowledge_graph_model.md`.
