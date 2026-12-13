# Quality report – WBT-IRINA-AVON

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:irina-rimes-x-avon-brand-ambassador`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 4 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 5 |
| `entities.csv` | 62 |
| `events.csv` | 2 |
| `financials.csv` | 0 |
| `gaps.csv` | 5 |
| `kpis.csv` | 7 |
| `people.csv` | 16 |
| `relationships.csv` | 29 |
| `songs.csv` | 2 |
| `sources.csv` | 10 |
| `talent_brand_history.csv` | 16 |
| `talents.csv` | 4 |
| `timeline.csv` | 6 |

## CSV repairs
- none

## IDs mapped to the existing graph (4)
- `campaign:irina-rimes-x-avon-brand-ambassador` → `campaign:irina-rimes-x-avon-brand-ambassador` (campaign_key)
- `campaign:WBT-IRINA-AVON` → `campaign:irina-rimes-x-avon-brand-ambassador` (campaign_key)
- `company:avon-cosmetics-romania` → `company:avon-romania` (name/alias match)
- `agency:forward` → `agency:forward-agency` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (3)
- entities.csv: talent:irina-rimes (https://chartmetric.com/artist/93483)
- talents.csv: talent:irina-rimes (https://chartmetric.com/artist/93483)
- songs.csv: song:irina-rimes-easy spotify_url removed, not a valid link (https://www.shazam.com/id-id/song/1789368359/easy)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (4 notes)
- `content:yt-dulce-amara`: date 2024-07-09 → 2024-07-12
- `content:yt-easy-collab`: date 2025-02-01 → 2025-02-03
- `content:yt-color-up-summer-promo`: date 2024-07-01 → 2024-07-09
- `content:yt-avon-summer-look`: date 2024-07-01 → 2024-07-12

## Rows excluded (20) – full rows in excluded_rows.csv
- financials.csv: financial item without a value
- accounts.csv: platform ID is not a valid YouTube/Spotify ID (invented or from a tracker)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- kpis.csv: view count replaced by the one read from the video page
- awards.csv: award not linked to this campaign or its brand/talents
- awards.csv: award not linked to this campaign or its brand/talents
- awards.csv: award not linked to this campaign or its brand/talents
- awards.csv: award not linked to this campaign or its brand/talents
- awards.csv: award not linked to this campaign or its brand/talents
- awards.csv: award not linked to this campaign or its brand/talents
- relationships.csv: Global Records is the label, not the management agency
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (16)
- account instagram:irinarimes for talent:irina-rimes (+followers)
- account youtube:irinarimesofficial for talent:irina-rimes
- account facebook:IrinaRimesOficial for talent:irina-rimes
- account tiktok:irinarimes for talent:irina-rimes
- talent:irina-rimes WORKED_WITH brand:banca-transilvania
- talent:irina-rimes WORKED_WITH brand:tuborg
- talent:irina-rimes WORKED_WITH brand:emag
- talent:irina-rimes WORKED_WITH brand:daar
- talent:irina-rimes WORKED_WITH brand:lego
- talent:irina-rimes WORKED_WITH brand:iqos
- talent:irina-rimes WORKED_WITH brand:avon
- talent:irina-rimes WORKED_WITH brand:spotify
- talent:irina-rimes WORKED_WITH brand:zalando
- talent:irina-rimes WORKED_WITH brand:moldtelecom
- talent:irina-rimes WORKED_WITH brand:pepsi
- talent:irina-rimes WORKED_WITH brand:garnier

## Entities added for referenced IDs
- brand:banca-transilvania (from graph)
- brand:daar (from graph)
- brand:emag (from graph)
- brand:garnier (from graph)
- brand:iqos (from graph)
- brand:lego (from graph)
- brand:moldtelecom (from graph)
- brand:pepsi (from graph)
- brand:spotify (from graph)
- brand:tuborg (from graph)
- brand:zalando (from graph)
- event:summer-well-2023 (from events.csv)
- group:banca-transilvania-group (from graph)
- group:carlsberg-group (from graph)
- group:daar (from graph)
- group:l-oreal (from graph)
- group:pepsico (from graph)
- group:philip-morris-international (from graph)
- group:spotify (from graph)
- person:alina-chicos (from graph)
- person:alina-jijau (from graph)
- person:anisoara-mina (from people.csv)
- person:claudia-neagoe (from people.csv)
- person:diana-sandru (from people.csv)
- person:iarina-comanescu (from people.csv)
- person:sinziana-focsa (from graph)
- talent:alex-cotoi (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
