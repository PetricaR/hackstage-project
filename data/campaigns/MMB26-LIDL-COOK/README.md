# Let Us Cook (MMB26-LIDL-COOK): date pentru graful de talente

Serial YouTube în trei episoade, făcut de Golin Ketchum pentru cei 15 ani de Lidl în România. DJ Mă-ta pune muzică, iar un creator gătește: Dragoș Neacșa cu Balkandreea (8 iunie 2026), Amy Claire cu Maria Zvinca (22 iunie), Bianca Adam cu BEATHEICE (4 iulie).

La MMB 2026 a luat **Silver** (Best Use of Sound & Music) și **Bronze** (Best Brand Integration). La Webstock 2026 a luat **Bronze** și două nominalizări.

## Structura

```
MMB26-LIDL-COOK/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, youtube_check.json, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/MMB26-LIDL-COOK/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 52 | Entități |
| `relationships.csv` | 45 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 7 | Talente din campanie |
| `accounts.csv` | 6 | Conturi sociale |
| `talent_brand_history.csv` | 2 | Alte parteneriate ale talentelor |
| `people.csv` | 25 | Echipe și persoane creditate |
| `content.csv` | 5 | Videoclipuri și postări |
| `events.csv` | 1 | Evenimente |
| `awards.csv` | 5 | Premii și nominalizări |
| `kpis.csv` | 6 | Rezultate și ținte |
| `competitor_campaigns.csv` | 2 | Campanii concurente |
| `timeline.csv` | 5 | Cronologie |
| `sources.csv` | 7 | Surse |
| `gaps.csv` | 5 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-12)

| În datele brute | Acum |
|---|---|
| Episodul 1 era trecut drept episodul 2, iar al doilea lipsea | Toate trei, cu data, distribuția și vizualizările fiecăruia |
| Episodul 2 pe 30 iunie, episodul 3 pe 15 iulie (estimate) | 22 iunie și 4 iulie |
| Amy Claire și Maria Zvinca la WBT, Bianca Adam la HITalent | `UNVERIFIED`: paginile citate nu le menționează |
| Maria Zvinca × Pepsi și Samsung | Eliminate: apare acolo ca angajată de agenție, nu ca influencer |
| Balkandreea × Hermès | Eliminat: nu apare în articolul citat |
| O reclamă Coca-Cola și o postare Lidl din 2025, în conținut | Eliminate; colaborarea Biancăi Adam cu Coca-Cola rămâne în istoricul ei |
| Un singur om de la StudioSet | Plus 5 persoane din echipa de producție |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Cine le reprezintă pe Amy Claire, Maria Zvinca și Bianca Adam.
- Șefa de marketing Lidl apare ca Ioana Radu în două liste de credite și ca Oana Radu într-un citat.

Lista completă: `data/gaps.csv`.
