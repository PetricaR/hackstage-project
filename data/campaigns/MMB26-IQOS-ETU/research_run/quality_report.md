# Quality report – MMB26-IQOS-ETU

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:iqos-enjoy-the-unexpected`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 5 |
| `awards.csv` | 3 |
| `competitor_campaigns.csv` | 3 |
| `content.csv` | 0 |
| `entities.csv` | 59 |
| `events.csv` | 5 |
| `financials.csv` | 0 |
| `gaps.csv` | 4 |
| `kpis.csv` | 1 |
| `people.csv` | 14 |
| `relationships.csv` | 40 |
| `songs.csv` | 2 |
| `sources.csv` | 5 |
| `talent_brand_history.csv` | 11 |
| `talents.csv` | 3 |
| `timeline.csv` | 6 |

## CSV repairs
- songs.csv: added missing `evidence_type` column (2 rows had it)

## IDs mapped to the existing graph (5)
- `campaign:MMB26-IQOS-ETU` → `campaign:iqos-enjoy-the-unexpected` (campaign_key)
- `company:philip-morris-trading-srl` → `company:philip-morris-trading` (name/alias match)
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

## Added from the graph (12)
- account instagram:irinarimes for talent:irina-rimes (+followers)
- account youtube:irinarimesofficial for talent:irina-rimes
- account facebook:IrinaRimesOficial for talent:irina-rimes
- account tiktok:irinarimes for talent:irina-rimes
- talent:irina-rimes WORKED_WITH brand:banca-transilvania
- talent:irina-rimes WORKED_WITH brand:daar-lab-created-diamonds
- talent:irina-rimes WORKED_WITH brand:lidl
- talent:irina-rimes WORKED_WITH brand:tuborg
- talent:irina-rimes WORKED_WITH brand:emag
- talent:irina-rimes WORKED_WITH brand:lego
- talent:irina-rimes WORKED_WITH brand:iqos
- account instagram:romantolici for talent:roman-tolici (+followers)

## Entities added for referenced IDs
- agency:mobius-gallery (from graph)
- award:mmb-2026-shortlist-artist-collab (from graph)
- brand:banca-transilvania (from graph)
- brand:daar-lab-created-diamonds (from graph)
- brand:emag (from graph)
- brand:lego (from graph)
- brand:lidl (from graph)
- brand:tuborg (from graph)
- group:banca-transilvania-group (from graph)
- group:carlsberg-group (from graph)
- group:daar (from graph)
- group:schwarz-group (from graph)
- person:alexandra-mihalcioiu (from graph)
- person:alice-gavril (from graph)
- person:anca-moraru (from graph)
- person:carmen-mazilu (from graph)
- person:cristina-rotaru (from graph)
- person:florin-ungureanu (from graph)
- person:ilinca-ghisoiu (from graph)
- person:ioana-pop (from graph)
- person:marius-greaca (from graph)
- person:mirela-similea (from graph)
- person:ruxandra-seres (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
