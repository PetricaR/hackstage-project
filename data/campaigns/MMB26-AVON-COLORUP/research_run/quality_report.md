# Quality report – MMB26-AVON-COLORUP

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:color-up-your-summer-look`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 15 |
| `awards.csv` | 6 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 1 |
| `entities.csv` | 86 |
| `events.csv` | 1 |
| `financials.csv` | 1 |
| `gaps.csv` | 3 |
| `kpis.csv` | 4 |
| `people.csv` | 28 |
| `relationships.csv` | 93 |
| `songs.csv` | 1 |
| `sources.csv` | 5 |
| `talent_brand_history.csv` | 20 |
| `talents.csv` | 6 |
| `timeline.csv` | 5 |

## CSV repairs
- awards.csv: award:mmb-2026-best-use-of-sound set to SHORTLIST UNKNOWN (official MMB list)

## IDs mapped to the existing graph (6)
- `campaign:MMB26-AVON-COLORUP` → `campaign:color-up-your-summer-look` (campaign_key)
- `campaign:color-up-your-summer-look` → `campaign:color-up-your-summer-look` (campaign_key)
- `agency:loops-production` → `company:loops-production` (name/alias match)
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

## Added from the graph (36)
- account instagram:cezaracristescu for talent:cezara-cristescu (+followers)
- account youtube:CezaraCristescu for talent:cezara-cristescu
- account tiktok:cezaracristescu for talent:cezara-cristescu
- talent:cezara-cristescu REPRESENTED_BY agency:wbt
- talent:cezara-cristescu REPRESENTED_BY agency:influence-room
- talent:cezara-cristescu WORKED_WITH brand:always
- talent:cezara-cristescu WORKED_WITH brand:brd
- talent:cezara-cristescu WORKED_WITH brand:byd
- talent:cezara-cristescu WORKED_WITH brand:kitkat
- talent:cezara-cristescu WORKED_WITH brand:pantene
- talent:cezara-cristescu WORKED_WITH brand:takko-fashion
- talent:cezara-cristescu WORKED_WITH brand:victorias-secret
- account instagram:irinassw for talent:irina-deaconescu
- account youtube:UCns4JA_Ap2qV39pSYm7Mdyg for talent:irina-deaconescu
- account facebook:Irina-Deaconescu-1955084581424435 for talent:irina-deaconescu
- account tiktok:irinadeaco for talent:irina-deaconescu
- talent:irina-deaconescu REPRESENTED_BY agency:wbt
- account instagram:irinarimes for talent:irina-rimes (+followers)
- account youtube:irinarimesofficial for talent:irina-rimes
- account facebook:IrinaRimesOficial for talent:irina-rimes
- account tiktok:irinarimes for talent:irina-rimes
- talent:irina-rimes REPRESENTED_BY agency:wbt
- talent:irina-rimes WORKED_WITH brand:banca-transilvania
- talent:irina-rimes WORKED_WITH brand:daar-lab-created-diamonds
- talent:irina-rimes WORKED_WITH brand:tuborg
- talent:irina-rimes WORKED_WITH brand:emag
- talent:irina-rimes WORKED_WITH brand:lego
- talent:irina-rimes WORKED_WITH brand:iqos
- talent:irina-rimes WORKED_WITH brand:spotify
- talent:irina-rimes WORKED_WITH brand:regina-maria
- account instagram:oliviaaddams for talent:olivia-addams
- account youtube:UCITKUFviQQWOeBKkfN2_XKA for talent:olivia-addams
- account facebook:oliviaaddamsmusic for talent:olivia-addams
- account tiktok:oliviaaddams for talent:olivia-addams
- talent:olivia-addams REPRESENTED_BY agency:wbt
- talent:olivia-addams SIGNED_TO company:roton-music

## Entities added for referenced IDs
- agency:influence-room (from graph)
- agency:wbt (from graph)
- brand:always (from graph)
- brand:banca-transilvania (from graph)
- brand:brd (from graph)
- brand:byd (from graph)
- brand:daar-lab-created-diamonds (from graph)
- brand:emag (from graph)
- brand:iqos (from graph)
- brand:kitkat (from graph)
- brand:lego (from graph)
- brand:pantene (from graph)
- brand:regina-maria (from graph)
- brand:spotify (from graph)
- brand:takko-fashion (from graph)
- brand:tuborg (from graph)
- brand:victorias-secret (from graph)
- company:roton-music (from graph)
- group:banca-transilvania-group (from graph)
- group:carlsberg-group (from graph)
- group:daar (from graph)
- group:monster-beverage (from graph)
- group:nestle (from graph)
- group:philip-morris-international (from graph)
- group:procter-gamble (from graph)
- group:schwarz-group (from graph)
- group:societe-generale (from graph)
- group:spotify (from graph)
- market:ro (standard market)

## Referenced IDs not found anywhere (need a manual check)
- none
