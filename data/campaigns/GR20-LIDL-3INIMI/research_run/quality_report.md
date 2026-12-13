# Quality report – GR20-LIDL-3INIMI

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:in-familie-facem-mereu-loc-lidl-song-3-inimi`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 10 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 2 |
| `content.csv` | 2 |
| `entities.csv` | 66 |
| `events.csv` | 1 |
| `financials.csv` | 0 |
| `gaps.csv` | 4 |
| `kpis.csv` | 5 |
| `people.csv` | 18 |
| `relationships.csv` | 50 |
| `songs.csv` | 1 |
| `sources.csv` | 8 |
| `talent_brand_history.csv` | 19 |
| `talents.csv` | 2 |
| `timeline.csv` | 5 |

## CSV repairs
- none

## IDs mapped to the existing graph (3)
- `campaign:GR20-LIDL-3INIMI` → `campaign:in-familie-facem-mereu-loc-lidl-song-3-inimi` (campaign_key)
- `campaign:in-familie-facem-mereu-loc-lidl-song-3-inimi` → `campaign:in-familie-facem-mereu-loc-lidl-song-3-inimi` (campaign_key)
- `company:ngm-production` → `agency:ngm-creative` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (14)
- entities.csv: account:instagram:irinarimes (https://hexrate.io/influencer/irinarimes/)
- entities.csv: account:tiktok:irinarimes (https://chartmetric.com/artist/93483)
- entities.csv: account:spotify:irinarimes (https://chartmetric.com/artist/93483)
- entities.csv: account:facebook:irinarimes (https://chartmetric.com/artist/93483)
- entities.csv: account:instagram:carlasdreams (https://socialauditor.io/profile/carlasdreams)
- kpis.csv: Song Plays (YouTube Music) (https://music.youtube.com/search?q=%23irinaslaw)
- relationships.csv: talent:carlas-dreams (https://interesnoe.me/source-35724075)
- relationships.csv: talent:irina-rimes (https://hexrate.io/influencer/irinarimes/)
- relationships.csv: talent:irina-rimes (https://chartmetric.com/artist/93483)
- relationships.csv: talent:irina-rimes (https://chartmetric.com/artist/93483)
- relationships.csv: talent:irina-rimes (https://chartmetric.com/artist/93483)
- relationships.csv: talent:carlas-dreams (https://socialauditor.io/profile/carlasdreams)
- songs.csv: song:irina-rimes-carlas-dreams-3-inimi (https://music.youtube.com/search?q=%23irinaslaw)
- sources.csv: 46 (https://music.youtube.com/search?q=%23irinaslaw)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (2 notes)
- `content:youtube-zEv6bx9S4bQ`: date 2020-04-04 → 2020-04-03
- `content:youtube-E9Aosu9H4vc`: date 2020-06-19 → 2020-06-18

## Rows excluded (6) – full rows in excluded_rows.csv
- financials.csv: financial item without a value
- events.csv: event not part of this campaign (e.g. award gala)
- relationships.csv: edge to an account that is not in accounts.csv (replaced by the graph account)
- relationships.csv: edge to an account that is not in accounts.csv (replaced by the graph account)
- relationships.csv: edge to an account that is not in accounts.csv (replaced by the graph account)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (22)
- account instagram:carlasdreams for talent:carlas-dreams (+followers)
- account youtube:CarlasDreamOfficial for talent:carlas-dreams
- account facebook:carlasdreamss for talent:carlas-dreams
- account tiktok:carlas.dreams for talent:carlas-dreams
- talent:carlas-dreams REPRESENTED_BY agency:wbt
- account instagram:irinarimes for talent:irina-rimes (+followers)
- account youtube:irinarimesofficial for talent:irina-rimes
- account facebook:IrinaRimesOficial for talent:irina-rimes
- account tiktok:irinarimes for talent:irina-rimes
- talent:irina-rimes REPRESENTED_BY agency:wbt
- talent:irina-rimes WORKED_WITH brand:burn-energy
- talent:irina-rimes WORKED_WITH brand:banca-transilvania
- talent:irina-rimes WORKED_WITH brand:daar-lab-created-diamonds
- talent:irina-rimes WORKED_WITH brand:lidl
- talent:irina-rimes WORKED_WITH brand:tuborg
- talent:irina-rimes WORKED_WITH brand:emag
- talent:irina-rimes WORKED_WITH brand:lego
- talent:irina-rimes WORKED_WITH brand:spotify
- talent:irina-rimes WORKED_WITH brand:regina-maria
- talent:irina-rimes WORKED_WITH brand:zalando
- talent:irina-rimes WORKED_WITH brand:moldtelecom
- talent:irina-rimes WORKED_WITH brand:garnier

## Entities added for referenced IDs
- agency:wbt (from graph)
- brand:banca-transilvania (from graph)
- brand:burn-energy (from graph)
- brand:daar-lab-created-diamonds (from graph)
- brand:emag (from graph)
- brand:garnier (from graph)
- brand:lego (from graph)
- brand:moldtelecom (from graph)
- brand:regina-maria (from graph)
- brand:spotify (from graph)
- brand:tuborg (from graph)
- brand:zalando (from graph)
- group:banca-transilvania-group (from graph)
- group:carlsberg-group (from graph)
- group:daar (from graph)
- group:l-oreal (from graph)
- group:monster-beverage (from graph)
- group:spotify (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
