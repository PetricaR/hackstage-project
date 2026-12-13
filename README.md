# WBT Influence Room

> **HACKSTAGE 2026** · Team **Formare AI** · Challenge 3: **Brand Partnerships**
>
> [**Pitch deck (PDF)**](presentation/WBT-Influence-Room-pitch.pdf) · [PowerPoint](presentation/WBT-Influence-Room-pitch.pptx) · [Demo](https://wbt-influence-room-166422313642.europe-west1.run.app/) · [Description and "built with"](presentation/submission.md) · [Sample report](presentation/appendix/campaign-report-avon-colorup.pdf) · [All hand-in files](presentation/README.md)

An AI strategist for influencer marketing. It takes a brand brief through audit, influence mapping, talent selection, strategy and campaign planning, and grounds each step in a knowledge graph of the Romanian talent market.

![A live run on a Garnier brief: the shortlist on the left, the agent's path in the middle, and the exclusivity conflict drawn in red on the graph](presentation/screenshots/02-shortlist-exclusivity.png)

A live run on a Garnier brief: shortlist and exclusivity check in 48 seconds. The best match on paper is excluded for working with Bioderma, a skincare competitor, in 2025, and the graph draws the conflict in red. The interface and the agent's answers are in Romanian.

## Demo

![Recorded demo: from brief to shortlist, plan, forecast and exported deck](presentation/demo.gif)

[`presentation/demo.md`](presentation/demo.md) describes each screen and has the messages to paste to repeat the run.

## What WBT gets

| WBT's job | What the Influence Room does |
|---|---|
| Win new business | Compares WBT with 5 competing agencies and lists brands to call, with the reason |
| Answer a brief | Brief, audit, influence map, strategy and campaign plan in one conversation |
| Pick talent | Scores the roster in code and explains every score |
| Avoid conflicts | Checks competitors in the same subcategory, for one brand or for all at once |
| Forecast results | Expected views as a P25–P75 range, from each creator's own posts |
| Prove it worked | Compares campaign posts with the creator's usual views. With thin evidence, the verdict is "insufficient evidence" |
| Sign new talent | YouTube and Instagram radars that flag creators who already have an agency |
| Coach creators | Gemini watches a creator's videos and checks them against Google's ABCD framework |
| Report to clients | PowerPoint, Google Slides, A4 PDF, and campaign and brand dossiers with sources |

## The workflow

The agent follows a seven-step workflow. It can also run a single step, such as an audit or a talent search.

| # | Step | Result |
|---|---|---|
| 1 | Brief | A structured brief. Anything the text doesn't settle becomes an open question, not a guess |
| 2 | Audit | The brand's past campaigns, talents, agencies and festivals, and what competitors do |
| 3 | Influence map | Creators, brands with a shared audience, events and agencies around the brand |
| 4 | Talents | A ranked shortlist with explained scores and exclusivity conflicts |
| 5 | Strategy | Objectives, pillars, channel mix and roadmap |
| 6 | Campaign | KPIs, deliverables per talent, calendar and PR actions |
| 7 | Report | Results against KPIs, and the full plan exported as Markdown |

**Talent matching is computed in code, not by the model.** The score combines category fit (50%), PageRank in the graph (25%), recency (15%) and Instagram audience (10%). Talents who worked with a competitor in the same subcategory this year or last year are removed and listed separately with the reason.

The knowledge graph in [`data/graph/`](data/graph) has 8,719 entities and 15,422 relations: 695 talents, 209 brands, 94 campaigns and 77 agencies, plus posts, deals, events, people and topics. 46 of the campaigns were researched in depth. The app draws 3,304 of these entities, because it leaves out social accounts, audience snapshots and most posts. The screenshots were recorded before the last graph update, so their header shows fewer.

## How it works

```mermaid
flowchart LR
    R[Campaign deep research<br/>pipelines/campaign_research/] --> D[(Campaign datasets<br/>data/campaigns/)]
    S[Scrapers<br/>pipelines/scrapers/] --> T[(Talent data<br/>data/talents/)]
    T --> G[Graph build<br/>pipelines/graph/]
    D --> G
    G --> K[(Knowledge graph<br/>data/graph/)]
    K --> A[Agent API<br/>src/wbt_agent/]
    D --> A
    A <--> M[Gemini]
    A <-->|SSE| U[React UI<br/>src/web/]
```

- **Agent:** Google ADK and FastAPI. The tools read the exported graph from memory, so running the app doesn't need BigQuery. Web search runs in a separate sub-agent.
- **UI:** React, Vite and Tailwind. Answers, tool calls and graph focus are streamed over SSE.
- **Research pipeline:** Gemini Deep Research reconstructs past campaigns. Post-processing then aligns IDs with the graph and drops rows that fail its evidence checks.

## Repository layout

The folders follow the lifecycle: design, then build, test and deploy. Data has a folder of its own. [`docs/README.md`](docs/README.md) says which folders and commands belong to each stage.

| Path | Stage | Contents |
|---|---|---|
| [`docs/`](docs) | Plan and design | Architecture, [data model](docs/design/data-model.md) (Romanian), operations notes |
| [`src/wbt_agent/`](src/wbt_agent) | Build | Agent backend. Start with [`agent.py`](src/wbt_agent/agent.py), [`workflow.py`](src/wbt_agent/workflow.py) and [`kg.py`](src/wbt_agent/kg.py) |
| [`src/services/`](src/services) | Build | Shared library: campaign research, post-processing, YouTube and Instagram radar, [repository paths](src/services/paths.py) |
| [`src/web/`](src/web) | Build | React UI (unit tests sit next to the components) |
| [`prompts/`](prompts) | Build | Prompts for the agent and for campaign research |
| [`pipelines/`](pipelines) | Build (data) | Offline jobs that produce `data/`: campaign research, graph build, scrapers |
| [`tests/`](tests) | Test | Backend tests (pytest) |
| [`.github/workflows/`](.github/workflows) | Test | CI: backend tests, UI tests and UI build on every pull request |
| [`pipelines/*/deploy.sh`](pipelines/campaign_research/cloud_job) | Deploy | Cloud Run jobs for research and the Instagram scraper |
| [`deploy/`](deploy) | Deploy | The app (API and UI) as a Cloud Run service |
| [`presentation/`](presentation/README.md) | Hand-in | Pitch deck, demo, submission texts, AI conversation history and the scripts that rebuild the deck |
| [`data/`](data) | Data | Versioned datasets: `campaigns/`, `talents/`, `graph/` (v3, current), `graph_old/` (legacy) |
| `var/` | Run | Local runtime state: sessions, caches, prospects, private brand feedback. Not in git |

## Run it locally

You need Python 3.12, Node.js and a [Gemini API key](https://aistudio.google.com/apikey).

```bash
cp .env.example .env          # then set GEMINI_API_KEY
make setup                    # .venv + backend and UI dependencies
make dev                      # API on :8090, UI on http://localhost:3010
```

Run `make help` to list every command.

## Tests

Neither suite needs an API key. CI runs both on every pull request.

```bash
make test                     # = make test-api (pytest) + make test-web (vitest)
```

## Known limits

- Exclusivity checks compare years, not months, so they are approximate. Confirm them against contracts.
- Audience data is missing for some talents. The score is then computed from the other factors.
- The API has no authentication. It is meant to run locally.
- Campaign datasets come from AI-assisted web research. Each one includes its sources and a list of gaps.
