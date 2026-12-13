# Quality report – GTU-MICUTZU-CATMOBILE

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:micutzu-x-catmobile`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 6 |
| `awards.csv` | 2 |
| `competitor_campaigns.csv` | 0 |
| `content.csv` | 3 |
| `entities.csv` | 35 |
| `events.csv` | 0 |
| `financials.csv` | 0 |
| `gaps.csv` | 3 |
| `kpis.csv` | 4 |
| `people.csv` | 5 |
| `relationships.csv` | 34 |
| `songs.csv` | 1 |
| `sources.csv` | 8 |
| `talent_brand_history.csv` | 8 |
| `talents.csv` | 5 |
| `timeline.csv` | 7 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:GTU-MICUTZU-CATMOBILE` → `campaign:micutzu-x-catmobile` (campaign_key)
- `campaign:micutzu-x-catmobile` → `campaign:micutzu-x-catmobile` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (2)
- kpis.csv: Spotify Chart Peak ('Tacerea E De Aur' - Vlad Flueraru) (https://kworb.net/spotify/artist/5cbUrKTtbvXas4lUvnqi4n.html)
- sources.csv: 8 (https://www.viberate.com/artist/vlad-flueraru/)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (1 notes)
- `content:yt-catmobile-nu-avem-infrastructura`: date 2022-11-11 → 2022-11-10

## Rows excluded (21) – full rows in excluded_rows.csv
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- accounts.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- kpis.csv: view count replaced by the one read from the video page
- awards.csv: award not linked to this campaign or its brand/talents
- awards.csv: award not linked to this campaign or its brand/talents
- awards.csv: award not linked to this campaign or its brand/talents
- awards.csv: award not linked to this campaign or its brand/talents
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (6)
- account instagram:micutzustandup for talent:micutzu (+followers)
- account youtube:MicutzuStandupOfficial for talent:micutzu
- account facebook:micutzu.standup.comedy for talent:micutzu
- account tiktok:micutzumcn for talent:micutzu
- talent:micutzu WORKED_WITH brand:dp-watches
- talent:micutzu WORKED_WITH brand:vola-ro

## Entities added for referenced IDs
- brand:dp-watches (from graph)
- brand:vola-ro (from graph)
- group:interactive-travel-holdings (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
