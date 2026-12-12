# Bilet doar dus – A Christmas Song for Everyone Far From Home (MMB26-SAMSUNG-BILET): date pentru graful de talente

„Bilet doar dus” este piesa INNEI despre dorul de casă, lansată pe 29 noiembrie 2024. Legătura cu Samsung e confirmată de postarea ei de pe TikTok din 13 decembrie 2024, marcată `#ad @Samsung Romania`.

La MMB 2026 a luat **Bronze** la Best Brand Integration in Music Content. Creditul oficial: „INNA, Samsung, Global Records”.

## Structura

```
MMB26-SAMSUNG-BILET/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/MMB26-SAMSUNG-BILET/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 29 | Entități |
| `relationships.csv` | 20 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 1 | Talente din campanie |
| `accounts.csv` | 3 | Conturi sociale |
| `talent_brand_history.csv` | 10 | Alte parteneriate ale talentelor |
| `people.csv` | 4 | Echipe și persoane creditate |
| `songs.csv` | 1 | Piese |
| `content.csv` | 3 | Videoclipuri și postări |
| `awards.csv` | 1 | Premii și nominalizări |
| `kpis.csv` | 4 | Rezultate și ținte |
| `competitor_campaigns.csv` | 1 | Campanii concurente |
| `timeline.csv` | 5 | Cronologie |
| `sources.csv` | 13 | Surse |
| `gaps.csv` | 5 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-12)

| În datele brute | Acum |
|---|---|
| Piesa campaniei: „Christmas Version” din decembrie 2025 | Piesa originală. „Christmas Version” e publicată de „DJ Santa”, are 85 de vizualizări și a fost eliminată |
| Perioada: decembrie 2025 | 29 noiembrie – decembrie 2024 |
| Un singur KPI, dintr-un tracker | YouTube: 3.538.490 și 497.496 vizualizări; TikTok: 551.900 redări, 23.800 aprecieri |
| INNA ambasadoare Samsung, fără dată | Din 2022 (anunț în Elle) |
| Publicis și Ioana Mârzac Sigârteu | Eliminate: apar la alte proiecte Samsung |
| Coca-Cola Music Cans, 2018 | Fără an: pagina Effie nu îl precizează |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Ce agenție și ce echipă Samsung au lucrat la campanie. Cheil e trecută doar ca agenție generală a brandului.
- Dacă INNA mai e ambasadoare Samsung.

Lista completă: `data/gaps.csv`.
