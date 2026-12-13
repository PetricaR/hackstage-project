# Quality report – MMB26-POLIZU

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:cantec-de-leagan-pentru-polizu`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 16 |
| `awards.csv` | 2 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 4 |
| `entities.csv` | 67 |
| `events.csv` | 0 |
| `financials.csv` | 2 |
| `gaps.csv` | 3 |
| `kpis.csv` | 4 |
| `people.csv` | 13 |
| `relationships.csv` | 86 |
| `songs.csv` | 1 |
| `sources.csv` | 6 |
| `talent_brand_history.csv` | 11 |
| `talents.csv` | 20 |
| `timeline.csv` | 5 |

## CSV repairs
- none

## IDs mapped to the existing graph (3)
- `campaign:cantec-de-leagan-pentru-polizu` → `campaign:cantec-de-leagan-pentru-polizu` (campaign_key)
- `campaign:MMB26-POLIZU` → `campaign:cantec-de-leagan-pentru-polizu` (campaign_key)
- `brand:l-oreal-paris` → `brand:loreal-paris` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (1)
- songs.csv: song:sa-fim-supereroi spotify_url removed, not a valid link (https://music.apple.com/us/album/s%C4%83-fim-supereroi-singl)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (23 notes)
- CHECK `agency:the-drop` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `agency:um-romania` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `agency:diud` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `talent:adi-istrate` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:alessandra` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:alina-eremia` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:ami` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:andrei-banuta` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:bianca-dragomir` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:dayana` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:florian-rus` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:holy-molly` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:iraida` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:liviu-teodorescu` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:mira` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:nicole-cherry` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:olivia-addams` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:randi` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:roxen` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:theo-rose` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:yuka` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:alex-cotoi` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:omid-ghannadi` PARTICIPATED_IN: not in the official MMB credit line, needs its own source

## Rows excluded (10) – full rows in excluded_rows.csv
- events.csv: event not part of this campaign (e.g. award gala)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (35)
- talent:adi-istrate REPRESENTED_BY agency:wbt
- account instagram:alinaeremia for talent:alina-eremia (+followers)
- talent:alina-eremia REPRESENTED_BY agency:wbt
- talent:alina-eremia WORKED_WITH brand:dyson
- talent:ami REPRESENTED_BY agency:wbt
- talent:ami SIGNED_TO company:global-records
- talent:andrei-banuta REPRESENTED_BY agency:wbt
- talent:andrei-banuta SIGNED_TO company:global-records
- account instagram:florianrus for talent:florian-rus
- account tiktok:florianrusmusic for talent:florian-rus
- account youtube:FlorianRusofficial for talent:florian-rus
- talent:florian-rus REPRESENTED_BY agency:wbt
- talent:florian-rus SIGNED_TO company:global-records
- account instagram:holymolly.guacamolly for talent:holy-molly
- account tiktok:ZMLJSKq2w for talent:holy-molly
- account youtube:HolyMollyMusic for talent:holy-molly
- talent:holy-molly REPRESENTED_BY agency:wbt
- talent:holy-molly SIGNED_TO company:global-records
- talent:holy-molly WORKED_WITH brand:brd
- talent:iraida REPRESENTED_BY agency:wbt
- account youtube:liviuteodorescu. for talent:liviu-teodorescu
- account instagram:liviuteodorescu for talent:liviu-teodorescu (+followers)
- talent:liviu-teodorescu REPRESENTED_BY agency:wbt
- talent:liviu-teodorescu WORKED_WITH brand:dorna
- account instagram:mira for talent:mira (+followers)
- account instagram:nicolecherry for talent:nicole-cherry
- account tiktok:nicolecherry for talent:nicole-cherry
- account youtube:Nicole-Cherry for talent:nicole-cherry
- talent:nicole-cherry REPRESENTED_BY agency:wbt
- talent:nicole-cherry SIGNED_TO company:global-records
- talent:nicole-cherry WORKED_WITH brand:coca-cola
- talent:olivia-addams REPRESENTED_BY agency:wbt
- talent:randi REPRESENTED_BY agency:wbt
- talent:randi SIGNED_TO company:global-records
- talent:yuka REPRESENTED_BY agency:wbt

## Entities added for referenced IDs
- agency:wbt (from graph)
- brand:brd (from graph)
- brand:coca-cola (from graph)
- brand:dorna (from graph)
- brand:dyson (from graph)
- group:pepsico (from graph)
- group:societe-generale (from graph)
- group:the-coca-cola-company (from graph)
- market:ro (standard market)

## Referenced IDs not found anywhere (need a manual check)
- none
