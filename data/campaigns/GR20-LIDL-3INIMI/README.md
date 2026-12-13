# În familie, facem mereu loc (GR20-LIDL-3INIMI): date pentru graful de talente

Campania de imagine Lidl din 19 iunie 2020, semnată de Mullen: spot manifest pe „3 inimi”, scrisă special pentru el de Irina Rimes și Carla's Dreams (primul lor duet). Spotul l-a introdus pe Pufarici, primul personaj 3D dintr-o campanie de brand Lidl, care apare și în videoclipul piesei și în filtrele AR de pe Instagram.

A câștigat **YouTube Ads Leaderboard People's Choice** la Internetics 2020.

## Structura

```
GR20-LIDL-3INIMI/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, youtube_check.json, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/GR20-LIDL-3INIMI/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 59 | Entități |
| `relationships.csv` | 49 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 2 | Talente din campanie |
| `people.csv` | 18 | Oameni (roluri profesionale) |
| `accounts.csv` | 10 | Conturi sociale |
| `content.csv` | 2 | Postări și videoclipuri |
| `songs.csv` | 1 | Piese |
| `kpis.csv` | 4 | Indicatori |
| `competitor_campaigns.csv` | 2 | Campanii ale concurenței |
| `talent_brand_history.csv` | 15 | Alte parteneriate ale talentelor |
| `awards.csv` | 1 | Premii și nominalizări |
| `timeline.csv` | 5 | Cronologie |
| `sources.csv` | 7 | Surse |
| `gaps.csv` | 4 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-13)

| În datele brute | Acum |
|---|---|
| Clubul lui Pufarici (Dino Parc, 2021) | Eliminat: e un concurs din anul următor |
| Golin creditat la PR | Eliminat: nicio sursă |
| 15 milioane de redări (pagină de căutare) | Eliminat |
| Upload-ul „Topic” ca videoclip oficial | Marcat ca audio auto-generat |
| Carla's Dreams semnat la Global Records (sursă 503) | Confirmat din linia ℗ Global Records a piesei |
| NGM și Loops la „producție” | Producția videoclipului piesei, care face parte din campanie (apare Pufarici) |
| Superbet × Carla's Dreams | Eliminat: pagina nu s-a încărcat |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările YouTube sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Vizualizările videoclipului oficial azi (doar 8 milioane în septembrie 2020).
- Rezultatele filtrelor AR.

Lista completă: `data/gaps.csv`.
