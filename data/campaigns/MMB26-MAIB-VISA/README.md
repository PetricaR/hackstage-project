# maib | Visa Electric Spring (MMB26-MAIB-VISA): date pentru graful de talente

maib și Visa, parteneri generali ai Electric Spring 2026 (Arena Chișinău, 7 martie 2026) pentru al treilea an la rând: tombolă cu 500 de bilete pentru cardurile maib red noi, 20% reducere cu red sau Visa Signature și 10% cu celelalte carduri Visa maib, plus o întâlnire cu Andrew Rayel la maib park.

La MMB 2026 a luat **Bronze** la Best Live Music × Brand Experience.

## Structura

```
MMB26-MAIB-VISA/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, youtube_check.json, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/MMB26-MAIB-VISA/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 36 | Entități |
| `relationships.csv` | 50 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 14 | Talente din campanie |
| `people.csv` | 2 | Oameni (roluri profesionale) |
| `accounts.csv` | 5 | Conturi sociale |
| `content.csv` | 4 | Postări și videoclipuri |
| `events.csv` | 1 | Evenimente |
| `kpis.csv` | 9 | Indicatori |
| `financials.csv` | 2 | Bani |
| `competitor_campaigns.csv` | 3 | Campanii ale concurenței |
| `talent_brand_history.csv` | 2 | Alte parteneriate ale talentelor |
| `awards.csv` | 1 | Premii și nominalizări |
| `timeline.csv` | 7 | Cronologie |
| `sources.csv` | 7 | Surse |
| `gaps.csv` | 4 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-13)

| În datele brute | Acum |
|---|---|
| Setul YOUNA (xI6DY-3VLhY) | Eliminat: e un set Memory Loss din 2025 |
| Setul MORTEN de pe WorldMixNation și videoclipul ediției 2025 | Eliminate: reîncărcare de fan, respectiv altă ediție |
| Bisconcert creditat pe campanie | Organizatorul evenimentului, nu al campaniei |
| Membrii conducerii maib și administratorii firmei de ticketing | Eliminați: nu sunt creditați pe campanie |
| „VIP de la 600 MDL” < bilet general 700 MDL | 600 MDL e tranșa generală de la 18 februarie; 700 MDL pe iticket |
| Andrew Rayel × Native Instruments și × ZAGG | Eliminate: sursa nu se deschide (403) |
| Țări ghicite pentru artiști | Păstrate doar cele din surse (Andrew Rayel: Chișinău; MORTEN: Danemarca) |
| Întâlnirea cu Andrew Rayel pe 3 martie | Videoclipul e din 2 martie, deci întâlnirea a fost cel târziu atunci |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările YouTube sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Rezultatele promoției (carduri noi, bilete, participanți).
- Rolul NRG Publicis Moldova.
- În graful v3 există o entitate cu ID dublu: `company:bisconcert;agency:nrg-publicis-moldova`.

Lista completă: `data/gaps.csv`.
