# Cântec de leagăn pentru Polizu (MMB26-POLIZU): date pentru graful de talente

Salvați Copiii și The Drop (divizia de proiecte speciale Global Records) au strâns 3 milioane de euro pentru Maternitatea Polizu. 18 artiști Global Records au cântat pro bono „Să fim supereroi” (30 august 2024), produsă de Alex Cotoi.

La MMB 2026 a luat **Silver** la Music for Good.

## Structura

```
MMB26-POLIZU/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/MMB26-POLIZU/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 76 | Entități |
| `relationships.csv` | 116 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 20 | Talente din campanie |
| `accounts.csv` | 16 | Conturi sociale |
| `talent_brand_history.csv` | 11 | Alte parteneriate ale talentelor |
| `people.csv` | 20 | Echipe și persoane creditate |
| `songs.csv` | 1 | Piese |
| `content.csv` | 4 | Videoclipuri și postări |
| `awards.csv` | 2 | Premii și nominalizări |
| `kpis.csv` | 8 | Rezultate și ținte |
| `financials.csv` | 2 | Bani și oferte |
| `competitor_campaigns.csv` | 1 | Campanii concurente |
| `timeline.csv` | 4 | Cronologie |
| `sources.csv` | 10 | Surse |
| `gaps.csv` | 5 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-12)

| În datele brute | Acum |
|---|---|
| Donație Lidl de 3,2 mil. lei pentru campanie | Eliminată: suma a fost pentru 15 secții de neonatologie. Lidl rămâne partener, fără sumă |
| Gala Societății Civile: shortlist | Doar înscriere (`ENTRY`, `UNVERIFIED`); pagina nu arată un rezultat |
| Patru KPI-uri | Opt, cu 1 milion de persoane atinse, 24 de posturi TV și vizualizările YouTube |
| Omid Ghannadi, ambasador | Membru în echipa clientului, cum apare în credite |
| 2 persoane de la Global Records | 9, plus Loops Production ca producător |
| Alina Eremia × Pepsi din 2026 | Din 2024 |
| Dayana la Global Records din 2020 | Fără dată: 2020 e debutul ei solo |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Ținta și suma strânsă sunt ambele 3 milioane de euro: e corect, ținta a fost atinsă. Investiția totală a depășit 3,6 milioane.
- Cât a donat fiecare companie.
- Florian Rus × Hope and Homes: raportul citat nu îl menționează (`UNVERIFIED`).
- Pagina campaniei (salvaticopiii.ro) și rapoartele anuale PDF nu s-au putut citi.

Lista completă: `data/gaps.csv`.
