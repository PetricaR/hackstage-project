# Quality report – MMB26-TUBORG-TONE

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:setting-the-tone-season-after-season`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 13 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 2 |
| `entities.csv` | 46 |
| `events.csv` | 3 |
| `financials.csv` | 0 |
| `gaps.csv` | 4 |
| `kpis.csv` | 0 |
| `people.csv` | 4 |
| `relationships.csv` | 43 |
| `songs.csv` | 2 |
| `sources.csv` | 8 |
| `talent_brand_history.csv` | 15 |
| `talents.csv` | 4 |
| `timeline.csv` | 5 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:setting-the-tone-season-after-season` → `campaign:setting-the-tone-season-after-season` (campaign_key)
- `campaign:MMB26-TUBORG-TONE` → `campaign:setting-the-tone-season-after-season` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (4)
- entities.csv: account:youtube:irina-rimes (https://www.nexlev.io/youtube-stats/@irinarimesofficial)
- entities.csv: account:spotify:irina-rimes (https://chartmetric.com/artist/93483)
- relationships.csv: talent:irina-rimes (https://www.nexlev.io/youtube-stats/@irinarimesofficial)
- relationships.csv: talent:irina-rimes (https://chartmetric.com/artist/93483)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (4 notes)
- CHECK `agency:wefflermark` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `talent:graure` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:ana-gum` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:andrei-niculae` PARTICIPATED_IN: not in the official MMB credit line, needs its own source

## Rows excluded (9) – full rows in excluded_rows.csv
- financials.csv: financial item without a value
- kpis.csv: KPI without a value
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: Global Records is the label, not the management agency
- relationships.csv: Global Records is the label, not the management agency
- relationships.csv: edge to an account that is not in accounts.csv (replaced by the graph account)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (26)
- account facebook:andreipebune for talent:andrei-niculae
- account instagram:niculaeandrei for talent:andrei-niculae
- account tiktok:niculae_andrei for talent:andrei-niculae
- account youtube:UCxT42lG16FWzPtJH6FTpEPg for talent:andrei-niculae
- talent:andrei-niculae REPRESENTED_BY agency:influence-room
- account instagram:graure for talent:graure
- account youtube:graure for talent:graure
- account facebook:graureoctavian for talent:graure
- account tiktok:graure for talent:graure
- talent:graure REPRESENTED_BY agency:wbt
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
- talent:irina-rimes WORKED_WITH brand:daar
- talent:irina-rimes WORKED_WITH brand:lego
- talent:irina-rimes WORKED_WITH brand:iqos
- talent:irina-rimes WORKED_WITH brand:spotify
- talent:irina-rimes WORKED_WITH brand:regina-maria

## Entities added for referenced IDs
- agency:influence-room (from graph)
- agency:wbt (from graph)
- brand:banca-transilvania (from graph)
- brand:burn-energy (from graph)
- brand:daar (from graph)
- brand:daar-lab-created-diamonds (from graph)
- brand:emag (from graph)
- brand:iqos (from graph)
- brand:lego (from graph)
- brand:lidl (from graph)
- brand:regina-maria (from graph)
- brand:spotify (from graph)
- group:banca-transilvania-group (from graph)
- group:daar (from graph)
- group:monster-beverage (from graph)
- group:philip-morris-international (from graph)
- group:schwarz-group (from graph)
- group:spotify (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
