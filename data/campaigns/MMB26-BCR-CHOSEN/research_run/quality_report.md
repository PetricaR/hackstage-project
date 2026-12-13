# Quality report – MMB26-BCR-CHOSEN

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:chosen-to-be-believed`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 6 |
| `awards.csv` | 3 |
| `competitor_campaigns.csv` | 2 |
| `content.csv` | 2 |
| `entities.csv` | 35 |
| `events.csv` | 1 |
| `financials.csv` | 0 |
| `gaps.csv` | 3 |
| `kpis.csv` | 4 |
| `people.csv` | 7 |
| `relationships.csv` | 51 |
| `songs.csv` | 2 |
| `sources.csv` | 9 |
| `talent_brand_history.csv` | 3 |
| `talents.csv` | 2 |
| `timeline.csv` | 4 |

## CSV repairs
- none

## IDs mapped to the existing graph (6)
- `campaign:chosen-to-be-believed` → `campaign:chosen-to-be-believed` (campaign_key)
- `campaign:MMB26-BCR-CHOSEN` → `campaign:chosen-to-be-believed` (campaign_key)
- `agency:wavemaker-romania` → `agency:wavemaker` (name/alias match)
- `company:multimedia-est` → `company:multi-media-est` (name/alias match)
- `brand:ing-bank-romania` → `brand:ing` (name/alias match)
- `company:ironic-distors` → `unclear:ironic-distors` (existing unclear: node)

## Confidence downgraded to UNVERIFIED (third-party trackers) (2)
- sources.csv: 129 (https://soundcharts.com/es/artist/31ce02ea-bd64-11ea-bf2c-54)
- songs.csv: song:tudor-chirila-cojo-generatii spotify_url removed, not a valid link (https://play.anghami.com/song/1270477289)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (8 notes)
- `content:youtube-generatii-news`: date 2025-12-17 → 2020-06-29
- CHECK `content:youtube-generatii-news`: "COJO - BEGANUDOARME (Official Audio)" is from 2020-06-29, far from the date given; probably another video
- CHECK `agency:wavemaker` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `company:multi-media-est` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `company:universal-music` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `unclear:ironic-distors` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `company:cult-market-research` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `talent:cojo` PARTICIPATED_IN: not in the official MMB credit line, needs its own source

## Rows excluded (10) – full rows in excluded_rows.csv
- events.csv: event not part of this campaign (e.g. award gala)
- accounts.csv: platform ID is not a valid YouTube/Spotify ID (invented or from a tracker)
- awards.csv: MMB award of another campaign (not in the official list for this one)
- awards.csv: MMB award of another campaign (not in the official list for this one)
- relationships.csv: award edge without a row in awards.csv
- relationships.csv: award edge without a row in awards.csv
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (7)
- account youtube:Cojo10KYU for talent:cojo
- talent:cojo SIGNED_TO company:10kyu-studios
- talent:cojo REPRESENTED_BY company:10kyu-studios
- talent:cojo WORKED_WITH brand:bcr
- account youtube:TudorChirilaOnline for talent:tudor-chirila
- account tiktok:tudorchirilauoficial for talent:tudor-chirila
- talent:tudor-chirila WORKED_WITH brand:bcr

## Entities added for referenced IDs
- company:10kyu-studios (from graph)
- market:ro (standard market)

## Referenced IDs not found anywhere (need a manual check)
- none
