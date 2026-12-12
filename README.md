# WBT Influence Room

An AI strategist for influencer marketing. It takes a brand brief through audit, influence mapping, talent selection, strategy and campaign planning, and grounds each step in a knowledge graph of the Romanian talent market.

![WBT Influence Room: the campaign assistant on the left, the talent knowledge graph on the right](docs/images/influence-room.png)

The chat is on the left and the graph is on the right. When the agent works on a brand or a talent, the graph focuses on it. The interface and the agent's answers are in Romanian.

## What it does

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

The agent uses the v3 graph in [`graph3/`](graph3): 2,420 entities (565 talents, 157 brands, 63 campaigns, 45 agencies, plus posts, deals, events, people and topics) and 7,149 relations. The screenshot shows the earlier, smaller version.

## How it works

```mermaid
flowchart LR
    R[Campaign deep research<br/>services/] --> D[(Campaign datasets<br/>data_campaigns/)]
    G[Offline graph build<br/>graph3/scripts/] --> K[(Graph export<br/>kg_graph.json)]
    K --> A[Agent API<br/>wbt_agent/]
    D --> A
    A <--> M[Gemini]
    A <-->|SSE| U[React UI<br/>agent/]
```

- **Agent:** Google ADK and FastAPI. The tools read the exported graph from memory, so running the app doesn't need BigQuery. Web search runs in a separate sub-agent.
- **UI:** React, Vite and Tailwind. Answers, tool calls and graph focus are streamed over SSE.
- **Research pipeline:** Gemini Deep Research reconstructs past campaigns. Post-processing then aligns IDs with the graph and drops rows that fail its evidence checks.

## Run it locally

You need Python 3.12, Node.js and a [Gemini API key](https://aistudio.google.com/apikey).

```bash
cp .env.example .env          # then set GEMINI_API_KEY

python3.12 -m venv wbt_agent/.venv
wbt_agent/.venv/bin/pip install -r wbt_agent/requirements.txt

./agent/start.sh              # API on :8090, UI on http://localhost:3010
```

The first start also installs the UI's npm packages.

## Tests

Neither suite needs an API key.

```bash
wbt_agent/.venv/bin/python -m pytest wbt_agent/tests
cd agent && npm test
```

## Where to look

| Path | Contents |
|---|---|
| [`wbt_agent/`](wbt_agent) | Agent backend. Start with [`agent.py`](wbt_agent/agent.py), [`workflow.py`](wbt_agent/workflow.py) and [`kg.py`](wbt_agent/kg.py) |
| [`agent/`](agent) | React UI |
| [`prompts/`](prompts) | Prompts for the agent and for campaign research |
| [`graph3/`](graph3) | The knowledge graph the agent and the UI use: data, build script and page |
| [`graph/`](graph), [`graph2/`](graph2) | Earlier versions. `graph/` still holds the BigQuery scripts and the [data model](graph/docs/talent_knowledge_graph_model.md) (Romanian) |
| [`services/`](services), [`run_campaign_research.py`](run_campaign_research.py) | Campaign research pipeline and its command line |
| [`data_campaigns/`](data_campaigns) | Nine researched campaigns: reports, CSV tables and sources ([example](data_campaigns/MMB26-COKE-TOUR/report/report.md)) |
| [`ig_scraper/`](ig_scraper) | Instagram scraper packaged as a Cloud Run job |
| [`one-brief-main/`](one-brief-main/app) | One-Brief, a separate app that turns a brief into a campaign visual |

## Known limits

- Exclusivity checks compare years, not months, so they are approximate. Confirm them against contracts.
- Audience data is missing for some talents. The score is then computed from the other factors.
- The API has no authentication. It is meant to run locally.
- Campaign datasets come from AI-assisted web research. Each one includes its sources and a list of gaps.
