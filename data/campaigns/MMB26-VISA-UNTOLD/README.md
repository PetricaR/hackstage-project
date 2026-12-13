# UNTOLD Creators by Visa – From First Step to Mainstage (MMB26-VISA-UNTOLD): date pentru graful de talente

Programul de mentorat Visa × UNTOLD pentru tineri DJ, producători, creatori de conținut și organizatori de evenimente, lansat în aprilie 2024 și organizat de Line Agency. Câștigătorul DJ din 2025, GOME, a cântat pe Mainstage la UNTOLD.

La MMB 2026 a luat **Silver** la Best Support for Emerging Talent și a fost pe shortlist la Music for Good.

## Structura

```
MMB26-VISA-UNTOLD/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, youtube_check.json, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/MMB26-VISA-UNTOLD/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 41 | Entități |
| `relationships.csv` | 40 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 11 | Talente din campanie |
| `people.csv` | 9 | Oameni (roluri profesionale) |
| `accounts.csv` | 6 | Conturi sociale |
| `content.csv` | 7 | Postări și videoclipuri |
| `events.csv` | 2 | Evenimente |
| `kpis.csv` | 17 | Indicatori |
| `financials.csv` | 1 | Bani |
| `competitor_campaigns.csv` | 1 | Campanii ale concurenței |
| `talent_brand_history.csv` | 3 | Alte parteneriate ale talentelor |
| `awards.csv` | 2 | Premii și nominalizări |
| `timeline.csv` | 8 | Cronologie |
| `sources.csv` | 10 | Surse |
| `gaps.csv` | 4 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-13)

| În datele brute | Acum |
|---|---|
| „Lorenzio” ca autor al mixului din 2026 | AFTERMATH: numele din titlul videoclipului |
| Piesa „Dudadu Flip” (Goldcher × Irina Rimes) | Eliminată: videoclipul citat e „GOLDCHER | UNTOLD Office Sessions” |
| UNTOLD S.R.L. ca organizator | Organizatorul e Line Agency S.R.L. (regulament); UNTOLD e creditat ca festival co-creator |
| Roxana Popa angajată la Line Agency | Doar „Project Manager UNTOLD Creators”; firma nu e numită |
| Administratoarea Line Agency „din 2017-05-08” | Data era a înființării firmei; perioada e necunoscută |
| Marius Moga × HONOR | Eliminat: pagina Golden Drum citată nu îl menționează |
| Marius Moga × Dedeman, 2026-04-01 | Confirmat: e personajul principal al spotului (IQads, 9 aprilie 2026) |
| George Hora semnat la Studio 66 | Eliminat: Wikipedia nu spune asta |
| Concurentul BCR „18 ani” | Eliminat: rândul avea agențiile altei campanii |
| Finaliștii 2025 incompleți, fără mentori | 5 finaliști DJ și 9 mentori (Business Review, Revista Biz) |
| Videoclipul ASHPOT (link de căutare) | Eliminat |
| KPI-urile ediției 2026 | 11.550 de înscrieri, 95 de selectați, peste 100 de ore de mentorat, peste 30 de experți |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările YouTube sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Ce ediție acoperă înscrierea la MMB: titlul se potrivește cu 2025 (GOME pe Mainstage).
- Câștigătorii din 2026 nu sunt publicați.
- Cine sunt AFTERMATH, SIMA și SASAC: apar doar ca nume pe canalul programului.

Lista completă: `data/gaps.csv`.
