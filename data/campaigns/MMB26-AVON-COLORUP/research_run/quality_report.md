# Quality report – MMB26-AVON-COLORUP

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:color-up-your-summer-look`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 10 |
| `awards.csv` | 6 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 1 |
| `entities.csv` | 83 |
| `events.csv` | 1 |
| `financials.csv` | 1 |
| `gaps.csv` | 3 |
| `kpis.csv` | 4 |
| `people.csv` | 28 |
| `relationships.csv` | 86 |
| `songs.csv` | 1 |
| `sources.csv` | 5 |
| `talent_brand_history.csv` | 20 |
| `talents.csv` | 6 |
| `timeline.csv` | 5 |

## CSV repairs
- awards.csv: award:mmb-2026-best-use-of-sound set to SHORTLIST UNKNOWN (official MMB list)

## IDs mapped to the existing graph (5)
- `campaign:MMB26-AVON-COLORUP` → `campaign:color-up-your-summer-look` (campaign_key)
- `campaign:color-up-your-summer-look` → `campaign:color-up-your-summer-look` (campaign_key)
- `event:beach-please-2024` → `festival:beach-please` (name/alias match)
- `agency:loops-production` → `company:loops-production` (alias)
- `agency:loops` → `company:loops-production` (alias)

## Confidence downgraded to UNVERIFIED (third-party trackers) (1)
- songs.csv: song:irina-rimes-dulce-amara spotify_url removed, not a valid link (https://open.spotify.com/artist/1OQa8...)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (5 notes)
- CHECK `company:loops-production` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `talent:cezara-cristescu` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:olivia-addams` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:miruna-bogdan` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:alex-cotoi` PARTICIPATED_IN: not in the official MMB credit line, needs its own source

## Rows excluded (12) – full rows in excluded_rows.csv
- relationships.csv: shoot crew credited on a video, not an employee of the company
- relationships.csv: shoot crew credited on a video, not an employee of the company
- relationships.csv: shoot crew credited on a video, not an employee of the company
- relationships.csv: shoot crew credited on a video, not an employee of the company
- relationships.csv: shoot crew credited on a video, not an employee of the company
- relationships.csv: shoot crew credited on a video, not an employee of the company
- relationships.csv: shoot crew credited on a video, not an employee of the company
- talents.csv: talent not part of this campaign (context only)
- relationships.csv: Global Records is the label, not the management agency
- relationships.csv: Global Records is the label, not the management agency
- relationships.csv: Global Records is the label, not the management agency
- relationships.csv: Global Records is the label, not the management agency

## Added from the graph (25)
- account instagram:cezaracristescu for talent:cezara-cristescu (+followers)
- account tiktok:cezaracristescu for talent:cezara-cristescu
- account youtube:CezaraCristescu for talent:cezara-cristescu
- talent:cezara-cristescu REPRESENTED_BY agency:wbt
- talent:cezara-cristescu WORKED_WITH brand:always
- talent:cezara-cristescu WORKED_WITH brand:takko-fashion
- talent:cezara-cristescu WORKED_WITH brand:lamborghini
- talent:cezara-cristescu WORKED_WITH brand:byd
- talent:cezara-cristescu WORKED_WITH brand:victorias-secret
- talent:cezara-cristescu WORKED_WITH brand:brd
- talent:cezara-cristescu WORKED_WITH brand:kitkat
- talent:cezara-cristescu WORKED_WITH brand:pantene
- talent:cezara-cristescu WORKED_WITH brand:dior-beauty
- talent:irina-deaconescu REPRESENTED_BY agency:wbt
- account instagram:irinarimes for talent:irina-rimes (+followers)
- account tiktok:irinarimes for talent:irina-rimes
- account youtube:irinarimesofficial for talent:irina-rimes
- talent:irina-rimes REPRESENTED_BY agency:wbt
- talent:irina-rimes WORKED_WITH brand:banca-transilvania
- talent:irina-rimes WORKED_WITH brand:iqos
- talent:irina-rimes WORKED_WITH brand:daar-lab-created-diamonds
- talent:irina-rimes WORKED_WITH brand:tuborg
- talent:irina-rimes WORKED_WITH brand:emag
- talent:irina-rimes WORKED_WITH brand:lego
- talent:olivia-addams REPRESENTED_BY agency:wbt

## Entities added for referenced IDs
- agency:wbt (from graph)
- brand:always (from graph)
- brand:banca-transilvania (from graph)
- brand:brd (from graph)
- brand:byd (from graph)
- brand:daar-lab-created-diamonds (from graph)
- brand:dior-beauty (from graph)
- brand:emag (from graph)
- brand:iqos (from graph)
- brand:kitkat (from graph)
- brand:lamborghini (from graph)
- brand:lego (from graph)
- brand:pantene (from graph)
- brand:takko-fashion (from graph)
- brand:tuborg (from graph)
- brand:victorias-secret (from graph)
- group:carlsberg-group (from graph)
- group:lvmh (from graph)
- group:monster-beverage (from graph)
- group:nestle (from graph)
- group:philip-morris-international (from graph)
- group:procter-gamble (from graph)
- group:schwarz-group (from graph)
- group:societe-generale (from graph)
- group:volkswagen-group (from graph)
- market:ro (standard market)

## Referenced IDs not found anywhere (need a manual check)
- none
