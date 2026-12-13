# #GETHOMESAFE (DROP24-GETHOMESAFE): date pentru graful de talente

Serviciu gratuit pe WhatsApp, oferit de SSG Security împreună cu Erika Isac: utilizatoarele își trimit locația live, iar dacă se simt în pericol scriu „Macarena” (de la versul din piesa ei), ca să fie alertată cea mai apropiată echipă SSG. Disponibil în București și Ilfov, lansat pe 23 mai 2024. Proiect The Drop (Global Records), media UM, amplificat de KISS FM.

Nu are premii înregistrate.

## Structura

```
DROP24-GETHOMESAFE/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, youtube_check.json, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/DROP24-GETHOMESAFE/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 38 | Entități |
| `relationships.csv` | 59 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 1 | Talente din campanie |
| `people.csv` | 19 | Oameni (roluri profesionale) |
| `accounts.csv` | 4 | Conturi sociale |
| `songs.csv` | 1 | Piese |
| `kpis.csv` | 3 | Indicatori |
| `financials.csv` | 1 | Bani |
| `competitor_campaigns.csv` | 1 | Campanii ale concurenței |
| `talent_brand_history.csv` | 4 | Alte parteneriate ale talentelor |
| `timeline.csv` | 5 | Cronologie |
| `sources.csv` | 7 | Surse |
| `gaps.csv` | 5 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-13)

| În datele brute | Acum |
|---|---|
| Agenția media „McCann” | UM Romania (creditul spune „UM”) |
| Trei videoclipuri ca materiale ale campaniei | Eliminate: un lyric video de fan, sesiunea live Kiss FM din februarie 2024 și un short Coca-Cola din 2023 |
| Reprezentarea WBT, cu sursa articolului despre The Drop | Sursa e roster-ul WBT; articolul nu o numește pe Erika |
| Claudiu Ilioiu (GTU) | Eliminat: nu e creditat pe campanie |
| Studiul Publicis despre „Macarena” ca rezultat | Reper dinaintea campaniei (martie 2024) |
| Colaborarea cu MGL și concurentul „STOP ABUZ” | Eliminate: sursa era doar o pagină de canal, respectiv 403 |
| Erika × Coca-Cola din articolul MMB | Coca-Cola on Tour, 2026 (MMB26-COKE-TOUR); separat, un short #AD Coke Studio din 2023 |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările YouTube sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Postările campaniei pe Instagram și TikTok nu au fost colectate.
- Numărul de utilizatoare și de intervenții.
- Bugetul.

Lista completă: `data/gaps.csv`.
