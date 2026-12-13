# Viața de familie nu e cum te aștepți. E mai tare (GR19-LIDL-POEM): date pentru graful de talente

Campania de brand Lidl România din 18 aprilie 2019: un spot manifest despre un cuplu care devine familie, cu „POEM” (The Motans feat. Irina Rimes, Global Records) pe coloana sonoră.

Nu are premii înregistrate.

## Structura

```
GR19-LIDL-POEM/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, youtube_check.json, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/GR19-LIDL-POEM/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 53 | Entități |
| `relationships.csv` | 43 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 2 | Talente din campanie |
| `people.csv` | 7 | Oameni (roluri profesionale) |
| `accounts.csv` | 11 | Conturi sociale |
| `content.csv` | 2 | Postări și videoclipuri |
| `songs.csv` | 2 | Piese |
| `events.csv` | 1 | Evenimente |
| `kpis.csv` | 8 | Indicatori |
| `competitor_campaigns.csv` | 1 | Campanii ale concurenței |
| `talent_brand_history.csv` | 15 | Alte parteneriate ale talentelor |
| `timeline.csv` | 6 | Cronologie |
| `sources.csv` | 6 | Surse |
| `gaps.csv` | 4 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-13)

| În datele brute | Acum |
|---|---|
| Echipa videoclipului „POEM” creditată pe campanie | E creditată pe videoclipul piesei, nu pe spotul Lidl |
| Concertul The Motans de la Arenele Romane ca parte a campaniei | Lidl e doar mulțumit în videoclipul concertului; legătura cu campania nu e dovedită |
| Textierul sloven Feri Lainšček | Eliminat: e versiunea Lidl Slovenia din 2021 (păstrată doar în cronologie) |
| Irina Rimes × Avon (tracker) | Eliminat |
| The Motans × Google, fără dată | #DateToDonate (N-avem SANGE?!, Google și Lidl), decembrie 2021; adăugată și Irina Rimes |
| Concurenți Kaufland din 2022–2025 | Eliminați; a rămas campania aniversară Carrefour din 2019 |
| Cifrele piesei puse pe campanie | Marcate ca cifre ale piesei „POEM” |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările YouTube sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Agenția de creație a spotului nu e numită în sursele citite.
- Rezultatele spotului în afara YouTube.

Lista completă: `data/gaps.csv`.
