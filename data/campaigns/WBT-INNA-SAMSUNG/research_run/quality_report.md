# Quality report – WBT-INNA-SAMSUNG

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:inna-x-samsung-brand-ambassador`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 8 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 2 |
| `entities.csv` | 39 |
| `events.csv` | 1 |
| `financials.csv` | 0 |
| `gaps.csv` | 3 |
| `kpis.csv` | 6 |
| `people.csv` | 6 |
| `relationships.csv` | 33 |
| `songs.csv` | 1 |
| `sources.csv` | 5 |
| `talent_brand_history.csv` | 10 |
| `talents.csv` | 6 |
| `timeline.csv` | 5 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:WBT-INNA-SAMSUNG` → `campaign:inna-x-samsung-brand-ambassador` (campaign_key)
- `campaign:inna-x-samsung-brand-ambassador` → `campaign:inna-x-samsung-brand-ambassador` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (0)
- none

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (0 notes)
- none

## Rows excluded (8) – full rows in excluded_rows.csv
- events.csv: award show/gala, not a campaign event
- relationships.csv: edge of an excluded person/event/song/content item
- awards.csv: award not linked to this campaign or its brand/talents
- awards.csv: award not linked to this campaign or its brand/talents
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (15)
- account instagram:deliric for talent:deliric
- account youtube:deliricofficial for talent:deliric
- account tiktok:deliric for talent:deliric
- talent:deliric REPRESENTED_BY agency:wbt
- talent:deliric WORKED_WITH brand:philips
- account instagram:inna for talent:inna (+followers)
- account youtube:INNA for talent:inna
- account facebook:Inna for talent:inna
- account tiktok:inna for talent:inna
- talent:inna WORKED_WITH brand:lidl
- talent:inna WORKED_WITH brand:maybelline
- talent:inna WORKED_WITH brand:coca-cola
- talent:inna WORKED_WITH brand:pepsi
- talent:inna WORKED_WITH brand:spotify
- talent:inna WORKED_WITH brand:samsung

## Entities added for referenced IDs
- brand:coca-cola (from graph)
- brand:lidl (from graph)
- brand:maybelline (from graph)
- brand:pepsi (from graph)
- brand:philips (from graph)
- brand:spotify (from graph)
- group:l-oreal (from graph)
- group:pepsico (from graph)
- group:schwarz-group (from graph)
- group:spotify (from graph)
- group:the-coca-cola-company (from graph)
- song:inna-wizz-away (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
