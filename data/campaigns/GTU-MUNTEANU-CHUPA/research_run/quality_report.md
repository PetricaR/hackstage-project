# Quality report – GTU-MUNTEANU-CHUPA

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:vlad-and-cristi-munteanu-x-chupa-chups`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 4 |
| `awards.csv` | 0 |
| `competitor_campaigns.csv` | 0 |
| `content.csv` | 1 |
| `entities.csv` | 19 |
| `events.csv` | 0 |
| `financials.csv` | 0 |
| `gaps.csv` | 4 |
| `kpis.csv` | 2 |
| `people.csv` | 2 |
| `relationships.csv` | 21 |
| `songs.csv` | 0 |
| `sources.csv` | 7 |
| `talent_brand_history.csv` | 2 |
| `talents.csv` | 2 |
| `timeline.csv` | 1 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:GTU-MUNTEANU-CHUPA` → `campaign:vlad-and-cristi-munteanu-x-chupa-chups` (campaign_key)
- `campaign:vlad-and-cristi-munteanu-x-chupa-chups` → `campaign:vlad-and-cristi-munteanu-x-chupa-chups` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (9)
- entities.csv: account:youtube:cristimunteanuofficial (https://www.nexlev.io/youtube-stats/@cristimunteanuofficial)
- entities.csv: account:youtube:vladmnt (https://www.nexlev.io/youtube-stats/@vladmnt)
- entities.csv: song:lino-golden-singur-acasa (https://soundcharts.com/en/song/add61d34-0aa3-11e9-89c8-549f)
- relationships.csv: talent:vlad-munteanu (https://www.nexlev.io/youtube-stats/@vladmnt)
- relationships.csv: song:lino-golden-singur-acasa (https://soundcharts.com/en/song/add61d34-0aa3-11e9-89c8-549f)
- songs.csv: song:lino-golden-singur-acasa (https://soundcharts.com/en/song/add61d34-0aa3-11e9-89c8-549f)
- sources.csv: source:12 (https://www.nexlev.io/youtube-stats/@cristimunteanuofficial)
- sources.csv: source:15 (https://www.nexlev.io/youtube-stats/@vladmnt)
- talents.csv: talent:lino-golden (https://soundcharts.com/en/song/add61d34-0aa3-11e9-89c8-549f)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (0 notes)
- none

## Rows excluded (25) – full rows in excluded_rows.csv
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- accounts.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- kpis.csv: view count replaced by the one read from the video page
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- awards.csv: award not linked to this campaign or its brand/talents
- relationships.csv: edge to an account that is not in accounts.csv (replaced by the graph account)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (5)
- account facebook:CristianMunteanuOfficial for talent:cristi-munteanu
- account instagram:mntchris for talent:cristi-munteanu (+followers)
- account tiktok:mntchris for talent:cristi-munteanu
- account youtube:CristiMunteanuofficial for talent:cristi-munteanu
- talent:cristi-munteanu REPRESENTED_BY agency:influence-room

## Entities added for referenced IDs
- agency:influence-room (from graph)

## Referenced IDs not found anywhere (need a manual check)
- song:chupa-chups-jingle
