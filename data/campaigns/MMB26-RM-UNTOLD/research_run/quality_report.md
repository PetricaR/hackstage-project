# Quality report – MMB26-RM-UNTOLD

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:how-are-you-feeling-untold-cum-te-simti-untold`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 4 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 2 |
| `content.csv` | 4 |
| `entities.csv` | 41 |
| `events.csv` | 1 |
| `financials.csv` | 0 |
| `gaps.csv` | 3 |
| `kpis.csv` | 0 |
| `people.csv` | 3 |
| `relationships.csv` | 30 |
| `songs.csv` | 1 |
| `sources.csv` | 7 |
| `talent_brand_history.csv` | 13 |
| `talents.csv` | 4 |
| `timeline.csv` | 4 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:how-are-you-feeling-untold-cum-te-simti-untold` → `campaign:how-are-you-feeling-untold-cum-te-simti-untold` (campaign_key)
- `campaign:MMB26-RM-UNTOLD` → `campaign:how-are-you-feeling-untold-cum-te-simti-untold` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (6)
- entities.csv: brand:avon (https://bookingagentinfo.com/celebrity/irina-rimes/endorseme)
- entities.csv: brand:burn-energy (https://bookingagentinfo.com/celebrity/irina-rimes/endorseme)
- talent_brand_history.csv: talent:irina-rimes (https://bookingagentinfo.com/celebrity/irina-rimes/endorseme)
- talent_brand_history.csv: talent:irina-rimes (https://bookingagentinfo.com/celebrity/irina-rimes/endorseme)
- talents.csv: talent:marius-moga (https://www.viberate.com/artist/marius-moga/)
- songs.csv: song:irina-rimes-in-palme youtube_url removed, not a valid link (https://adia.ro/ecstasy/oxipum)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (5 notes)
- CHECK `agency:the-drop` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `company:aerwear` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `agency:parcfilm` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `talent:lidia-rusu` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:oana-nicolau` PARTICIPATED_IN: not in the official MMB credit line, needs its own source

## Rows excluded (16) – full rows in excluded_rows.csv
- financials.csv: financial item without a value
- kpis.csv: proxy figure from another edition/campaign, not a result of this one
- kpis.csv: proxy figure from another edition/campaign, not a result of this one
- people.csv: person with no role in this campaign
- people.csv: person with no role in this campaign
- accounts.csv: platform ID is not a valid YouTube/Spotify ID (invented or from a tracker)
- accounts.csv: platform ID is not a valid YouTube/Spotify ID (invented or from a tracker)
- accounts.csv: platform ID is not a valid YouTube/Spotify ID (invented or from a tracker)
- talents.csv: talent not part of this campaign (context only)
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: Global Records is the label, not the management agency
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (12)
- account instagram:irinarimes for talent:irina-rimes (+followers)
- account tiktok:irinarimes for talent:irina-rimes
- account youtube:irinarimesofficial for talent:irina-rimes
- talent:irina-rimes REPRESENTED_BY agency:wbt
- talent:irina-rimes WORKED_WITH brand:banca-transilvania
- talent:irina-rimes WORKED_WITH brand:lidl
- talent:irina-rimes WORKED_WITH brand:iqos
- talent:irina-rimes WORKED_WITH brand:daar-lab-created-diamonds
- talent:irina-rimes WORKED_WITH brand:tuborg
- talent:irina-rimes WORKED_WITH brand:emag
- talent:irina-rimes WORKED_WITH brand:lego
- account instagram:iammariusmoga for talent:marius-moga (+followers)

## Entities added for referenced IDs
- agency:wbt (from graph)
- brand:banca-transilvania (from graph)
- brand:daar-lab-created-diamonds (from graph)
- brand:emag (from graph)
- brand:iqos (from graph)
- brand:lego (from graph)
- brand:lidl (from graph)
- brand:tuborg (from graph)
- group:carlsberg-group (from graph)
- group:philip-morris-international (from graph)
- group:schwarz-group (from graph)
- group:the-coca-cola-company (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
