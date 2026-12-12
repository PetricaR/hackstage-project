# Coca-Cola on Tour (MMB26-COKE-TOUR): date pentru graful de talente

Campanie Coca-Cola din vara lui 2026 (4 mai – 15 iulie), în România: coduri pe ambalaj, premii la festivaluri, autobuz de turneu și activări la Beach, Please! și NIBIRU. Talente: Selly, Erika Isac, Rareș, IDK.

## Structura

```
MMB26-COKE-TOUR/
├── data/                      ← datele finale, curate, pentru încărcarea în graf
├── report/
│   ├── report.md              ← raportul narativ al agentului (v2, necorectat)
│   └── images/campaign_timeline.png
└── research_run/              ← cum au fost produse datele
    ├── prompt.md              ← promptul trimis agentului Deep Research
    ├── thoughts.log           ← pașii de raționament ai agentului
    ├── run_meta.json          ← ID-ul interacțiunii, durata, statusul
    └── curate_data.py         ← scriptul care generează data/
```

Ieșirea brută a agentului, înainte de curățare, e în `../_archive/MMB26-COKE-TOUR/v2_raw_agent_output/`.

## Ce conține `data/`

**Graful:**

| Fișier | Rânduri | Conținut |
|---|---:|---|
| `entities.csv` | 62 | Toate nodurile: talente, branduri, grupuri, companii, agenții, campanii, evenimente, persoane, premii, piese, piață |
| `relationships.csv` | 80 | Toate muchiile, cu perioadă de valabilitate, sursă, tip de dovadă și nivel de încredere |

**Talente:**

| Fișier | Rânduri | Conținut |
|---|---:|---|
| `talents.csv` | 4 | Profil: nișă, limbă, agenție (WBT), label (Global Records) |
| `accounts.csv` | 12 | Conturi sociale, cu followeri și data observației |
| `talent_brand_history.csv` | 18 | Alte branduri cu care au lucrat talentele, cu perioade și suprapunerea cu campania |

**Campania:**

| Fișier | Rânduri | Conținut |
|---|---:|---|
| `events.csv` | 10 | Festivaluri și activări, cu oraș și date |
| `timeline.csv` | 16 | Cronologia campaniei |
| `content.csv` | 7 | Postări, clipuri și pagini ale campaniei |
| `songs.csv` | 4 | Piesele talentelor (legătura cu campania e neconfirmată) |
| `awards.csv` | 6 | Premii MMB 2026 și nominalizări Webstock |
| `kpis.csv` | 10 | Rezultate publicate |
| `financials.csv` | 10 | Valori confirmate din regulament, plus estimări marcate ca atare |
| `people.csv` | 4 | Persoane, doar cu rolul de business |
| `competitor_campaigns.csv` | 2 | Campanii Pepsi |

**Calitate:**

| Fișier | Rânduri | Conținut |
|---|---:|---|
| `sources.csv` | 27 | Toate sursele, cu data verificării |
| `gaps.csv` | 12 | Ce lipsește, ce întrebare din graf blochează și de unde se poate afla |

**Cum se folosesc:**

- **ID-uri:** sunt ID-urile existente în graf: `campaign:coca-cola-on-tour`, `talent:rares-maris`, `agency:mccann`, `festival:beach-please`. Cheia `MMB26-COKE-TOUR` e în `external_ids` pe nodul campaniei.
- **Încredere:** coloana `confidence` are valorile `CONFIRMED` (sursă primară), `CORROBORATED` (cel puțin 2 surse), `UNVERIFIED` (o singură sursă secundară sau tracker terț) și `ESTIMATED`. La încărcare, faptele `UNVERIFIED` trebuie filtrate sau marcate.
- **Surse interne:** URL-urile care încep cu `internal:` arată spre fișiere din `data/graph_v1/wbt/`.
- **Regenerare:** `python3 research_run/curate_data.py data`

## Cum au fost curățate datele

`data/` pornește de la tabelele v2 și adaugă ce găsise prima rulare (v1), fapte verificate deja în graf și o reverificare a surselor primare (regulamentul oficial, pagina MMB, CokeScan, NIBIRU, Webstock, YouTube) făcută pe 2026-12-12.

| Ce era în v2 | Ce e acum | Sursa |
|---|---|---|
| Handle-uri inventate (`erika-isac`, `rares`) și URL Spotify construit din nume | Handle-uri verificate: `erikaaaisac`, `raresmaris`, `idkxsh`, `selly`, cu followeri Instagram din 2026-12-08 | `data/graph_v1/wbt` |
| UUID pus ca ID Spotify pentru Rareș | Eliminat; adăugat ID-ul canalului YouTube | Graf |
| Selly „reprezentat de Global Records” (dedus din creditul la premiu) | `REPRESENTED_BY agency:wbt` pentru Selly, Erika Isac și Rareș | wbt.ro/portofolio, GTU |
| Syscom Digital ca „agenție digitală” | Administrare promoție (regulament, premii, câștigători); CUI RO25946293 | Regulament |
| Coca-Cola HBC Romania în grupul The Coca-Cola Company | Îmbuteliator separat; CUI RO474152 | Regulament |
| Marele premiu de 80.002,89 lei | 72.062,89 lei cu TVA; 80.002,89 lei cu TVA și impozit | Regulament |
| NIBIRU 16.07–06.09 | Centrul de premii a funcționat 16.07–23.08; festivalul Nibiru Retrograde, 28–30.08 | CokeScan, regulament |
| Juriul MMB legat de campanie | Apare doar în `people.csv`, cu rolul `jury` | — |
| Cifre de la trackere terțe marcate `CONFIRMED` | `UNVERIFIED` | — |
| Selly „ambasador”, Erika Isac și Rareș „performeri” | Selly: `content_creator` (2 postări plătite). Erika Isac și Rareș: `featured_artist` | — |

**Ce s-a adăugat:**

- **Din graf:**
  - parteneriatele lui Selly cu alte 10 branduri în 2026. Cinci se suprapun cu campania: eMAG, Banca Transilvania, Lidl, Mobilfox și Hârtia Elfi;
  - Erika Isac × Nike;
  - conținutul campaniei: postarea Instagram plătită a lui Selly, un clip YouTube „@Coca-Cola #ad” și postarea WBT despre premii.
- **Din reverificare:**
  - Coca-Cola Services SA, care operează platforma;
  - datele și localitățile festivalurilor;
  - structura celor 201 premii;
  - premiul special MMB „Best Brand” (dat brandului, nu campaniei);
  - campania înrudită *When one twist isn't enough* (Rareș × The Coca-Cola Company, VML Romania);
  - Pepsi a câștigat Gold la Webstock în categoria în care Coca-Cola on Tour a fost nominalizată.
- **Din v1:**
  - nominalizările Webstock;
  - centrul de premii NIBIRU și punctul de premii de pe terasa restaurantului;
  - faza promoțională de pe 29.05;
  - instalația de 15 m;
  - Selly Media Network;
  - estimările financiare, marcate ca estimări fără sursă.

**Ce rămâne deschis** (lista completă e în `gaps.csv`):

- onorariile și exclusivitatea (din contractele interne);
- metricile pe postări (din API-urile platformelor);
- agenția care îl reprezintă pe IDK;
- piesele folosite efectiv în campanie;
- data concertului IDK;
- legătura lui Selly cu NIBIRU și Beach, Please! (posibil conflict de interese; încă nemodelată în graf).
