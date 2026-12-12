# IQOS Enjoy the Unexpected (MMB26-IQOS-ETU): date pentru graful de talente

Campania IQOS („Forever Curious – Enjoy the Unexpected”) a rulat în 2025, nu în 2026; premiul MMB a venit în noiembrie 2026. Agenția a fost Godmother, iar clientul Philip Morris Trading.

| Când (2025) | Ce |
|---|---|
| 6 iunie | Lansare la Romaero Băneasa, peste 3.000 de invitați |
| 13 iunie | Concert unplugged la deschiderea TIFF, Cluj; expoziția „Night Song” la Muzeul de Artă, până pe 21 iunie |
| 21 iunie | Flight Festival Timișoara: concert și meet & greet |
| 15–16 august | Fratelli Mamaia, peste 3.000 de participanți; premierele „Vara asta” și „Day Song” |

Rezultat: 2 piese originale ale Irinei Rimes, 2 lucrări de Roman Tolici, un film de campanie și 10 concerte și evenimente.

## Structura

```
MMB26-IQOS-ETU/
├── data/                      ← datele finale, curate, pentru încărcarea în graf
├── report/
│   ├── report.md              ← raportul narativ al agentului (necorectat)
│   └── images/campaign_timeline.png
└── research_run/
    ├── raw_tables/            ← tabelele brute ale agentului (neatinse)
    ├── quality_report.md      ← ce a corectat automat post-procesarea
    ├── id_mapping.csv         ← ID-uri ale agentului → ID-uri din graf
    ├── excluded_rows.csv      ← rânduri eliminate, cu motivul
    ├── curate_data.py         ← reface data/ (post-procesare + corecturi manuale)
    ├── prompt.md, thoughts.log, run_meta.json
```

Pentru a reface `data/`: `python data_campaigns/MMB26-IQOS-ETU/research_run/curate_data.py`

## Ce conține `data/`

| Tabel | Rânduri | Ce conține |
|---|---:|---|
| `entities.csv` | 85 | Noduri: 5 talente, branduri, agenții, Philip Morris, 38 de persoane, evenimente, premii |
| `relationships.csv` | 124 | Muchii cu perioadă, sursă și nivel de încredere |
| `talents.csv` | 5 | Irina Rimes, Roman Tolici, Emil Vergazov, Andrei Comaroni, Cristian Comaroni |
| `accounts.csv` | 4 | Irina Rimes (Instagram cu 986.599 de urmăritori, TikTok, YouTube) și Roman Tolici (Instagram) |
| `talent_brand_history.csv` | 13 | Celelalte branduri ale Irinei Rimes |
| `people.csv` | 38 | Echipele creditate de la Godmother (19) și Philip Morris (17), plus regizorii IRONIC și Hypno |
| `events.csv` | 5 | Evenimentele campaniei, cu date și locuri |
| `content.csv` | 3 | Filmul campaniei și cele două lucrări de artă |
| `songs.csv` | 2 | „Cât face un zâmbet” și „Vara asta” |
| `awards.csv` | 4 | MMB 2026: Gold și shortlist; shortlist BEA World 2025; premiul special „Best Artist” pentru Irina Rimes |
| `kpis.csv`, `timeline.csv`, `competitor_campaigns.csv`, `sources.csv`, `gaps.csv` | | Rezultate, cronologie, campanii glo și Ploom, surse, goluri |

Celelalte branduri ale Irinei Rimes sunt:
- DAAR (ambasadoare din mai 2025);
- Avon („Color-Up Your Summer Look”, Silver MMB 2026);
- Tuborg („Setting the Tone”, Bronze);
- Regina Maria („How are you feeling, UNTOLD?”, Bronze);
- Spotify EQUAL, Lidl, Banca Transilvania, eMAG, LEGO;
- Burn (marcat `UNVERIFIED`).

ID-urile sunt cele din graf, de exemplu `campaign:iqos-enjoy-the-unexpected`, `agency:godmother`, `agency:wbt`. Nivelurile de încredere funcționează la fel ca la Coca-Cola on Tour.

## Corecturi față de ieșirea brută

**Automate** (`services/kg_postprocess.py`, detalii în `research_run/quality_report.md`):

- ID-urile `agency:godmother-srl`, `agency:wbt-srl`, `agency:creative-market-srl` și `campaign:MMB26-IQOS-ETU` au fost aliniate la ID-urile din graf.
- În `songs.csv` lipsea antetul unei coloane; a fost adăugat.
- 4 rânduri cu cifra de afaceri și profitul Philip Morris și Godmother au fost eliminate: nu sunt bani ai campaniei.
- O postare fără URL a fost eliminată.
- Datele despre Burn, care veneau din trackerul vidIQ, au fost retrogradate la `UNVERIFIED`.
- Din graf au fost aduse conturile verificate, urmăritorii de pe Instagram și 7 branduri.

**Manuale**, după reverificarea surselor primare din 2026-12-12:

| Ce era în datele brute | Ce e acum |
|---|---|
| Barna Nemethi, regizorul filmului | Eliminat: sursele îl creditează doar pe „IRONIC” (pseudonim) |
| IRONIC, casă de producție | IRONIC este regizorul, înregistrat ca persoană |
| Link YouTube pentru „Vara asta” | Era un alt videoclip („ZU e starea naturală”); a fost eliminat |
| „Night Song” și „Day Song” ca piese | Sunt lucrări de artă ale lui Roman Tolici, mutate în `content.csv` |
| Creative Market, „retail și logistică” | Rolul nu e menționat nicăieri; descrierea speculativă a fost eliminată |
| Codul fiscal al WBT (52883850) | Neverificat; mutat în `gaps.csv` |
| Ștefan Lucian (CEO Global Records) | Eliminat: sursa era un articol despre un hackathon, fără legătură cu campania |
| Echipa Godmother incompletă (11 persoane), fără Philip Morris | Echipele complete creditate: 19 de la Godmother și 17 de la Philip Morris |

**Adăugate:**
- Emil Vergazov (percuție, Mamaia) și frații Comaroni (chitară, TIFF);
- regizorul videoclipului „Vara asta”, Bogdan Moldoveanu (Hypno);
- Mobius Gallery, galeria lui Roman Tolici;
- grupul 27Names, din care face parte Godmother;
- filmul campaniei;
- shortlistul BEA World 2025;
- celelalte premii MMB 2026 ale Irinei Rimes.

## Ce rămâne deschis

Lista completă e în `data/gaps.csv`:
- onorariile și exclusivitatea (din contractele interne);
- data de final a campaniei;
- rolul Creative Market;
- identitatea regizorului IRONIC;
- metricile filmului și ale postărilor;
- legătura expoziției DIPLOMA cu campania.
