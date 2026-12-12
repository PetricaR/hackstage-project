# Quality report – MMB26-IQOS-ETU

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:iqos-enjoy-the-unexpected`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 4 |
| `awards.csv` | 3 |
| `competitor_campaigns.csv` | 3 |
| `content.csv` | 0 |
| `entities.csv` | 57 |
| `events.csv` | 5 |
| `financials.csv` | 0 |
| `gaps.csv` | 4 |
| `kpis.csv` | 1 |
| `people.csv` | 14 |
| `relationships.csv` | 39 |
| `songs.csv` | 2 |
| `sources.csv` | 5 |
| `talent_brand_history.csv` | 11 |
| `talents.csv` | 3 |
| `timeline.csv` | 6 |

## CSV repairs
- songs.csv: added missing `evidence_type` column (2 rows had it)

## IDs mapped to the existing graph (4)
- `campaign:MMB26-IQOS-ETU` → `campaign:iqos-enjoy-the-unexpected` (campaign_key)
- `agency:godmother-srl` → `agency:godmother` (name/alias match)
- `agency:wbt-srl` → `agency:wbt` (name/alias match)
- `agency:creative-market-srl` → `agency:creative-market` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (2)
- entities.csv: brand:burn-energy (https://vidiq.com/youtube-stats/channel/@irinarimesofficial/)
- talent_brand_history.csv: talent:irina-rimes (https://vidiq.com/youtube-stats/channel/@irinarimesofficial/)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (4 notes)
- CHECK `agency:the-brunch-affair` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `agency:kristal-groove` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `agency:ironic` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `talent:barna-nemethi` PARTICIPATED_IN: not in the official MMB credit line, needs its own source

## Rows excluded (5) – full rows in excluded_rows.csv
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- content.csv: content item without URL

## Added from the graph (11)
- account instagram:irinarimes for talent:irina-rimes (+followers)
- account tiktok:irinarimes for talent:irina-rimes
- account youtube:irinarimesofficial for talent:irina-rimes
- talent:irina-rimes WORKED_WITH brand:banca-transilvania
- talent:irina-rimes WORKED_WITH brand:lidl
- talent:irina-rimes WORKED_WITH brand:iqos
- talent:irina-rimes WORKED_WITH brand:daar-lab-created-diamonds
- talent:irina-rimes WORKED_WITH brand:tuborg
- talent:irina-rimes WORKED_WITH brand:emag
- talent:irina-rimes WORKED_WITH brand:lego
- account instagram:romantolici for talent:roman-tolici (+followers)

## Entities added for referenced IDs
- award:mmb-2026-shortlist-artist-collab (from awards.csv)
- brand:banca-transilvania (from graph)
- brand:daar-lab-created-diamonds (from graph)
- brand:emag (from graph)
- brand:lego (from graph)
- brand:lidl (from graph)
- brand:tuborg (from graph)
- group:carlsberg-group (from graph)
- group:schwarz-group (from graph)
- person:alexandra-mihalcioiu (from people.csv)
- person:alice-gavril (from people.csv)
- person:anca-moraru (from people.csv)
- person:carmen-mazilu (from people.csv)
- person:cristina-rotaru (from people.csv)
- person:florin-ungureanu (from people.csv)
- person:ilinca-ghisoiu (from people.csv)
- person:ioana-pop (from people.csv)
- person:marius-greaca (from people.csv)
- person:mirela-similea (from people.csv)
- person:ruxandra-seres (from people.csv)

## Referenced IDs not found anywhere (need a manual check)
- agency:mobius-gallery
