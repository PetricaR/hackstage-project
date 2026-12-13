# Quality report – WBT-LIDL-MANIFESTO

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:WBT-LIDL-MANIFESTO`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 6 |
| `awards.csv` | 0 |
| `competitor_campaigns.csv` | 0 |
| `content.csv` | 1 |
| `entities.csv` | 36 |
| `events.csv` | 0 |
| `financials.csv` | 1 |
| `gaps.csv` | 4 |
| `kpis.csv` | 0 |
| `people.csv` | 1 |
| `relationships.csv` | 20 |
| `songs.csv` | 3 |
| `sources.csv` | 8 |
| `talent_brand_history.csv` | 14 |
| `talents.csv` | 4 |
| `timeline.csv` | 3 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:lidl-manifesto` → `campaign:in-familie-facem-mereu-loc-lidl-song-3-inimi` (name/alias match)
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

## Rows excluded (28) – full rows in excluded_rows.csv
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- accounts.csv: platform ID is not a valid YouTube/Spotify ID (invented or from a tracker)
- accounts.csv: platform ID is not a valid YouTube/Spotify ID (invented or from a tracker)
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- awards.csv: award not linked to this campaign or its brand/talents
- awards.csv: award not linked to this campaign or its brand/talents
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (16)
- account instagram:alinaeremia for talent:alina-eremia (+followers)
- talent:alina-eremia REPRESENTED_BY agency:wbt
- talent:alina-eremia SIGNED_TO company:global-records
- talent:alina-eremia WORKED_WITH brand:dyson
- account instagram:irinarimes for talent:irina-rimes (+followers)
- account tiktok:irinarimes for talent:irina-rimes
- account youtube:irinarimesofficial for talent:irina-rimes
- talent:irina-rimes REPRESENTED_BY agency:wbt
- talent:irina-rimes WORKED_WITH brand:banca-transilvania
- talent:irina-rimes WORKED_WITH brand:lidl
- talent:irina-rimes WORKED_WITH brand:burn-energy
- talent:irina-rimes WORKED_WITH brand:daar-lab-created-diamonds
- talent:irina-rimes WORKED_WITH brand:tuborg
- talent:irina-rimes WORKED_WITH brand:emag
- talent:irina-rimes WORKED_WITH brand:lego
- talent:irina-rimes WORKED_WITH brand:daar

## Entities added for referenced IDs
- brand:banca-transilvania (from graph)
- brand:burn-energy (from graph)
- brand:daar (from graph)
- brand:daar-lab-created-diamonds (from graph)
- brand:dyson (from graph)
- brand:emag (from graph)
- brand:lego (from graph)
- brand:tuborg (from graph)
- group:carlsberg-group (from graph)
- group:l-oreal (from graph)
- group:monster-beverage (from graph)
- group:pepsico (from graph)
- group:philip-morris-international (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
