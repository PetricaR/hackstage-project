# Quality report – GTU-BRO-ANTONIA-VODAFONE

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:bromania-x-antonia-x-vodafone`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 8 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 2 |
| `content.csv` | 4 |
| `entities.csv` | 43 |
| `events.csv` | 0 |
| `financials.csv` | 0 |
| `gaps.csv` | 4 |
| `kpis.csv` | 5 |
| `people.csv` | 1 |
| `relationships.csv` | 26 |
| `songs.csv` | 0 |
| `sources.csv` | 6 |
| `talent_brand_history.csv` | 16 |
| `talents.csv` | 3 |
| `timeline.csv` | 5 |

## CSV repairs
- none

## IDs mapped to the existing graph (3)
- `campaign:bromania-x-antonia-x-vodafone` → `campaign:bromania-x-antonia-x-vodafone` (campaign_key)
- `campaign:GTU-BRO-ANTONIA-VODAFONE` → `campaign:bromania-x-antonia-x-vodafone` (campaign_key)
- `brand:lipton` → `brand:lipton-ice-tea` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (2)
- entities.csv: account:instagram:antonia (https://hypeauditor.com/instagram/antonia/)
- relationships.csv: talent:antonia (https://hypeauditor.com/instagram/antonia/)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (1 notes)
- CHECK `content:youtube-c4hvkc`: uploaded by "Reclame Grase", not a channel of this campaign's brand, talents or label

## Rows excluded (14) – full rows in excluded_rows.csv
- financials.csv: money attached to a talent/person, not to the campaign
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- talents.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (19)
- account instagram:antonia for talent:antonia (+followers)
- account youtube:antoniaofficial for talent:antonia
- account facebook:AntoniaOfficial for talent:antonia
- account tiktok:antonia for talent:antonia
- talent:antonia WORKED_WITH brand:handm
- talent:antonia WORKED_WITH brand:mac-cosmetics
- talent:antonia WORKED_WITH brand:maybelline
- talent:antonia WORKED_WITH brand:revolut
- talent:antonia WORKED_WITH brand:rowenta
- talent:antonia WORKED_WITH brand:sephora
- talent:antonia WORKED_WITH brand:tefal
- talent:antonia WORKED_WITH brand:honor
- account instagram:bromania for talent:bromania (+followers)
- account youtube:BRomaniaNOW for talent:bromania
- account facebook:BRomaniaNOW for talent:bromania
- account tiktok:bromania for talent:bromania
- talent:bromania WORKED_WITH brand:bcr
- talent:bromania WORKED_WITH brand:decathlon
- talent:bromania WORKED_WITH brand:frutti-fresh

## Entities added for referenced IDs
- brand:bcr (from graph)
- brand:decathlon (from graph)
- brand:frutti-fresh (from graph)
- brand:handm (from graph)
- brand:honor (from graph)
- brand:mac-cosmetics (from graph)
- brand:maybelline (from graph)
- brand:revolut (from graph)
- brand:rowenta (from graph)
- brand:sephora (from graph)
- brand:tefal (from graph)
- group:erste-group (from graph)
- group:groupe-seb (from graph)
- group:h-m-group (from graph)
- group:honor (from graph)
- group:l-oreal (from graph)
- group:lvmh (from graph)
- group:the-estee-lauder-companies (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
