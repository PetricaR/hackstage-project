# Quality report – WBT-BT-FRIENDS

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:friends-of-bt`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 7 |
| `awards.csv` | 0 |
| `competitor_campaigns.csv` | 4 |
| `content.csv` | 7 |
| `entities.csv` | 59 |
| `events.csv` | 2 |
| `financials.csv` | 3 |
| `gaps.csv` | 4 |
| `kpis.csv` | 5 |
| `people.csv` | 2 |
| `relationships.csv` | 36 |
| `songs.csv` | 0 |
| `sources.csv` | 21 |
| `talent_brand_history.csv` | 23 |
| `talents.csv` | 5 |
| `timeline.csv` | 10 |

## CSV repairs
- none

## IDs mapped to the existing graph (1)
- `campaign:WBT-BT-FRIENDS` → `campaign:friends-of-bt` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (6)
- entities.csv: brand:mac-cosmetics (https://hypeauditor.com/top-instagram-beauty-romania/)
- entities.csv: account:youtube:aceusan (https://vidiq.com/youtube-stats/channel/@aceusan/)
- relationships.csv: talent:alina-ceusan (https://vidiq.com/youtube-stats/channel/@aceusan/)
- sources.csv: 78 (https://creatodex.com/en/alinaceusan)
- sources.csv: 83 (https://vidiq.com/youtube-stats/channel/@aceusan/)
- talent_brand_history.csv: talent:alina-ceusan (https://hypeauditor.com/top-instagram-beauty-romania/)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (6 notes)
- `content:yt-bt-talks-alina-2022`: date 2022-11-01 → 2022-11-17
- `content:yt-vorba-lu-jorge-2023`: date 2023-08-01 → 2023-08-28
- `content:yt-hair-care-alina-2019`: date 2019-10-01 → 2019-10-20
- `content:yt-alina-motivi-2017`: date 2017-11-01 → 2017-11-15
- `content:yt-alina-motivi-2018`: date 2018-04-01 → 2018-04-15
- `content:yt-alina-motivi-2019`: date 2019-04-01 → 2019-03-25

## Rows excluded (22) – full rows in excluded_rows.csv
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- people.csv: person with no role in this campaign
- people.csv: person with no role in this campaign
- people.csv: person with no role in this campaign
- accounts.csv: platform ID is not a valid YouTube/Spotify ID (invented or from a tracker)
- relationships.csv: edge to an account with an invalid platform ID
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- awards.csv: award not linked to this campaign or its brand/talents
- awards.csv: award not linked to this campaign or its brand/talents
- awards.csv: award not linked to this campaign or its brand/talents
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (23)
- account instagram:alinaceusan for talent:alina-ceusan (+followers)
- account tiktok:alinaceusan for talent:alina-ceusan
- account youtube:aceusan for talent:alina-ceusan
- talent:alina-ceusan WORKED_WITH brand:emag
- talent:alina-ceusan WORKED_WITH brand:paw-patrol-spin-master
- talent:alina-ceusan WORKED_WITH brand:banca-transilvania
- talent:alina-ceusan WORKED_WITH brand:maybelline
- talent:alina-ceusan WORKED_WITH brand:diva-tv-channel
- talent:alina-ceusan WORKED_WITH brand:rowenta
- talent:alina-ceusan WORKED_WITH brand:sephora
- talent:alina-ceusan WORKED_WITH brand:schwarzkopf
- talent:alina-ceusan WORKED_WITH brand:daar-lab-created-diamonds
- talent:alina-ceusan WORKED_WITH brand:mastercard
- talent:alina-ceusan WORKED_WITH brand:pantene
- talent:alina-ceusan WORKED_WITH brand:ludic-toys
- talent:alina-ceusan WORKED_WITH brand:travel-matters-park-hyatt-maldives-hadahaa
- account instagram:grebenisancarmen for talent:carmen-grebenisan (+followers)
- account tiktok:carmengrebenisan for talent:carmen-grebenisan
- account youtube:CarmenGrebenisanLive for talent:carmen-grebenisan
- talent:carmen-grebenisan REPRESENTED_BY agency:wbt
- talent:carmen-grebenisan WORKED_WITH brand:vinted
- talent:carmen-grebenisan WORKED_WITH brand:daar
- talent:carmen-grebenisan WORKED_WITH brand:sinsay

## Entities added for referenced IDs
- brand:daar (from graph)
- brand:daar-lab-created-diamonds (from graph)
- brand:diva-tv-channel (from graph)
- brand:emag (from graph)
- brand:ludic-toys (from graph)
- brand:mastercard (from graph)
- brand:maybelline (from graph)
- brand:pantene (from graph)
- brand:paw-patrol-spin-master (from graph)
- brand:rowenta (from graph)
- brand:schwarzkopf (from graph)
- brand:sephora (from graph)
- brand:sinsay (from graph)
- brand:travel-matters-park-hyatt-maldives-hadahaa (from graph)
- brand:vinted (from graph)
- event:electric-castle-2021 (from events.csv)
- event:untold-2021 (from events.csv)
- group:groupe-seb (from graph)
- group:henkel (from graph)
- group:lpp (from graph)
- group:procter-gamble (from graph)
- group:spin-master (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
