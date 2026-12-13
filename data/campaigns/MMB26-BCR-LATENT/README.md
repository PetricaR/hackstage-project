# Latent: Giving a Generation Its Own Voice (MMB26-BCR-LATENT): date pentru graful de talente

Piesa și videoclipul „Latent” (Cojo și iRonic Distors, 10 noiembrie 2025), lansate cu Universal Music România ca o completare a platformei ZBOR a BCR, al cărei ambasador e Cojo. Înainte de lansare, Cojo s-a întâlnit cu comunitățile ZBOR din nouă orașe.

La MMB 2026 a luat **Silver** la Music for Good.

## Structura

```
MMB26-BCR-LATENT/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, youtube_check.json, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/MMB26-BCR-LATENT/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 31 | Entități |
| `relationships.csv` | 26 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 1 | Talente din campanie |
| `people.csv` | 5 | Oameni (roluri profesionale) |
| `accounts.csv` | 1 | Conturi sociale |
| `content.csv` | 2 | Postări și videoclipuri |
| `songs.csv` | 1 | Piese |
| `events.csv` | 1 | Evenimente |
| `kpis.csv` | 2 | Indicatori |
| `talent_brand_history.csv` | 1 | Alte parteneriate ale talentelor |
| `awards.csv` | 1 | Premii și nominalizări |
| `timeline.csv` | 4 | Cronologie |
| `sources.csv` | 4 | Surse |
| `gaps.csv` | 3 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-13)

| În datele brute | Acum |
|---|---|
| Echipa Golden Drum (12 oameni de la Cohn & Jansen, GRF+, Wavemaker) | Eliminată: creditele sunt pentru campania ZBOR, nu pentru „Latent” |
| 8 milioane EUR, 14 huburi, 212.000 de tineri | Eliminate: sunt cifrele platformei ZBOR |
| Cojo × George și × Kaufland („lansarea ERUPT”) | Eliminate: sursa era o pagină de arhivă crazyradio fără acest conținut |
| „Latent (Instrumental)”, 2026-10-15 | Eliminată: neconfirmată |
| Concertul de album de la Expirat, concurenții BT și ING | Eliminate: nu țin de campanie |
| Cojo ambasador ZBOR 2024-10-01 – 2026-12-31 | Ambasador confirmat (IQads, 12 noiembrie 2025); datele de început și sfârșit nu sunt publicate |
| Turneul ZBOR cu date estimate | Întâlnirile din cele nouă orașe, fără date (înainte de 10 noiembrie 2025) |
| Contract Universal din 2020 | Universal Music Romania e pe linia ℗ a piesei; datele contractului nu se știu |
| Echipa videoclipului ca angajați | Colaboratori creditați, fără WORKS_AT |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările YouTube sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Datele întâlnirilor ZBOR.
- Rolurile GRF+, Digitas și Cohn & Jansen (apar doar în lista MMB).
- Începutul ambasadoratului lui Cojo.

Lista completă: `data/gaps.csv`.
