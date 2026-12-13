# Quality report – MMB26-FANTA-WANTA

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:wanta-fanta`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 4 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 2 |
| `content.csv` | 5 |
| `entities.csv` | 26 |
| `events.csv` | 0 |
| `financials.csv` | 2 |
| `gaps.csv` | 4 |
| `kpis.csv` | 4 |
| `people.csv` | 0 |
| `relationships.csv` | 22 |
| `songs.csv` | 2 |
| `sources.csv` | 9 |
| `talent_brand_history.csv` | 2 |
| `talents.csv` | 1 |
| `timeline.csv` | 7 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:MMB26-FANTA-WANTA` → `campaign:wanta-fanta` (campaign_key)
- `campaign:wanta-fanta` → `campaign:wanta-fanta` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (1)
- songs.csv: song:omule-esti-muritor (https://radiostats.com/track/9plgxnde/omule-esti-muritor?sou)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (2 notes)
- `content:youtube-wanta-wanta-fanta`: date 2025-04-30 → 2025-05-06
- CHECK `agency:mediaposte-hit-mail` CREDITED_ON: not in the official MMB credit line, needs its own source

## Rows excluded (23) – full rows in excluded_rows.csv
- events.csv: award show/gala, not a campaign event
- people.csv: person with no role in this campaign
- people.csv: person with no role in this campaign
- people.csv: person with no role in this campaign
- people.csv: person with no role in this campaign
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- accounts.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- kpis.csv: view count replaced by the one read from the video page
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (7)
- account youtube:MIRA... for talent:mira
- account facebook:OficialMira for talent:mira
- account instagram:mira for talent:mira (+followers)
- account tiktok:mira for talent:mira
- account youtube:mira for talent:mira
- talent:mira REPRESENTED_BY agency:influence-room
- talent:mira REPRESENTED_BY agency:it-girls-media

## Entities added for referenced IDs
- agency:influence-room (from graph)
- agency:it-girls-media (from graph)
- award:mmb-2026-best-use-of-sound (from graph)
- song:wanta-fanta-mira (from graph)
- song:wanta-fanta-wanta (from songs.csv)

## Referenced IDs not found anywhere (need a manual check)
- song:omule-esti-muritor
