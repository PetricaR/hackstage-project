# Quality report – WBT-BEACH-PLEASE

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:beach-please-festival`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 15 |
| `awards.csv` | 2 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 2 |
| `entities.csv` | 65 |
| `events.csv` | 3 |
| `financials.csv` | 2 |
| `gaps.csv` | 3 |
| `kpis.csv` | 5 |
| `people.csv` | 1 |
| `relationships.csv` | 45 |
| `songs.csv` | 3 |
| `sources.csv` | 5 |
| `talent_brand_history.csv` | 30 |
| `talents.csv` | 6 |
| `timeline.csv` | 8 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:WBT-BEACH-PLEASE` → `campaign:beach-please-festival` (campaign_key)
- `campaign:beach-please-festival` → `campaign:beach-please-festival` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (6)
- entities.csv: event:beach-please-2025 (https://www.fstvl.io/beachplease?sw=true)
- entities.csv: talent:erika-isac (https://events.musicofourdesire.com/artist/erika-isac)
- entities.csv: account:youtube:beachpleasefestival (https://www.nexlev.io/youtube-stats/@beachpleasefestival)
- songs.csv: song:erika-isac-macarena youtube_url removed, not a valid link (https://www.infomusic.ro/videoclip/erika-isac-macarena/)
- songs.csv: song:future-ran-to-atlanta youtube_url removed, not a valid link (https://www.youtube.com/@BEACHPLEASEfestival/videos)
- songs.csv: song:future-bugatti youtube_url removed, not a valid link (https://www.youtube.com/@BEACHPLEASEfestival/videos)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (0 notes)
- none

## Rows excluded (58) – full rows in excluded_rows.csv
- entities.csv: row has 18 fields, header 17
- entities.csv: row has 18 fields, header 17
- entities.csv: row has 18 fields, header 17
- entities.csv: row has 18 fields, header 17
- entities.csv: row has 18 fields, header 17
- entities.csv: row has 18 fields, header 17
- entities.csv: row has 18 fields, header 17
- entities.csv: row has 18 fields, header 17
- entities.csv: row has 18 fields, header 17
- entities.csv: row has 18 fields, header 17
- entities.csv: row has 18 fields, header 17
- entities.csv: row has 18 fields, header 17
- entities.csv: row has 18 fields, header 17
- events.csv: row has 17 fields, header 16
- events.csv: row has 17 fields, header 16
- events.csv: row has 17 fields, header 16
- financials.csv: row has 8 fields, header 7
- financials.csv: row has 8 fields, header 7
- financials.csv: row has 8 fields, header 7
- financials.csv: row has 8 fields, header 7
- kpis.csv: row has 8 fields, header 7
- kpis.csv: row has 8 fields, header 7
- kpis.csv: row has 8 fields, header 7
- kpis.csv: row has 8 fields, header 7
- relationships.csv: row has 13 fields, header 12
- relationships.csv: row has 13 fields, header 12
- relationships.csv: row has 13 fields, header 12
- relationships.csv: row has 13 fields, header 12
- relationships.csv: row has 13 fields, header 12
- sources.csv: row has 11 fields, header 10
- talents.csv: row has 17 fields, header 16
- talents.csv: row has 17 fields, header 16
- talents.csv: row has 17 fields, header 16
- talents.csv: row has 17 fields, header 16
- talents.csv: row has 17 fields, header 16
- talents.csv: row has 17 fields, header 16
- talents.csv: row has 17 fields, header 16
- timeline.csv: row has 8 fields, header 7
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- events.csv: event not part of this campaign (e.g. award gala)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- awards.csv: award not linked to this campaign or its brand/talents
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (45)
- account instagram:deliric for talent:deliric
- account youtube:deliricofficial for talent:deliric
- account tiktok:deliric for talent:deliric
- talent:deliric REPRESENTED_BY agency:wbt
- talent:deliric WORKED_WITH brand:philips
- account instagram:erikaaaisac for talent:erika-isac (+followers)
- account youtube:erikaisacmusic for talent:erika-isac
- account tiktok:erikaisac for talent:erika-isac
- talent:erika-isac REPRESENTED_BY agency:wbt
- talent:erika-isac WORKED_WITH brand:nike
- talent:erika-isac WORKED_WITH brand:coca-cola
- talent:erika-isac WORKED_WITH brand:hbo
- talent:erika-isac WORKED_WITH brand:banca-transilvania
- talent:erika-isac WORKED_WITH brand:emag
- account instagram:inna for talent:inna (+followers)
- account youtube:INNA for talent:inna
- account facebook:Inna for talent:inna
- account tiktok:inna for talent:inna
- talent:inna REPRESENTED_BY agency:wbt
- talent:inna SIGNED_TO company:global-records
- talent:inna WORKED_WITH brand:wizz-air
- talent:inna WORKED_WITH brand:banca-transilvania
- talent:inna WORKED_WITH brand:lidl
- talent:inna WORKED_WITH brand:maybelline
- talent:inna WORKED_WITH brand:huawei
- talent:inna WORKED_WITH brand:coca-cola
- talent:inna WORKED_WITH brand:pepsi
- talent:inna WORKED_WITH brand:spotify
- talent:inna WORKED_WITH brand:samsung
- account instagram:selly for talent:selly (+followers)
- account youtube:Selly for talent:selly
- account facebook:SellyOficial for talent:selly
- account tiktok:selly for talent:selly
- talent:selly REPRESENTED_BY agency:wbt
- talent:selly WORKED_WITH brand:hartia-elfi
- talent:selly WORKED_WITH brand:tohani
- talent:selly WORKED_WITH brand:aqua-carpatica
- talent:selly WORKED_WITH brand:yabbadabbadoo
- talent:selly WORKED_WITH brand:mobilfox
- talent:selly WORKED_WITH brand:elis-pavaje
- talent:selly WORKED_WITH brand:emag
- talent:selly WORKED_WITH brand:coca-cola
- talent:selly WORKED_WITH brand:lidl
- talent:selly WORKED_WITH brand:bubble-pop
- talent:selly WORKED_WITH brand:puma

## Entities added for referenced IDs
- brand:aqua-carpatica (from graph)
- brand:bubble-pop (from graph)
- brand:elis-pavaje (from graph)
- brand:hartia-elfi (from graph)
- brand:hbo (from graph)
- brand:maybelline (from graph)
- brand:mobilfox (from graph)
- brand:nike (from graph)
- brand:pepsi (from graph)
- brand:philips (from graph)
- brand:puma (from graph)
- brand:spotify (from graph)
- brand:tohani (from graph)
- brand:wizz-air (from graph)
- brand:yabbadabbadoo (from graph)
- group:banca-transilvania-group (from graph)
- group:l-oreal (from graph)
- group:pepsico (from graph)
- group:spotify (from graph)
- group:warner-bros-discovery (from graph)
- group:wizz-air-holdings (from graph)
- talent:selly (from graph)

## Referenced IDs not found anywhere (need a manual check)
- talent:asap-rocky
- talent:playboi-carti
- talent:tyla
