# Documentation and lifecycle map

For each stage of the software lifecycle, this page says where it lives in the repository and which command runs it.

| Stage | Where | Command |
|---|---|---|
| 1. Plan | Issues and pull requests; scope and limits in the [README](../README.md#known-limits) | |
| 2. Design | [`docs/design/`](design): [data model](design/data-model.md) and [content analysis](design/content-analysis.md) (Romanian); architecture in the [README](../README.md#how-it-works) | |
| 3. Build: app | [`src/wbt_agent/`](../src/wbt_agent) API and agent, [`src/services/`](../src/services) shared library, [`src/web/`](../src/web) UI, [`prompts/`](../prompts) | `make setup`, `make dev` |
| 3. Build: data | [`pipelines/`](../pipelines) writes [`data/`](../data) | `make research CAMPAIGN=<id>`, `make graph` |
| 4. Test | [`tests/`](../tests) backend, `src/web/src/**/*.test.*` UI, [CI](../.github/workflows/ci.yml) | `make test`, `make lint` |
| 5. Deploy | Cloud Run jobs: [`pipelines/campaign_research/cloud_job/`](../pipelines/campaign_research/cloud_job), [`pipelines/scrapers/instagram/`](../pipelines/scrapers/instagram) | `make deploy-research`, `make deploy-scraper` |
| 6. Operate | [`docs/operations/`](operations); local runtime state in `var/` (not in git) | |

## Where a change goes

- **A new agent tool or API route:** `src/wbt_agent/`, with a test in `tests/`.
- **Logic shared by the app and the pipelines:** `src/services/`. Paths come from [`services/paths.py`](../src/services/paths.py), not from `__file__`.
- **A new data source:** a scraper or job in `pipelines/` that writes under `data/`. Then rebuild the graph with `make graph`.
- **A design decision:** a short note in `docs/design/`: what was decided, why, and what else was considered.
- **A deploy or operations procedure:** `docs/operations/`.

## Data flow

```text
pipelines/scrapers/ ──► data/talents/ ──┐
pipelines/campaign_research/ ──► data/campaigns/ ──┼──► pipelines/graph/ ──► data/graph/ ──► src/wbt_agent (reads at runtime)
data/graph_v1/ (legacy IDs) ────────────┘
```

`data/` is committed, so every graph build and research run can be reviewed in a pull request. `var/` holds what the running app writes (sessions, caches, prospects, private brand feedback). It never goes into git.
