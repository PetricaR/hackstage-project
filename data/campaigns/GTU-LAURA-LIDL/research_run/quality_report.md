# Quality report – GTU-LAURA-LIDL

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:laura-giurcanu-x-lidl-like-in-bucatarie`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 15 |
| `awards.csv` | 0 |
| `competitor_campaigns.csv` | 0 |
| `content.csv` | 13 |
| `entities.csv` | 60 |
| `events.csv` | 0 |
| `financials.csv` | 0 |
| `gaps.csv` | 4 |
| `kpis.csv` | 14 |
| `people.csv` | 1 |
| `relationships.csv` | 54 |
| `songs.csv` | 0 |
| `sources.csv` | 5 |
| `talent_brand_history.csv` | 23 |
| `talents.csv` | 18 |
| `timeline.csv` | 10 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:GTU-LAURA-LIDL` → `campaign:laura-giurcanu-x-lidl-like-in-bucatarie` (campaign_key)
- `campaign:laura-giurcanu-x-lidl-like-in-bucatarie` → `campaign:laura-giurcanu-x-lidl-like-in-bucatarie` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (0)
- none

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (7 notes)
- `content:youtube-sivxs8mda7e`: date 2019-10-20 → 2019-10-19
- `content:youtube-akym-k-b0nk`: date 2020-01-20 → 2020-01-19
- `content:youtube-kqvtzzx1q7m`: date 2019-05-14 → 2019-05-13
- `content:youtube-4gd4f6wocas`: date 2020-02-13 → 2020-02-12
- `content:youtube-jmxwvzatjbc`: date 2019-11-20 → 2019-11-19
- `content:youtube-gz-5ildfqpo`: date 2019-09-19 → 2019-09-18
- `content:youtube-fafzynej4ju`: date 2019-04-18 → 2019-04-17

## Rows excluded (20) – full rows in excluded_rows.csv
- sources.csv: row has 11 fields, header 10
- sources.csv: row has 11 fields, header 10
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- kpis.csv: view count replaced by the one read from the video page
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (38)
- account instagram:antonia for talent:antonia (+followers)
- account youtube:antoniaofficial for talent:antonia
- account facebook:AntoniaOfficial for talent:antonia
- account tiktok:antonia for talent:antonia
- talent:antonia SIGNED_TO company:global-records
- talent:antonia WORKED_WITH brand:handm
- talent:antonia WORKED_WITH brand:mac-cosmetics
- talent:antonia WORKED_WITH brand:maybelline
- talent:antonia WORKED_WITH brand:revolut
- talent:antonia WORKED_WITH brand:rowenta
- talent:antonia WORKED_WITH brand:sephora
- talent:antonia WORKED_WITH brand:tefal
- talent:antonia WORKED_WITH brand:honor
- account instagram:deliric for talent:deliric
- account youtube:deliricofficial for talent:deliric
- account tiktok:deliric for talent:deliric
- talent:deliric REPRESENTED_BY agency:wbt
- talent:deliric WORKED_WITH brand:philips
- account youtube:LauraGiurcanu for talent:laura-giurcanu
- account tiktok:lauragiurcanu for talent:laura-giurcanu
- account instagram:lauragiurcanu for talent:laura-giurcanu (+followers)
- talent:roxen SIGNED_TO company:global-records
- account instagram:selly for talent:selly (+followers)
- account youtube:Selly for talent:selly
- account facebook:SellyOficial for talent:selly
- account tiktok:selly for talent:selly
- talent:selly WORKED_WITH brand:hartia-elfi
- talent:selly WORKED_WITH brand:tohani
- talent:selly WORKED_WITH brand:aqua-carpatica
- talent:selly WORKED_WITH brand:yabbadabbadoo
- talent:selly WORKED_WITH brand:mobilfox
- talent:selly WORKED_WITH brand:elis-pavaje
- talent:selly WORKED_WITH brand:emag
- talent:selly WORKED_WITH brand:coca-cola
- talent:selly WORKED_WITH brand:banca-transilvania
- talent:selly WORKED_WITH brand:lidl
- talent:selly WORKED_WITH brand:bubble-pop
- talent:selly WORKED_WITH brand:puma

## Entities added for referenced IDs
- brand:aqua-carpatica (from graph)
- brand:banca-transilvania (from graph)
- brand:bubble-pop (from graph)
- brand:elis-pavaje (from graph)
- brand:emag (from graph)
- brand:handm (from graph)
- brand:hartia-elfi (from graph)
- brand:honor (from graph)
- brand:mac-cosmetics (from graph)
- brand:maybelline (from graph)
- brand:mobilfox (from graph)
- brand:philips (from graph)
- brand:puma (from graph)
- brand:revolut (from graph)
- brand:rowenta (from graph)
- brand:sephora (from graph)
- brand:tefal (from graph)
- brand:tohani (from graph)
- brand:yabbadabbadoo (from graph)
- group:banca-transilvania-group (from graph)
- group:groupe-seb (from graph)
- group:h-m-group (from graph)
- group:honor (from graph)
- group:l-oreal (from graph)
- group:lvmh (from graph)
- group:the-estee-lauder-companies (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
