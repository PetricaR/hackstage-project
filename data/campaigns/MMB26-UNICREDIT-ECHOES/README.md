# ECHOES – a drum & bass writing camp (MMB26-UNICREDIT-ECHOES): date pentru graful de talente

Taberele de compoziție drum & bass ale Quite Lucky, finanțate de UniCredit Bank („Amplified by UniCredit Bank”): I Viscri (octombrie 2024, cu invitați Hospital Records și un EP de 6 piese în octombrie 2025), II Cobor (documentar în iunie 2026), III Breb (11–18 septembrie 2026).

La MMB 2026 a luat **Bronze** la Best Support for Emerging Talent.

## Structura

```
MMB26-UNICREDIT-ECHOES/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, youtube_check.json, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/MMB26-UNICREDIT-ECHOES/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 64 | Entități |
| `relationships.csv` | 58 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 24 | Talente din campanie |
| `people.csv` | 11 | Oameni (roluri profesionale) |
| `accounts.csv` | 2 | Conturi sociale |
| `content.csv` | 5 | Postări și videoclipuri |
| `songs.csv` | 8 | Piese |
| `events.csv` | 3 | Evenimente |
| `kpis.csv` | 6 | Indicatori |
| `awards.csv` | 1 | Premii și nominalizări |
| `timeline.csv` | 8 | Cronologie |
| `sources.csv` | 10 | Surse |
| `gaps.csv` | 3 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-13)

| În datele brute | Acum |
|---|---|
| BCR, George Circles și Electric Castle | Eliminate: altă bancă, nu ține de campanie |
| Documentarul The North Quarter (2023) | Eliminat: nu are legătură |
| Participanții de la Cobor lipseau | 13 artiști din documentarul Chapter II, plus Overskin (agenție) și regizorul Dan Silvan |
| Țări ghicite după limbă | Păstrate doar unde sursa le spune |
| Anca Ungureanu (UniCredit) | Eliminată: nicio legătură cu Echoes |
| Un rând gol în conturi | Eliminat; adăugate canalele YouTube Hospital Records și Quite Lucky |
| „Uniredit Bank” în lista MMB | Păstrat doar ca text citat, nu ca alias |
| Echipa documentarului Chapter I lipsea | 10 persoane din credite (regie, imagine, Hospital Records) |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările YouTube sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Datele taberei de la Cobor.
- Cât a investit UniCredit.
- Quite Lucky e în graf ca talent, deși e brand de evenimente / label al Overskin.

Lista completă: `data/gaps.csv`.
