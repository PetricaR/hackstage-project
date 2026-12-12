# Chosen to Be Believed (MMB26-BCR-CHOSEN): date pentru graful de talente

**Setul e intenționat mic.** Nu am găsit nicio sursă publică despre această campanie, în afară de lista MMB: „Tudor Chirilă, BCR, GRF+, Agenția de Vise, Cohn & Jansen, Digitas”.

La MMB 2026 a luat **Silver** la Best Artist × Brand Collaboration.

## Structura

```
MMB26-BCR-CHOSEN/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, youtube_check.json, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/MMB26-BCR-CHOSEN/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 13 | Entități |
| `relationships.csv` | 14 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 1 | Talente din campanie |
| `accounts.csv` | 1 | Conturi sociale |
| `talent_brand_history.csv` | 1 | Alte parteneriate ale talentelor |
| `awards.csv` | 1 | Premii și nominalizări |
| `timeline.csv` | 1 | Cronologie |
| `sources.csv` | 2 | Surse |
| `gaps.csv` | 2 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-12)

| În datele brute | Acum |
|---|---|
| Piesa „Generații” și Cojo | Eliminate: țin de MMB26-BCR-18ANI, iar Cojo nu e în creditul acestei campanii |
| KPI-uri, eveniment și echipă din programul ZBOR | Eliminate: ZBOR e alt proiect BCR |
| Premiile Golden Drum și COMMA | Eliminate: sunt pentru ZBOR |
| Premiile MMB ale celorlalte două campanii BCR | Eliminate; a rămas Silver-ul propriu |
| Două videoclipuri Cojo din 2020 | Eliminate: sunt piese de pe albumul lui |
| Perioada 2024–2026 | Necunoscută |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Ce a fost, concret, campania: de întrebat BCR, GRF+ sau Agenția de Vise.
- Legătura cu „Generații”: probabil același parteneriat, dar nu e confirmat.

Lista completă: `data/gaps.csv`.
