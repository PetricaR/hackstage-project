# Quality report – DROP24-GETHOMESAFE

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:gethomesafe-ro`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 4 |
| `awards.csv` | 0 |
| `competitor_campaigns.csv` | 2 |
| `content.csv` | 3 |
| `entities.csv` | 50 |
| `events.csv` | 0 |
| `financials.csv` | 1 |
| `gaps.csv` | 5 |
| `kpis.csv` | 3 |
| `people.csv` | 20 |
| `relationships.csv` | 45 |
| `songs.csv` | 1 |
| `sources.csv` | 10 |
| `talent_brand_history.csv` | 7 |
| `talents.csv` | 1 |
| `timeline.csv` | 4 |

## CSV repairs
- none

## IDs mapped to the existing graph (3)
- `campaign:DROP24-GETHOMESAFE` → `campaign:gethomesafe-ro` (campaign_key)
- `campaign:gethomesafe-ro` → `campaign:gethomesafe-ro` (campaign_key)
- `talent:rares` → `talent:rares-maris` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (3)
- entities.csv: festival:untold (https://events.musicofourdesire.com/artist/erika-isac)
- events.csv: festival:untold (https://events.musicofourdesire.com/artist/erika-isac)
- relationships.csv: talent:erika-isac (https://events.musicofourdesire.com/artist/erika-isac)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (1 notes)
- CHECK `content:yt-erika-isac-macarena-lyrics`: uploaded by "Muzivers", not a channel of this campaign's brand, talents or label

## Rows excluded (32) – full rows in excluded_rows.csv
- financials.csv: company turnover/profit, not a campaign financial
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- awards.csv: award not linked to this campaign or its brand/talents
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (7)
- account instagram:erikaaaisac for talent:erika-isac (+followers)
- account youtube:erikaisacmusic for talent:erika-isac
- account tiktok:erikaisac for talent:erika-isac
- talent:erika-isac WORKED_WITH brand:nike
- talent:erika-isac WORKED_WITH brand:hbo
- talent:erika-isac WORKED_WITH brand:banca-transilvania
- talent:erika-isac WORKED_WITH brand:emag

## Entities added for referenced IDs
- brand:banca-transilvania (from graph)
- brand:emag (from graph)
- brand:hbo (from graph)
- brand:nike (from graph)
- group:banca-transilvania-group (from graph)
- group:warner-bros-discovery (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
