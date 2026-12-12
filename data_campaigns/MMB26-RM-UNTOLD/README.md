# How are you feeling, UNTOLD? (Cum te simți, UNTOLD?) (MMB26-RM-UNTOLD): date pentru graful de talente

Regina Maria a avut la UNTOLD 2024 (8–11 august) un Punct de Prim Ajutor Emoțional, cu ședințe gratuite cu psihoterapeuți. Irina Rimes și Marius Moga au vorbit despre emoții și muzică în videoclipurile campaniei.

La MMB 2026 a luat **Bronze** la Music for Good. Creditul oficial: „Irina Rimes, Marius Moga, Regina Maria, Global Records”.

## Structura

```
MMB26-RM-UNTOLD/
├── data/            ← datele finale, pentru încărcarea în graf
├── report/
│   └── report.md    ← raportul agentului (necorectat)
└── research_run/
    ├── raw_tables/      ← tabelele brute ale agentului (neatinse)
    ├── curate_data.py   ← reface data/
    └── quality_report.md, id_mapping.csv, excluded_rows.csv, prompt.md, run_meta.json
```

Pentru a reface `data/`: `hackenv/bin/python data_campaigns/MMB26-RM-UNTOLD/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 39 | Entități |
| `relationships.csv` | 33 | Relații, cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 2 | Talente din campanie |
| `accounts.csv` | 5 | Conturi sociale |
| `talent_brand_history.csv` | 13 | Alte parteneriate ale talentelor |
| `people.csv` | 4 | Echipe și persoane creditate |
| `content.csv` | 5 | Videoclipuri și postări |
| `events.csv` | 1 | Evenimente |
| `awards.csv` | 1 | Premii și nominalizări |
| `kpis.csv` | 3 | Rezultate și ținte |
| `competitor_campaigns.csv` | 2 | Campanii concurente |
| `timeline.csv` | 5 | Cronologie |
| `sources.csv` | 10 | Surse |
| `gaps.csv` | 4 | Ce lipsește |

## Corecturi manuale (surse reverificate pe 2026-12-12)

| În datele brute | Acum |
|---|---|
| Irina Rimes și Marius Moga, ambasadori | Artiști participanți: sursele nu folosesc cuvântul ambasador |
| Lidia Rusu și Oana Nicolau, talente | Persoane: sunt psihoterapeute |
| Roxana Popa, la Regina Maria | Eliminată: lucrează la UNTOLD |
| Cristiana Vago în echipa campaniei | Eliminată: apare doar la alte campanii, din 2026 |
| Canal YouTube Regina Maria cu ID inventat | Canalul real, cu 5 videoclipuri |
| ID Spotify al lui Marius Moga | Eliminat: era al trupei Morandi |
| KPI din 2023 | Vizualizări din 2024: Moga 202.193, Irina 172.801 și 48.447 |
| „În palme”, piesă folosită în campanie | Eliminată: e doar pomenită într-un interviu |

Corecturile automate sunt în `research_run/quality_report.md`. Vizualizările sunt cele din 12 decembrie 2026.

## Ce rămâne deschis

- Agenția de creație: Punk apare doar în rezultate de căutare (`UNVERIFIED`); The Drop e numit „Partener 2024”.
- Câte ședințe s-au ținut în 2024.
- Marius Moga × HONOR: pagina citată nu îl menționează (`UNVERIFIED`).

Lista completă: `data/gaps.csv`.
