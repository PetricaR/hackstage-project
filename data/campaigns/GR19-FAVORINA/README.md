# De azi pâââână de Crăciun (Favorina) (GR19-FAVORINA): date pentru graful de talente

Campania de Crăciun 2019 a Lidl pentru brandul sezonier de dulciuri Favorina, făcută cu Global Records: colindul original „De azi pâââână de Crăciun”, cântat de Delia și sora ei, Oana Matache (21 octombrie 2019). Lidl a avut și o sală Favorina la Casa Lidl, la Târgul de Crăciun din Sibiu (15 noiembrie – 15 decembrie).

Nu are premii înregistrate.

## Structura

```
GR19-FAVORINA/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, youtube_check.json, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/GR19-FAVORINA/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 20 | Entități |
| `relationships.csv` | 32 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 3 | Talente din campanie |
| `people.csv` | 2 | Oameni (roluri profesionale) |
| `accounts.csv` | 9 | Conturi sociale |
| `content.csv` | 1 | Postări și videoclipuri |
| `songs.csv` | 1 | Piese |
| `events.csv` | 1 | Evenimente |
| `kpis.csv` | 1 | Indicatori |
| `competitor_campaigns.csv` | 1 | Campanii ale concurenței |
| `talent_brand_history.csv` | 1 | Alte parteneriate ale talentelor |
| `timeline.csv` | 3 | Cronologie |
| `sources.csv` | 3 | Surse |
| `gaps.csv` | 5 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-13)

| În datele brute | Acum |
|---|---|
| Mullen ca agenție de creație, promoția națională „Câștigă premii” | Eliminate: veneau dintr-o copie Scribd care nu se poate citi |
| BnMusic și Gașca Production ca management al Deliei | Eliminate: sunt site-uri de booking |
| Concurentul Carrefour | Eliminat: videoclipul e din 2023 |
| Milka 2018–2019 | Milka, Crăciunul 2018 (articol din 10 decembrie 2018) |
| Delia × Teilor | Eliminat: raportul anual citat nu s-a putut deschide |
| Organizatorul Casei Lidl: Golin | Organizator Lidl; Golin a emis comunicatul de presă |
| Autorii piesei | Muzica: Delia și Alex Cotoi; versurile: Delia, Radu Tiberiu Nantu și Alex Cotoi |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările YouTube sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Promoția pentru consumatori (doar în copia Scribd).
- Agenția de creație a videoclipului.

Lista completă: `data/gaps.csv`.
