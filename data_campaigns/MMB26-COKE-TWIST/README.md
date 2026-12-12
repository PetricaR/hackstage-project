# When one twist isn't enough (MMB26-COKE-TWIST): date pentru graful de talente

Campanie de lansare pentru Coca-Cola cu gust de Lămâie și Coca-Cola cu gust de Lămâie Verde, cu ideea creativă „Când un twist nu e de ajuns”. A fost anunțată pe 17 aprilie 2024; data de final nu e publicată.

Agențiile:
- VML Romania (creație);
- EssenceMediaCom și WPP Media (media);
- Ogilvy (social media).

**Rareș** e creditat doar la premiul MMB 2026 (Gold, Best Artist × Brand Collaboration). Nu apare nici în materialele de lansare din 2024, nici în creditele Internetics 2024, deci nu se știe când a intrat în campanie.

Alte rezultate:
- nominalizare la Internetics 2024, categoria FMCG – Drinks;
- finalist la Effie 2025 (neverificat).

## Structura

```
MMB26-COKE-TWIST/
├── data/                      ← datele finale, pentru încărcarea în graf
├── report/
│   ├── report.md              ← raportul narativ al agentului (necorectat)
│   └── images/ecosystem_diagram.png   ← ATENȚIE: inexact (vezi mai jos)
└── research_run/
    ├── raw_tables/            ← tabelele brute ale agentului (neatinse)
    ├── quality_report.md      ← corecturile automate
    ├── id_mapping.csv, excluded_rows.csv
    ├── curate_data.py         ← reface data/ (post-procesare + corecturi manuale)
    └── prompt.md, thoughts.log, run_meta.json
```

Pentru a reface `data/`: `python data_campaigns/MMB26-COKE-TWIST/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Ce conține |
|---|---:|---|
| `entities.csv` | 40 | Campania, Coca-Cola, Rareș, agențiile, 20 de persoane, premiile |
| `relationships.csv` | 66 | Muchii cu perioadă, sursă și nivel de încredere |
| `people.csv` | 20 | Echipele creditate la Internetics 2024: Coca-Cola (7), VML (9), Ogilvy (1), EssenceMediaCom (3) |
| `talents.csv`, `accounts.csv` | 1, 4 | Rareș: agenția WBT, labelul Global Records; Instagram (151.355 de urmăritori), TikTok, YouTube, Spotify |
| `talent_brand_history.csv` | 4 | Coca-Cola (această campanie și Coca-Cola on Tour), The Coca-Cola Company, McDonald's (2023) |
| `awards.csv` | 3 | MMB 2026 Gold; Internetics 2024 (nominalizare); Effie 2025 (neverificat) |
| `timeline.csv` | 7 | De la lansare la premiul MMB |
| `content.csv` | 1 | Comunicatul de lansare (nu s-a găsit niciun videoclip sau postare) |
| `sources.csv`, `gaps.csv` | 10, 8 | Surse verificate; ce lipsește |

Tabelele `events`, `kpis`, `financials`, `songs` și `competitor_campaigns` sunt goale: nu s-a găsit nimic verificabil.

## Corecturi față de ieșirea brută

**Automate** (detalii în `research_run/quality_report.md` și `excluded_rows.csv`, 64 de rânduri eliminate, fiecare cu motivul):

- **Relații din alte campanii** (cine a participat la Coca-Cola on Tour): eliminate.
- **Talente doar de context:** 6 talente (Selly, Erika Isac, IDK, Delia, INNA, Irina Rimes) și istoricul lor de branduri, eliminate.
- **Piese:** 9 piese din catalogul lui Rareș, fără legătură cu campania, eliminate.
- **Rânduri care nu țin de campanie:**
  - pagina canalului de YouTube, trecută ca „conținut”;
  - vizualizările altei piese, trecute ca rezultat;
  - premiul One True Singer, trecut ca bani ai campaniei;
  - gala MMB, trecută ca eveniment al campaniei.
- **Entități fără legătură:** brandurile și agențiile din alte campanii (Tuborg, IQOS, Avon, Wizz Air, McCann, Godmother, MRM), eliminate.

**Manuale**, după reverificarea surselor din 2026-12-12:

| Ce era în datele brute | Ce e acum |
|---|---|
| Lansare pe 18.04.2024 | 17.04.2024, data comunicatului Coca-Cola; pe 18 a apărut articolul din presă |
| Rareș „față a campaniei” din aprilie 2024 | `featured_artist`, cu început necunoscut și final 2026; e creditat doar la MMB 2026 |
| Rareș „reprezentat de” Global Records | Global Records e labelul lui; agenția e WBT (din graf) |
| Contul de Spotify fără URL | ID confirmat de pe pagina labelului: `6Lovpq3UamSOdAbcQAqbz9` |
| Effie 2025 finalist, `CONFIRMED` | `UNVERIFIED`: PDF-ul cu finaliștii nu se poate citi |
| „Pepsi Campaign 2024” (vag) | Eliminat; mutat în `gaps.csv` |
| Cronologie cu campania McDonald's | Doar evenimentele acestei campanii |

**Imaginea `ecosystem_diagram.png`** a fost generată de agent și e inexactă. Îi arată pe Selly, pe Erika Isac și agenția McCann ca parte din campanie; în realitate aparțin de Coca-Cola on Tour. Nu o folosi ca sursă.

## Ce rămâne deschis

Lista completă e în `data/gaps.csv`:
- când s-a alăturat Rareș campaniei;
- conținutul campaniei (videoclipuri, postări);
- statutul de finalist Effie 2025;
- campaniile concurente din aceeași perioadă;
- data de final a campaniei.
