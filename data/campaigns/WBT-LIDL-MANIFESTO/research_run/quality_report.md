# Quality report – WBT-LIDL-MANIFESTO

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:lidl-manifesto`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 8 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 0 |
| `content.csv` | 1 |
| `entities.csv` | 43 |
| `events.csv` | 0 |
| `financials.csv` | 1 |
| `gaps.csv` | 4 |
| `kpis.csv` | 1 |
| `people.csv` | 1 |
| `relationships.csv` | 34 |
| `songs.csv` | 3 |
| `sources.csv` | 8 |
| `talent_brand_history.csv` | 20 |
| `talents.csv` | 4 |
| `timeline.csv` | 3 |

## CSV repairs
- none

## IDs mapped to the existing graph (3)
- `campaign:lidl-manifesto` → `campaign:lidl-manifesto` (campaign_key)
- `campaign:WBT-LIDL-MANIFESTO` → `campaign:lidl-manifesto` (campaign_key)
- `brand:l-oreal-paris` → `brand:loreal-paris` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (7)
- entities.csv: talent:irina-rimes (https://chartmetric.com/artist/93483)
- entities.csv: talent:alina-eremia (https://chartmetric.com/artist/493815)
- entities.csv: market:ro (https://www.google.com/search?q=time+in+Romania)
- sources.csv: 102 (https://chartmetric.com/artist/93483)
- sources.csv: 107 (https://chartmetric.com/artist/493815)
- talents.csv: talent:irina-rimes (https://www.viberate.com/artist/irina-rimes/)
- talents.csv: talent:alina-eremia (https://www.viberate.com/artist/alina-eremia/)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (1 notes)
- `content:youtube-lidl-manifesto-q59`: date UNKNOWN → 2024-03-05

## Rows excluded (15) – full rows in excluded_rows.csv
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- accounts.csv: platform ID is not a valid YouTube/Spotify ID (invented or from a tracker)
- accounts.csv: platform ID is not a valid YouTube/Spotify ID (invented or from a tracker)
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- awards.csv: award not linked to this campaign or its brand/talents
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (26)
- account instagram:alinaeremia for talent:alina-eremia (+followers)
- account youtube:UCfuFmKmtny4iQmDK6wREP4w for talent:alina-eremia
- account facebook:OfficialAlinaEremia for talent:alina-eremia
- account tiktok:alinaeremia.official for talent:alina-eremia
- talent:alina-eremia REPRESENTED_BY agency:wbt
- talent:alina-eremia SIGNED_TO company:global-records
- talent:alina-eremia WORKED_WITH brand:dyson
- account instagram:irinarimes for talent:irina-rimes (+followers)
- account youtube:irinarimesofficial for talent:irina-rimes
- account facebook:IrinaRimesOficial for talent:irina-rimes
- account tiktok:irinarimes for talent:irina-rimes
- talent:irina-rimes REPRESENTED_BY agency:wbt
- talent:irina-rimes WORKED_WITH brand:burn-energy
- talent:irina-rimes WORKED_WITH brand:banca-transilvania
- talent:irina-rimes WORKED_WITH brand:daar-lab-created-diamonds
- talent:irina-rimes WORKED_WITH brand:lidl
- talent:irina-rimes WORKED_WITH brand:tuborg
- talent:irina-rimes WORKED_WITH brand:emag
- talent:irina-rimes WORKED_WITH brand:daar
- talent:irina-rimes WORKED_WITH brand:lego
- talent:irina-rimes WORKED_WITH brand:spotify
- talent:irina-rimes WORKED_WITH brand:regina-maria
- talent:irina-rimes WORKED_WITH brand:zalando
- talent:irina-rimes WORKED_WITH brand:moldtelecom
- talent:irina-rimes WORKED_WITH brand:pepsi
- talent:irina-rimes WORKED_WITH brand:garnier

## Entities added for referenced IDs
- brand:banca-transilvania (from graph)
- brand:burn-energy (from graph)
- brand:daar (from graph)
- brand:daar-lab-created-diamonds (from graph)
- brand:dyson (from graph)
- brand:emag (from graph)
- brand:garnier (from graph)
- brand:lego (from graph)
- brand:moldtelecom (from graph)
- brand:regina-maria (from graph)
- brand:tuborg (from graph)
- brand:zalando (from graph)
- group:banca-transilvania-group (from graph)
- group:carlsberg-group (from graph)
- group:daar (from graph)
- group:l-oreal (from graph)
- group:monster-beverage (from graph)
- group:pepsico (from graph)
- group:philip-morris-international (from graph)
- group:spotify (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
