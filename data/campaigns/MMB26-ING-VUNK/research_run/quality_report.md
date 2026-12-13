# Quality report – MMB26-ING-VUNK

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:vunk-si-ing-o-prietenie-si-mai-si`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 3 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 4 |
| `content.csv` | 2 |
| `entities.csv` | 33 |
| `events.csv` | 0 |
| `financials.csv` | 1 |
| `gaps.csv` | 5 |
| `kpis.csv` | 2 |
| `people.csv` | 12 |
| `relationships.csv` | 32 |
| `songs.csv` | 1 |
| `sources.csv` | 6 |
| `talent_brand_history.csv` | 1 |
| `talents.csv` | 4 |
| `timeline.csv` | 6 |

## CSV repairs
- none

## IDs mapped to the existing graph (3)
- `campaign:vunk-si-ing-o-prietenie-si-mai-si` → `campaign:vunk-si-ing-o-prietenie-si-mai-si` (campaign_key)
- `campaign:MMB26-ING-VUNK` → `campaign:vunk-si-ing-o-prietenie-si-mai-si` (campaign_key)
- `brand:avon-men` → `brand:avon` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (1)
- relationships.csv: talent:vunk (https://socialblade.com/youtube/handle/trupavunk)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (7 notes)
- CHECK `agency:jam-session-agency` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `company:lucas-art-film` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `company:homemade-studio` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `company:universal-music` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `talent:cornel-ilie` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:gabriel-maga` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:serban-pavlu` PARTICIPATED_IN: not in the official MMB credit line, needs its own source

## Rows excluded (17) – full rows in excluded_rows.csv
- financials.csv: company turnover/profit, not a campaign financial
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: award show/gala, not a campaign event
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- kpis.csv: view count replaced by the one read from the video page
- kpis.csv: view count replaced by the one read from the video page
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (1)
- account youtube:trupavunk for talent:vunk

## Entities added for referenced IDs
- none

## Referenced IDs not found anywhere (need a manual check)
- none
