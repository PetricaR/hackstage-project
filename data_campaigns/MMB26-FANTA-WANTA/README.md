# Wanta Fanta (MMB26-FANTA-WANTA): date pentru graful de talente

Mira devine ambasadoarea Fanta în România și lansează pe 8 iulie 2025 piesa și videoclipul „Wanta Fanta”. Campania a inclus doze în ediție limitată și un concurs pe Instagram-ul ei (22–27 iulie 2025).

La MMB 2026 a ajuns doar pe **shortlist**, la Best Use of Sound & Music in a Brand Campaign.

## Structura

```
MMB26-FANTA-WANTA/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, youtube_check.json, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data_campaigns/MMB26-FANTA-WANTA/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 17 | Entități |
| `relationships.csv` | 18 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 1 | Talente din campanie |
| `accounts.csv` | 3 | Conturi sociale |
| `talent_brand_history.csv` | 2 | Alte parteneriate ale talentelor |
| `songs.csv` | 1 | Piese |
| `content.csv` | 1 | Videoclipuri și postări |
| `awards.csv` | 1 | Premii și nominalizări |
| `kpis.csv` | 3 | Rezultate și ținte |
| `financials.csv` | 2 | Bani și premii |
| `competitor_campaigns.csv` | 1 | Campanii concurente |
| `timeline.csv` | 4 | Cronologie |
| `sources.csv` | 9 | Surse |
| `gaps.csv` | 6 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-12)

| În datele brute | Acum |
|---|---|
| Două piese: a Mirei și a artistei WANTA | Doar a Mirei. Cealaltă e o lansare Universal Music Spain pentru platforma internațională |
| Global Records, labelul piesei | Fără label: drepturile sunt ale Mirei, conform paginii YouTube. Global Records rămâne în creditul MMB |
| Campania durează până în iunie 2026 | 8–27 iulie 2025. Concursul de gaming din 2026 nu are legătură dovedită cu Mira |
| Videoclipul Mira x Vescan și două TikTok-uri cu versuri | Eliminate: nu sunt materiale ale campaniei |
| Fondul de premii, estimat | Confirmat din regulament: 8.872,5 lei (25 de kituri) |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Până când e Mira ambasadoare Fanta.
- Vânzări, coduri folosite și buget media.

Lista completă: `data/gaps.csv`.
