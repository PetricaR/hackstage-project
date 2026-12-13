# Quality report – MMB26-MAGGI-UNTOLD

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:maggi-recovery-booth-the-day-after-soup`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 6 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 3 |
| `entities.csv` | 37 |
| `events.csv` | 2 |
| `financials.csv` | 0 |
| `gaps.csv` | 4 |
| `kpis.csv` | 1 |
| `people.csv` | 0 |
| `relationships.csv` | 30 |
| `songs.csv` | 0 |
| `sources.csv` | 8 |
| `talent_brand_history.csv` | 5 |
| `talents.csv` | 2 |
| `timeline.csv` | 3 |

## CSV repairs
- none

## IDs mapped to the existing graph (5)
- `campaign:maggi-recovery-booth-the-day-after-soup` → `campaign:maggi-recovery-booth-the-day-after-soup` (campaign_key)
- `campaign:MMB26-MAGGI-UNTOLD` → `campaign:maggi-recovery-booth-the-day-after-soup` (campaign_key)
- `group:visa` → `group:visa-inc` (name/alias match)
- `festival:untold-2025` → `event:untold-2025` (name/alias match)
- `festival:untold-2024` → `event:untold-2024` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (1)
- songs.csv: song:christian-thomson-de-deochi spotify_url removed, not a valid link (https://open.spotify.com/artist/4gTk4)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (1 notes)
- CHECK `agency:field-star` CREDITED_ON: not in the official MMB credit line, needs its own source

## Rows excluded (17) – full rows in excluded_rows.csv
- financials.csv: money attached to a talent/person, not to the campaign
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- people.csv: person with no role in this campaign
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (0)
- none

## Entities added for referenced IDs
- none

## Referenced IDs not found anywhere (need a manual check)
- song:christian-thomson-de-deochi
- song:christian-thomson-tu-esti-primavara-mea
- song:christian-thomson-vara-nu-dorm
