# BeatAgora (MMB26-BRD-BEATAGORA): date pentru graful de talente

Program național de educație muzicală inițiat de Zoli Toth și derulat de Asociația Star Education, cu BRD partener fondator din 2023. RetuRO e sponsor principal, iar Fundația Orange a dat un grant. La finalul lui 2026 programul era în 25 de licee din 23 de localități.

La MMB 2026 a luat **Bronze** la Music for Good și a fost pe shortlist la Best Support for Emerging Talent.

## Structura

```
MMB26-BRD-BEATAGORA/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, youtube_check.json, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/MMB26-BRD-BEATAGORA/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 40 | Entități |
| `relationships.csv` | 40 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 13 | Talente din campanie |
| `people.csv` | 4 | Oameni (roluri profesionale) |
| `accounts.csv` | 2 | Conturi sociale |
| `content.csv` | 1 | Postări și videoclipuri |
| `songs.csv` | 1 | Piese |
| `events.csv` | 3 | Evenimente |
| `kpis.csv` | 17 | Indicatori |
| `financials.csv` | 4 | Bani |
| `competitor_campaigns.csv` | 2 | Campanii ale concurenței |
| `talent_brand_history.csv` | 2 | Alte parteneriate ale talentelor |
| `awards.csv` | 2 | Premii și nominalizări |
| `timeline.csv` | 8 | Cronologie |
| `sources.csv` | 13 | Surse |
| `gaps.csv` | 3 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-13)

| În datele brute | Acum |
|---|---|
| Câștigătorii concursurilor de tobe și chitară ca talente | Eliminați: sunt elevi, mulți minori (categoria 7–11 ani). Au rămas doar cifrele |
| Zoli Toth × BRD pentru „Ecofrecvența” | Greșit: sponsorul emisiunii e Aqua Carpatica (din 2022). BRD rămâne pentru BeatAgora (2023) |
| Piesa „Suppressed” a trupei Zennyth | Eliminată: pagina Shazam citată e a altui artist |
| 75 de înscriși la chitară | 72 pe pagina finală a concursului (75 anunțați la prezentarea juriului) |
| Jurații ca „ambasadori” | Juriu, cu trupa fiecăruia (byron, Vița de Vie, Irina Rimes, Smiley, Nightlosers, :umbra, AFLMSMP) |
| Lipsea gala | Gala Laureaților, 4 iunie 2026, ARCUB, cu trupele Zennyth și Flight |
| Orange intrată din 2025 | Grant Fundația Orange, propus de o angajată Orange; data de început nu e publicată |
| Videoclipul YouTube ca material BRD | Reportaj al Televiziunii Adolescenților (media câștigată) |
| KPI-uri amestecate (pilot și 2026) | Separate: pilot 2023–2024 ca reper, cifrele din 2026 ca realizat, ținta de 50 de licee până în 2029 |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările YouTube sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Cât au investit BRD și RetuRO.
- Când au început sprijinul RetuRO și grantul Orange.
- Rolul Ministerului Educației (partener instituțional) nu e modelat.

Lista completă: `data/gaps.csv`.
