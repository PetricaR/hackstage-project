# Buzz House, prima ediție (vara 2022) (GR22-BUZZHOUSE-S1): date pentru graful de talente

Șase creatori TikTok (Vlad Neamțu, Denis Matroș, Jasmine Saraj, Alexa's Story, Cezara Cristescu, Claudisky) au locuit între 18 și 31 iulie 2022 într-o vilă la Snagov, echipată cu produse Samsung SmartThings. Au avut invitați artiști, imnul „BIFA” și episoade zilnice. Proiect Global Records / Global Talent United (azi WBT), cu 11 parteneri.

Nu are premii înregistrate.

## Structura

```
GR22-BUZZHOUSE-S1/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, youtube_check.json, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/GR22-BUZZHOUSE-S1/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 100 | Entități |
| `relationships.csv` | 124 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 18 | Talente din campanie |
| `people.csv` | 3 | Oameni (roluri profesionale) |
| `accounts.csv` | 55 | Conturi sociale |
| `content.csv` | 2 | Postări și videoclipuri |
| `songs.csv` | 1 | Piese |
| `events.csv` | 1 | Evenimente |
| `kpis.csv` | 5 | Indicatori |
| `financials.csv` | 1 | Bani |
| `talent_brand_history.csv` | 51 | Alte parteneriate ale talentelor |
| `timeline.csv` | 6 | Cronologie |
| `sources.csv` | 6 | Surse |
| `gaps.csv` | 4 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-13)

| În datele brute | Acum |
|---|---|
| `agency:global-talent-united` | `agency:wbt` (numele vechi al aceleiași agenții); regula e acum automată |
| Piesa „Buzz Buzz” (Adi Istrate) | Eliminată: e din ediția 2023 |
| Regizorul Florin Babei | Eliminat: e regizorul filmului din 2025 |
| Matei Dima ca persoană separată | Eliminat: e BRomania |
| Alexandra Constantin (Lay's) | Înlocuită cu Laurențiu Ion, Head of Digital & Media PepsiCo, citat în articolul despre Buzz House |
| Reprezentări din surse fără legătură (INNA, Antonia, BRomania, Cezara) | Eliminate; rămân cele din roster-ul WBT |
| Premiul de 5.000 EUR din titlul unui playlist | Eliminat |
| Invitații | Lista din presă și episodul 5 (plus Larisa Iordache și Jorge) |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările YouTube sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Ce au livrat ceilalți nouă parteneri (doar listați).
- Vizualizările episoadelor.

Lista completă: `data/gaps.csv`.
