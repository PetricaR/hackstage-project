# Quality report – MMB26-SAMSUNG-BILET

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:bilet-doar-dus-a-christmas-song-for-everyone-far-from-home`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 4 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 5 |
| `entities.csv` | 33 |
| `events.csv` | 0 |
| `financials.csv` | 0 |
| `gaps.csv` | 3 |
| `kpis.csv` | 1 |
| `people.csv` | 6 |
| `relationships.csv` | 23 |
| `songs.csv` | 1 |
| `sources.csv` | 12 |
| `talent_brand_history.csv` | 9 |
| `talents.csv` | 1 |
| `timeline.csv` | 4 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:bilet-doar-dus-a-christmas-song-for-everyone-far-from-home` → `campaign:bilet-doar-dus-a-christmas-song-for-everyone-far-from-home` (campaign_key)
- `campaign:MMB26-SAMSUNG-BILET` → `campaign:bilet-doar-dus-a-christmas-song-for-everyone-far-from-home` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (3)
- kpis.csv: YouTube Views (Original Music Video) (https://kworb.net/youtube/artist/inna.html)
- sources.csv: source:89 (https://creatordb.app/creatorstats/inna/)
- talents.csv: talent:inna (https://en.wikipedia.org/wiki/Inna)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (0 notes)
- none

## Rows excluded (7) – full rows in excluded_rows.csv
- financials.csv: financial item without a value
- events.csv: event not part of this campaign (e.g. award gala)
- songs.csv: song not linked to this campaign (artist catalogue)
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: Global Records is the label, not the management agency
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (5)
- account instagram:inna for talent:inna (+followers)
- account youtube:INNA for talent:inna
- account facebook:Inna for talent:inna
- account tiktok:inna for talent:inna
- talent:inna WORKED_WITH brand:maybelline

## Entities added for referenced IDs
- brand:maybelline (from graph)
- group:l-oreal (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
