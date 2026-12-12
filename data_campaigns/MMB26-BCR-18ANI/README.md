# 18 ani: The Parents' Anthem, Sung for Their Kids (MMB26-BCR-18ANI): date pentru graful de talente

E vorba de piesa „Generații” (15 decembrie 2025): un dialog tată–fiu între Tudor Chirilă și Cojo, la invitația BCR, construit pe „18 ani” de la Vama Veche. Producție: Dan Opriș; mix și master: Gelu Ionescu.

La MMB 2026 a luat **Silver** la Best Use of Sound & Music in a Brand Campaign.

## Structura

```
MMB26-BCR-18ANI/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, youtube_check.json, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data_campaigns/MMB26-BCR-18ANI/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 24 | Entități |
| `relationships.csv` | 29 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 2 | Talente din campanie |
| `accounts.csv` | 3 | Conturi sociale |
| `talent_brand_history.csv` | 2 | Alte parteneriate ale talentelor |
| `people.csv` | 3 | Echipe și persoane creditate |
| `songs.csv` | 2 | Piese |
| `content.csv` | 2 | Videoclipuri și postări |
| `awards.csv` | 1 | Premii și nominalizări |
| `kpis.csv` | 2 | Rezultate și ținte |
| `competitor_campaigns.csv` | 2 | Campanii concurente |
| `timeline.csv` | 3 | Cronologie |
| `sources.csv` | 7 | Surse |
| `gaps.csv` | 4 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-12)

| În datele brute | Acum |
|---|---|
| Videoclipul BCR, trecut drept videoclipul oficial | Cel oficial e pe canalul lui Tudor Chirilă (381.023 vizualizări); cel BCR are 49.857 |
| 67.000 de participanți și 5.000 de evenimente, ca rezultate | Eliminate: sunt ale programului ZBOR, nu ale piesei |
| Tudor Chirilă și Cojo, ambasadori | Interpreți și autori: sursele nu folosesc cuvântul ambasador |
| Universal Music, labelul piesei | Fără label: videoclipurile nu îl numesc; rămâne în creditul MMB |
| iRonic Distors, producătorul piesei | Doar în creditul MMB, fără rol precizat |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Ce label a lansat piesa.
- Contractele lui Cojo cu Universal și 10KYU: sursa nu s-a putut citi (`UNVERIFIED`).

Lista completă: `data/gaps.csv`.
