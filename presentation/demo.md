# Demo: one live run, brief to deck

[`demo.gif`](demo.gif) and [`screenshots/`](screenshots) come from live sessions. The main run (screens 1–6) was recorded on 13 Dec 2026 at about 06:45 with Gemini. Screens 8–10 were recorded the same morning, at about 09:15. Nothing in them is staged. The graph was updated with more campaign data afterwards, so a run today shows more nodes (3,304 instead of 2,675) and slightly different figures, such as 7.25× instead of 7.42× for Samsung × INNA. The app is in Romanian, the language of WBT's clients.

| # | What you see | Time | Screenshot |
|---|---|---|---|
| 1 | The brief: Garnier, a new SPF range for Gen Z (18–24), summer 2027, Instagram and TikTok, €40,000, no exclusivity conflicts in skincare | — | [01-brief.png](screenshots/01-brief.png) |
| 2 | Brief, audit, influence map and a scored shortlist of 6 talents | 48 s | [02-shortlist-exclusivity.png](screenshots/02-shortlist-exclusivity.png) |
| 3 | The top-scoring creator is excluded: she worked with Bioderma, a skincare competitor, in 2025. The graph draws the conflict | — | same |
| 4 | Shortlist approved, then strategy and campaign plan | 42 s | [04-strategy.png](screenshots/04-strategy.png) |
| 5 | Forecast: 2.29M views, P25–P75 range 1.59M–4.59M, the method, and what could not be estimated | — | [03-forecast-p25-p75.png](screenshots/03-forecast-p25-p75.png) |
| 6 | "Export the plan": Markdown, A4 PDF, PowerPoint and Google Slides. With no results yet, the verdict reads "insufficient evidence" | 18 s | [05-export-insufficient-evidence.png](screenshots/05-export-insufficient-evidence.png) |
| 7 | The Instagram radar's search page | — | [07-radar-instagram.png](screenshots/07-radar-instagram.png) |
| 8 | New business: WBT against competing agencies, and the brands to call next, with conflicts flagged | 20 s | [08-agency-benchmark-prospects.png](screenshots/08-agency-benchmark-prospects.png) |
| 9 | Did it work? Samsung × INNA at 7.4× the creator's usual views (median of 3 posts), with the campaign dossier | 25 s | [09-campaign-effectiveness-dossier.png](screenshots/09-campaign-effectiveness-dossier.png) |
| 10 | YouTube radar: food creators with 1k–20k subscribers, 6 of 10 worth contacting. We blurred the names, because these are real recruiting targets | — | [06-radar-youtube.png](screenshots/06-radar-youtube.png) |

## Run it yourself

```bash
cp .env.example .env && make setup && make dev   # UI on http://localhost:3010
```

Paste these three messages, one at a time:

1. `Brief: Garnier lansează o gamă nouă de protecție solară pentru Gen Z (18–24 ani) în România. Obiectiv: notorietate și trial în vara 2027 (iunie–august), pe Instagram și TikTok, cu buget de 40.000 EUR. Vrem creatori autentici, fără conflicte de exclusivitate cu competitorii din skincare. Fă workflow-ul complet.`
2. `Păstrăm shortlist-ul de 6 talente. Continuă cu strategia, planul de campanie și estimarea vizualizărilor.`
3. `Exportă planul complet ca prezentare.`

For the other features, start a new conversation for each:

- `Compară WBT cu Squad Influencers, Romanian Artists Agency și Influence Room (influenceroom.ro): roster, clienți și premii. Ce branduri-prospect ar trebui să contacteze WBT și de ce?`
- `Cât de eficientă a fost campania Samsung Bilet doar dus (MMB26-SAMSUNG-BILET)? Deschide și dosarul campaniei.`
- Radar YouTube tab → „Food, la început de drum”.

Model answers vary from run to run. The scores, the exclusivity check and the forecast are computed in code, so they come out the same each time.
