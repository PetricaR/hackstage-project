# Quality report – MMB26-WIZZ-AWAY

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:wizz-away-a-summer-anthem-with-a-boarding-pass`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 5 |
| `awards.csv` | 2 |
| `competitor_campaigns.csv` | 2 |
| `content.csv` | 2 |
| `entities.csv` | 31 |
| `events.csv` | 0 |
| `financials.csv` | 0 |
| `gaps.csv` | 3 |
| `kpis.csv` | 2 |
| `people.csv` | 5 |
| `relationships.csv` | 31 |
| `songs.csv` | 1 |
| `sources.csv` | 5 |
| `talent_brand_history.csv` | 8 |
| `talents.csv` | 1 |
| `timeline.csv` | 2 |

## CSV repairs
- awards.csv: award:mmb-2026-silver-live set to SHORTLIST UNKNOWN (official MMB list)

## IDs mapped to the existing graph (3)
- `campaign:wizz-away-a-summer-anthem-with-a-boarding-pass` → `campaign:wizz-away-a-summer-anthem-with-a-boarding-pass` (campaign_key)
- `campaign:MMB26-WIZZ-AWAY` → `campaign:wizz-away-a-summer-anthem-with-a-boarding-pass` (campaign_key)
- `talent:rares` → `talent:rares-maris` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (5)
- events.csv: event:midline-miami-2026 (https://www.tablelist.com/venues/midline-miami/events/7c027c)
- kpis.csv: Official YouTube Video Views (https://music.youtube.com/search?q=Inna+Wizz+Away)
- kpis.csv: YouTube Music Plays (https://music.youtube.com/search?q=Inna+Wizz+Away)
- sources.csv: source:66 (https://music.youtube.com/search?q=Inna+Wizz+Away)
- talent_brand_history.csv: talent:inna (https://bookingagentinfo.com/celebrity/inna/endorsements/)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (2 notes)
- CHECK `agency:ngm-creative` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `company:loops-production` CREDITED_ON: not in the official MMB credit line, needs its own source

## Rows excluded (54) – full rows in excluded_rows.csv
- financials.csv: company turnover/profit, not a campaign financial
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: award show/gala, not a campaign event
- people.csv: person with no role in this campaign
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- awards.csv: duplicate of the same MMB category
- awards.csv: duplicate of the same MMB category
- awards.csv: duplicate of the same MMB category
- awards.csv: duplicate of the same MMB category
- awards.csv: duplicate of the same MMB category
- awards.csv: duplicate of the same MMB category
- relationships.csv: Global Records is the label, not the management agency
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (10)
- account instagram:inna for talent:inna (+followers)
- account youtube:INNA for talent:inna
- account facebook:Inna for talent:inna
- account tiktok:inna for talent:inna
- talent:inna REPRESENTED_BY agency:wbt
- talent:inna WORKED_WITH brand:wizz-air
- talent:inna WORKED_WITH brand:maybelline
- talent:inna WORKED_WITH brand:huawei
- talent:inna WORKED_WITH brand:spotify
- talent:inna WORKED_WITH brand:samsung

## Entities added for referenced IDs
- brand:huawei (from graph)
- brand:maybelline (from graph)
- brand:samsung (from graph)
- brand:spotify (from graph)
- group:l-oreal (from graph)
- group:schwarz-group (from graph)
- group:spotify (from graph)
- group:the-coca-cola-company (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
