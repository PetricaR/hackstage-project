# Higher Standards (MMB26-VOLA-HIGHER): date pentru graful de talente

Platforma Vola.ro despre standardele scăzute din aviație, creată de RXM Creative, a pornit în iunie 2025 („Nu e ok la spital, nu e ok nici când zbori”). Trupa Dimitri's Bats a cântat pentru ea o piesă doar cu ustensile de bucătărie, filmată de Demduo.

La MMB 2026 a luat **două premii Gold**: Best Use of Sound & Music și Best Support for Emerging Talent. La COMMA 2026 a luat **Bronze**.

## Structura

```
MMB26-VOLA-HIGHER/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, youtube_check.json, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data/campaigns/MMB26-VOLA-HIGHER/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 39 | Entități |
| `relationships.csv` | 27 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 1 | Talente din campanie |
| `accounts.csv` | 3 | Conturi sociale |
| `people.csv` | 25 | Echipe și persoane creditate |
| `songs.csv` | 1 | Piese |
| `content.csv` | 3 | Videoclipuri și postări |
| `awards.csv` | 3 | Premii și nominalizări |
| `kpis.csv` | 6 | Rezultate și ținte |
| `timeline.csv` | 4 | Cronologie |
| `sources.csv` | 7 | Surse |
| `gaps.csv` | 5 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-12)

| În datele brute | Acum |
|---|---|
| Bronze COMMA la Best Influencer Communication | Bronze la Best Creative Communication Campaign (lista oficială) |
| Radu Osaciuc, al doilea talent | Persoană: e solistul trupei și cofondator Demduo; a făcut aranjamentul |
| 3 videoclipuri ale trupei, fără legătură cu Vola | 3 filme Vola, cu 654.147, 449.470 și 350.495 de vizualizări |
| Lansare în august 2025 | Primul film: 25 iunie 2025; în august a început oferta Free Seats for Families |
| Taxa de loc de 10–30 € trecută la bani | Eliminată: e taxa companiilor aeriene, nu o sumă a campaniei |
| Birra Moretti, partener al trupei | Eliminat: pagina citată e despre altă campanie |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Când a avut loc concertul cu ustensile și unde se poate vedea: îl descrie doar pagina Demduo.
- Numele celor peste 12 influenceri.
- Overground ca label și management al trupei: `UNVERIFIED`.
- Cele 28 de milioane de vizualizări și 65.000 de descărcări sunt cifre raportate de agenție.

Lista completă: `data/gaps.csv`.
