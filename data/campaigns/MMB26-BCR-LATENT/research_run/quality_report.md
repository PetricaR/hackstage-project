# Quality report – MMB26-BCR-LATENT

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:latent-giving-a-generation-its-own-voice`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 1 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 2 |
| `content.csv` | 2 |
| `entities.csv` | 56 |
| `events.csv` | 1 |
| `financials.csv` | 1 |
| `gaps.csv` | 4 |
| `kpis.csv` | 4 |
| `people.csv` | 17 |
| `relationships.csv` | 28 |
| `songs.csv` | 2 |
| `sources.csv` | 6 |
| `talent_brand_history.csv` | 3 |
| `talents.csv` | 1 |
| `timeline.csv` | 6 |

## CSV repairs
- none

## IDs mapped to the existing graph (3)
- `campaign:latent-giving-a-generation-its-own-voice` → `campaign:latent-giving-a-generation-its-own-voice` (campaign_key)
- `campaign:MMB26-BCR-LATENT` → `campaign:latent-giving-a-generation-its-own-voice` (campaign_key)
- `company:multimedia-est` → `company:multi-media-est` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (0)
- none

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (0 notes)
- none

## Rows excluded (45) – full rows in excluded_rows.csv
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- accounts.csv: platform ID is not a valid YouTube/Spotify ID (invented or from a tracker)
- relationships.csv: edge to an account with an invalid platform ID
- relationships.csv: relationship belongs to another campaign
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
- talent_brand_history.csv: talent not part of this campaign (context only)
- kpis.csv: view count replaced by the one read from the video page
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- awards.csv: MMB award of another campaign (not in the official list for this one)
- awards.csv: award not linked to this campaign or its brand/talents
- awards.csv: award not linked to this campaign or its brand/talents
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

## Added from the graph (2)
- account youtube:Cojo10KYU for talent:cojo
- talent:cojo SIGNED_TO company:10kyu-studios

## Entities added for referenced IDs
- none

## Referenced IDs not found anywhere (need a manual check)
- none
