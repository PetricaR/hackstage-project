# Color-Up Your Summer Look (MMB26-AVON-COLORUP): date pentru graful de talente

Avon și Irina Rimes au lansat în iulie 2024 piesa „Dulce amară”, cu un videoclip-puzzle: ordinea corectă a secvențelor dădea un cod de reducere de 15%. Agenția este Oxygen.

La MMB 2026 a luat **Silver** la Best Brand Integration in Music Content și a fost pe shortlist la Best Use of Sound. Oxygen listează și trei premii Internetics 2024 (un Gold, două Silver) și un Romanian PR Award.

## Structura

```
MMB26-AVON-COLORUP/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   ├── report.md    ← raportul agentului (necorectat)
│   └── images/ecosystem_strategy.png   ← generată de agent
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data_campaigns/MMB26-AVON-COLORUP/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 80 | Entități |
| `relationships.csv` | 79 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 6 | Talente din campanie |
| `accounts.csv` | 10 | Conturi sociale |
| `talent_brand_history.csv` | 20 | Alte parteneriate ale talentelor |
| `people.csv` | 25 | Echipe și persoane creditate |
| `songs.csv` | 1 | Piese |
| `content.csv` | 3 | Videoclipuri și postări |
| `events.csv` | 1 | Evenimente |
| `awards.csv` | 6 | Premii și nominalizări |
| `kpis.csv` | 8 | Rezultate și ținte |
| `financials.csv` | 1 | Bani și oferte |
| `competitor_campaigns.csv` | 1 | Campanii concurente |
| `timeline.csv` | 5 | Cronologie |
| `sources.csv` | 6 | Surse |
| `gaps.csv` | 5 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-12)

| În datele brute | Acum |
|---|---|
| Doar videoclipul „shuffled” (74.068 vizualizări) | Și videoclipul oficial (872.137) și filmul de pe canalul Avon (561.968) |
| Claudia Neagoe, Silvia Dumitru, Anișoara Mina | Eliminate: sunt creditate la piesa „Easy” din 2025, altă campanie Avon |
| Echipa de filmare, angajată la Loops | Doar creditată pe campanie; angajat la Loops rămâne Radu Lupu |
| Irina Rimes a cântat la Beach, Please! | Eliminat: sursele confirmă doar activarea Avon la festival |
| Maybelline, campanie la Beach, Please! | Eveniment de machiaj la Bebe Tei Brașov, 28–30 iunie 2024 |
| Olivia Addams, fără label | Roton Music, conform paginii actuale; în 2024 era la Global Records |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Miruna Bogdan (MIXX) sau Miruna Simina (comunicat)? Probabil aceeași persoană.
- MIXX menționează încă 13 creatori, fără nume.
- Rezultatele finale față de ținta de peste 23 de milioane de vizualizări.

Lista completă: `data/gaps.csv`.
