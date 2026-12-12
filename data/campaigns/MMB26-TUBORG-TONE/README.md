# Setting the Tone, Season After Season (MMB26-TUBORG-TONE): date pentru graful de talente

Irina Rimes este vocea Tuborg România, vara și de Crăciun: „Tuborg Christmas Brew” (noiembrie 2023), „Dau tonul” (iulie 2024) și concertul Christmas Brew din 5 decembrie 2026.

La MMB 2026 a luat **Bronze** la Best Artist × Brand Collaboration. Creditul oficial: „Irina Rimes, Tuborg, Global Records”.

## Structura

```
MMB26-TUBORG-TONE/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/MMB26-TUBORG-TONE/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 42 | Entități |
| `relationships.csv` | 36 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 4 | Talente din campanie |
| `accounts.csv` | 4 | Conturi sociale |
| `talent_brand_history.csv` | 13 | Alte parteneriate ale talentelor |
| `people.csv` | 6 | Echipe și persoane creditate |
| `songs.csv` | 2 | Piese |
| `content.csv` | 2 | Videoclipuri și postări |
| `events.csv` | 2 | Evenimente |
| `awards.csv` | 1 | Premii și nominalizări |
| `kpis.csv` | 2 | Rezultate și ținte |
| `timeline.csv` | 5 | Cronologie |
| `sources.csv` | 12 | Surse |
| `gaps.csv` | 6 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-12)

| În datele brute | Acum |
|---|---|
| Două evenimente, pe 4 și 5 decembrie 2026 | Unul singur: 5 decembrie, Hard Rock Cafe București |
| Videoclipul „Christmas Brew” era al unui canal de fani | Videoclipul oficial, de pe canalul Tuborg Romania (29.11.2023) |
| Andrei Niculae, prezentator | DJ set, doar la petrecerea din 5 decembrie |
| „Dau tonul”, lansată pe 1 iulie 2024 | 17 iulie 2024, cu credite audio și video din pagina YouTube |
| Niciun KPI | Vizualizări citite direct de pe YouTube: 1.176.390 și 242.592 |
| Pepsi Space trecut drept campanie concurentă | Eliminat: era tot o colaborare a Irinei, la băuturi răcoritoare |
| Zalando, Moldtelecom și Pepsi, `CONFIRMED` | `UNVERIFIED`: paginile citate nu o menționează sau nu s-au putut citi |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Când a început exact parteneriatul: presa locală spune patru ani, primul material datat e din noiembrie 2023.
- Wefflermark apare la reclama locală din 2023, nu și în creditul MMB (`CORROBORATED`).
- Firma care operează Tuborg în România: registrul nu s-a putut citi (`UNVERIFIED`).

Lista completă: `data/gaps.csv`.
