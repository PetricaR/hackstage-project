# Quality report – GR23-BUZZHOUSE-S3

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:buzz-house-summer-edition-third-edition`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 25 |
| `awards.csv` | 0 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 4 |
| `entities.csv` | 60 |
| `events.csv` | 1 |
| `financials.csv` | 2 |
| `gaps.csv` | 3 |
| `kpis.csv` | 5 |
| `people.csv` | 3 |
| `relationships.csv` | 58 |
| `songs.csv` | 2 |
| `sources.csv` | 6 |
| `talent_brand_history.csv` | 21 |
| `talents.csv` | 12 |
| `timeline.csv` | 5 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:GR23-BUZZHOUSE-S3` → `campaign:buzz-house-summer-edition-third-edition` (campaign_key)
- `campaign:buzz-house-summer-edition-third-edition` → `campaign:buzz-house-summer-edition-third-edition` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (2)
- songs.csv: song:adi-istrate-buzz-buzz (https://music.youtube.com/search?q=%23creatorbuzz)
- songs.csv: song:adi-istrate-buzz-buzz spotify_url removed, not a valid link (https://music.apple.com/us/song/buzz-buzz/1699262240)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (5 notes)
- `content:youtube-buzzhouse-ep3`: date 2023-07-01 → 2026-01-31
- CHECK `content:youtube-buzzhouse-ep3`: "BUZZ HOUSE 3: TOATE EPISOADELE (SEZON INTEGRAL)" is from 2026-01-31, far from the date given; probably another video
- CHECK `content:youtube-buzz-buzz-video`: uploaded by "BuZzHouse", not a channel of this campaign's brand, talents or label
- `content:youtube-supereroi`: date UNKNOWN → 2024-08-30
- CHECK `song:adi-istrate-buzz-buzz`: video uploaded by "BuZzHouse" (251013 views), song marked UNVERIFIED

## Rows excluded (5) – full rows in excluded_rows.csv
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: money attached to a talent/person, not to the campaign
- talents.csv: talent not part of this campaign (context only)
- awards.csv: award not linked to this campaign or its brand/talents
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (50)
- talent:adi-istrate REPRESENTED_BY agency:wbt
- account instagram:anaapetcu for talent:ana-petcu
- account youtube:UCz0ZI__M_ZzhV2lX-1qpW1g for talent:ana-petcu
- account tiktok:anapetcu for talent:ana-petcu
- account instagram:cezaracristescu for talent:cezara-cristescu (+followers)
- account youtube:CezaraCristescu for talent:cezara-cristescu
- account tiktok:cezaracristescu for talent:cezara-cristescu
- talent:cezara-cristescu REPRESENTED_BY agency:wbt
- talent:cezara-cristescu REPRESENTED_BY agency:influence-room
- talent:cezara-cristescu SIGNED_TO company:cat-music
- talent:cezara-cristescu WORKED_WITH brand:always
- talent:cezara-cristescu WORKED_WITH brand:brd
- talent:cezara-cristescu WORKED_WITH brand:byd
- talent:cezara-cristescu WORKED_WITH brand:dior-beauty
- talent:cezara-cristescu WORKED_WITH brand:kitkat
- talent:cezara-cristescu WORKED_WITH brand:lamborghini
- talent:cezara-cristescu WORKED_WITH brand:pantene
- talent:cezara-cristescu WORKED_WITH brand:takko-fashion
- talent:cezara-cristescu WORKED_WITH brand:victorias-secret
- talent:cezara-cristescu WORKED_WITH brand:mac-cosmetics
- account instagram:costimax23 for talent:costi-max
- account youtube:UCx_B4Oc_4b2VKCu_RzGo7oQ for talent:costi-max
- account tiktok:costimax23 for talent:costi-max
- talent:costi-max REPRESENTED_BY agency:wbt
- talent:costi-max WORKED_WITH brand:xtb
- talent:costi-max WORKED_WITH brand:coca-cola
- talent:costi-max WORKED_WITH brand:chilis
- talent:costi-max WORKED_WITH brand:hartia-elfi
- talent:costi-max WORKED_WITH brand:shav
- account instagram:deliadegan for talent:delia-degan
- account youtube:deliaaaaa for talent:delia-degan
- account tiktok:____deliaaa____ for talent:delia-degan
- talent:delia-degan REPRESENTED_BY agency:wbt
- account instagram:matrosdenis for talent:denis-matros
- account tiktok:denismtr for talent:denis-matros
- talent:denis-matros REPRESENTED_BY agency:wbt
- account tiktok:dianacondurache for talent:dia-condurache
- account tiktok:luanagenevieve for talent:luana-genevieve
- account instagram:luanagenevieve for talent:luana-genevieve
- account youtube:UCwgRtK81sBVVkraaNkpO4bg for talent:luana-genevieve
- talent:luana-genevieve REPRESENTED_BY agency:influence-room
- account instagram:1robynet1 for talent:robynet
- account youtube:RobyNET1 for talent:robynet
- account tiktok:robynetzeu for talent:robynet
- account youtube:UCKGpWW5bPqULEn7KVoYJx_Q for talent:s1ke
- account tiktok:s1ke for talent:s1ke
- account instagram:vladneamtu0 for talent:vlad-neamtu
- account tiktok:vladneamtu0 for talent:vlad-neamtu
- talent:vlad-neamtu REPRESENTED_BY agency:wbt
- talent:vlad-neamtu REPRESENTED_BY agency:iconic-talents-united

## Entities added for referenced IDs
- agency:iconic-talents-united (from graph)
- agency:influence-room (from graph)
- brand:always (from graph)
- brand:byd (from graph)
- brand:chilis (from graph)
- brand:coca-cola (from graph)
- brand:dior-beauty (from graph)
- brand:hartia-elfi (from graph)
- brand:kitkat (from graph)
- brand:lamborghini (from graph)
- brand:mac-cosmetics (from graph)
- brand:pantene (from graph)
- brand:shav (from graph)
- brand:takko-fashion (from graph)
- brand:victorias-secret (from graph)
- brand:xtb (from graph)
- company:cat-music (from graph)
- group:brinker-international (from graph)
- group:lvmh (from graph)
- group:nestle (from graph)
- group:procter-gamble (from graph)
- group:the-coca-cola-company (from graph)
- group:the-estee-lauder-companies (from graph)
- person:florin-babei (from people.csv)

## Referenced IDs not found anywhere (need a manual check)
- none
