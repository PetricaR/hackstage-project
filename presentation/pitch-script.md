# Finalist pitch: 4 minutes + 3 minutes of questions

The rules (Art. 5.6) give 4 minutes to present, then up to 3 minutes of questions. Scores: Impact 30%, Functionality 25%, Originality 20%, Applicability 15%, Presentation 10%. One judge is WBT's General Manager.

**The plan:** about 1 minute of story, 2 minutes of live demo, 1 minute to close. Keep the deck open as the backup if the live demo fails: slides 5, 8 and 9 are screenshots of the same run.

## Script

| Time | Slide | Say |
|---|---|---|
| 0:00 | 1 | "Every brand asks an agency the same three questions. Who fits? Who is safe, meaning who didn't just work for our competitor? And did the last campaign actually work? We built the AI strategist that answers them with evidence." |
| 0:20 | 2 | "Today the answers come from spreadsheets, memory and gut feel. They take days, and nobody can check them. One missed exclusivity can cost the deal." |
| 0:40 | 3 | "So we mapped the Romanian talent market: 8,073 entities, 13,206 relations, 46 past campaigns reconstructed with their sources. Gaps are logged, not hidden." |
| 1:00 | **Live demo** | Paste the Garnier brief (`demo.md`, message 1). While it runs: "It follows WBT's 7-step workflow: brief, audit, influence map, talents…" |
| 1:45 | demo | Point at the shortlist: "Every talent comes with a score and a reason. The best match on paper is excluded. She worked with Bioderma in 2025, and the graph draws the conflict." |
| 2:15 | demo | Message 2, then the forecast: "A range, not a promise. It also lists what it couldn't estimate." |
| 2:45 | demo | Message 3: "One request gives PowerPoint, Google Slides or PDF. This deck was made with the same exporter." |
| 3:05 | 6 → 7 | "Why trust it? The model doesn't decide the ranking. Code does: 50% category fit, 25% influence, 15% recency, 10% audience. And when the evidence is thin, the answer is 'insufficient evidence'." |
| 3:30 | 14 | "Next, we'd like to pilot this on three live WBT briefs and measure the time from brief to proposal." |
| 3:50 | 15 | "WBT Influence Room: brief to plan, every number traceable. Thank you." |

## Likely questions

**"Doesn't the LLM hallucinate?"**
It can, in the wording. But every number comes from tools written in code: the scores, the exclusivity check and the forecast. The agent works from the graph first. It goes to the web only when the graph has no answer, and then it says so. When the brief is unclear, it asks an open question.

**"Where does the data come from? Is it legal?"**
- Public profile and post data from Instagram, TikTok and YouTube, plus public campaign sources (press, awards, posts). Each campaign lists its sources and its gaps.
- Brand feedback stays private: it is never in git or in the graph.
- The radar scores are not sold to clients until Meta and YouTube approve the API use. The request drafts are in `docs/operations/`.

**"Your slide says 8,073 entities, but the app header says 2,675 nodes. Which is right?"**
Both. 8,073 entities and 13,206 relations is the full set of graph tables. The app shows the 2,675 nodes and 7,841 relations it draws: it leaves out 1,060 social accounts, 1,003 audience snapshots and 3,335 of the 4,440 posts. Campaign effectiveness, rosters and discovery still read every post from the full tables. The 74 campaigns in the app are all campaigns in the graph; 46 of them are the ones we researched in depth.

**"How good is the forecast?"**
It was back-tested on 899 posts it had not seen, from 11 creators. A machine-learning model did not beat the creator's own history: the median error was 64% for the model and 58% for the creator's history, and 48% of the posts fell inside the P25–P75 range. So the app uses the simpler method, shows the P25–P75 range, and says this openly.

**"Does the radar find the right creators?"**
We tested it against WBT's own roster, and it did not match. WBT's talents are mostly not YouTube-first, while the radar looks for rising YouTube creators. We chose not to tune it until it agreed with the roster, which would turn a scouting tool into a copy of the roster. Instead it is validated forward, on what the agents decide in the pipeline.

**"What is real and what is mocked?"**
Everything in the demo is live: the graph, the Gemini agent, the scores, the forecast and the exports. Step 7, the report, needs real results from the campaign. Until those exist, it says "insufficient evidence".

**"What did you build here, and what did you reuse?"**
Be upfront; it is listed in `submission.md`. Reused: the generic chat shell and the deck exporter from our earlier projects, and a v1 graph prototype. Built at HACKSTAGE: the WBT agent and workflow, the v3 graph and its pipelines, the research on 46 campaigns, the scoring and exclusivity checks, the radars and the forecast.

**"How would WBT use it on Monday?"**
- It runs on a laptop, and the research jobs run on Cloud Run.
- Production needs three things: login and roles, exclusivity at month level from real contracts, and the API approvals.
- We propose a pilot on 3 live briefs.

**"Business model?"**
For WBT, an internal tool, measured in hours saved per pitch and in deals that are no longer lost to conflicts. Later, the same room could be licensed to brands for a transparent shortlist.
