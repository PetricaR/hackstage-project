# Wizz Away – A Summer Anthem With a Boarding Pass (MMB26-WIZZ-AWAY): date pentru graful de talente

INNA lansează pe 12 iunie 2026 piesa „Wizz Away”, cu videoclip, ca „imn al verii” pentru Wizz Air.

La MMB 2026, campania a primit **Silver** la Best Artist × Brand Collaboration și a ajuns doar pe **shortlist** la Best Live Music × Brand Experience. Creditul oficial MMB este „INNA, Wizz Air, Global Records”.

## Structura

```
MMB26-WIZZ-AWAY/
├── data/                      ← datele finale, pentru încărcarea în graf
├── report/
│   ├── report.md              ← raportul narativ al agentului (necorectat)
│   └── images/ecosystem_diagram.png   ← generată de agent; arată Global Records drept „REPRESENTED_BY” (greșit: reprezentarea e WBT)
└── research_run/
    ├── raw_tables/            ← tabelele brute ale agentului (neatinse)
    ├── quality_report.md, id_mapping.csv, excluded_rows.csv
    ├── curate_data.py         ← reface data/ (post-procesare + corecturi manuale)
    └── prompt.md, thoughts.log, run_meta.json
```

Pentru a reface `data/`: `python data/campaigns/MMB26-WIZZ-AWAY/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Ce conține |
|---|---:|---|
| `entities.csv` | 28 | Campania, Wizz Air, INNA, Global Records, NGM Creative, Loops Production, 5 persoane, premiile |
| `relationships.csv` | 29 | Muchii cu perioadă, sursă și nivel de încredere |
| `talents.csv`, `accounts.csv` | 1, 4 | INNA: agenția WBT, labelul Global Records; Instagram (3,6 mil. urmăritori), TikTok, YouTube, Spotify |
| `talent_brand_history.csv` | 6 | Wizz Air, Samsung, Lidl, Coca-Cola Zero Sugar, Maybelline, Banca Transilvania |
| `people.csv` | 5 | Bogdan Păun (regie), Gosh (imagine), Marcel Botezan și Sebastian Barac (compoziție și producție), Tommy Seres (Wizz Air); toți `UNVERIFIED` |
| `songs.csv`, `content.csv` | 1, 2 | „Wizz Away”: videoclipul oficial și varianta audio |
| `awards.csv` | 2 | Silver MMB și shortlist MMB |
| `kpis.csv` | 2 | Vizualizări YouTube (`UNVERIFIED`: sursa e o pagină de căutare) |
| `competitor_campaigns.csv` | 2 | HiSky (promoții de preț, nu campanii muzicale) |
| `timeline.csv`, `sources.csv`, `gaps.csv` | 3, 8, 8 | Cronologia, sursele verificate și ce lipsește |

Detalii despre brandurile INNEI:

| Brand | Campanie | Ce se știe |
|---|---|---|
| Samsung | „Bilet doar dus” | noiembrie–decembrie 2024; Bronze la MMB 2026 |
| Lidl | „Plusul care contează” | octombrie 2025, cu McCann |
| Coca-Cola Zero Sugar | INNA Music Cans | cu McCann; anul nu e cunoscut |
| Maybelline | — | adus din graf |
| Banca Transilvania | — | neverificat |

## Corecturi față de ieșirea brută

**Automate** (detalii în `research_run/quality_report.md`; 53 de rânduri eliminate):

- **Gala MMB**, trecută ca eveniment al campaniei, a fost eliminată, împreună cu cei 7 artiști legați de campanie doar prin ea.
- **Ștefan Lucian**, CEO Global Records, fără rol în campanie, a fost eliminat împreună cu relațiile lui.
- **Bani:** cifra de afaceri a Wizz Air a fost eliminată.
- **Încredere retrogradată la `UNVERIFIED`:**
  - vizualizările luate de pe o pagină de căutare;
  - datele din trackerul bookingagentinfo.

**Manuale**, după reverificarea surselor din 2026-12-12:

| Ce era în datele brute | Ce e acum |
|---|---|
| Două premii Silver | Silver doar la Collaboration; la Live Music a fost doar pe shortlist (pagina oficială MMB) |
| NGM Creative și Loops Production, `CONFIRMED` | `UNVERIFIED`: nu apar în creditele MMB, iar comunicatul Wizz Air nu a putut fi citit |
| Regizorul, operatorul și compozitorii, `CONFIRMED` | `UNVERIFIED`, din același motiv |
| INNA „reprezentată de” Global Records | Global Records e labelul ei; reprezentarea e WBT (din graf) |
| Lidl, Coca-Cola, Samsung fără nume de campanie | Numele campaniilor și agențiile, din Revista Biz, Effie și MMB |

## Ce rămâne deschis

Lista completă e în `data/gaps.csv`:

- **Credite:** confirmarea agențiilor și a echipei din comunicatul Wizz Air.
- **Mecanismul campaniei:** cum a funcționat componenta „boarding pass”.
- **Performanță:** vizualizările și interacțiunile reale ale videoclipului.
- **Branduri:** rolul INNEI la Banca Transilvania și anul campaniei Music Cans.
