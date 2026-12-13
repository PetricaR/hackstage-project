# Quality report – MMB26-UNICREDIT-ECHOES

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:echoes-a-drum-and-bass-writing-camp`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 1 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 6 |
| `entities.csv` | 53 |
| `events.csv` | 3 |
| `financials.csv` | 0 |
| `gaps.csv` | 4 |
| `kpis.csv` | 6 |
| `people.csv` | 3 |
| `relationships.csv` | 43 |
| `songs.csv` | 8 |
| `sources.csv` | 73 |
| `talent_brand_history.csv` | 1 |
| `talents.csv` | 18 |
| `timeline.csv` | 9 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:echoes-a-drum-and-bass-writing-camp` → `campaign:echoes-a-drum-and-bass-writing-camp` (campaign_key)
- `campaign:MMB26-UNICREDIT-ECHOES` → `campaign:echoes-a-drum-and-bass-writing-camp` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (5)
- entities.csv: talent:blocksberg (https://www.viberate.com/artist/bianca-blocksberg/)
- sources.csv: 28 (https://advancedscrobblestats.com/artist/3cf7234e-a7fc-47f4-)
- sources.csv: 84 (https://soundcharts.com/en/artist/eb238177-ec4c-480b-bf62-e5)
- sources.csv: 94 (https://www.viberate.com/artist/bianca-blocksberg/)
- talents.csv: talent:blocksberg (https://www.viberate.com/artist/bianca-blocksberg/)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (28 notes)
- `content:yt-Fqk7JUJs9Gw`: date UNKNOWN → 2026-06-11
- `content:yt-AMgVHA-aYWs`: date UNKNOWN → 2025-09-01
- `content:yt-ug_DvuLod00`: date UNKNOWN → 2025-10-08
- `content:yt-qC40TxEn6o4`: date UNKNOWN → 2026-08-28
- `content:yt-dfuYdSF2nNM`: date UNKNOWN → 2023-07-02
- CHECK `content:yt-dfuYdSF2nNM`: uploaded by "The North Quarter", not a channel of this campaign's brand, talents or label
- CHECK `agency:overskin` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `agency:creative-collaborations` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `company:alter-acoustic-studios` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `company:casa-din-vale` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `talent:sub-liminal` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:azotix` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:blocksberg` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:hugh-hardie` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:unglued` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:flava-d` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:degs` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:charlotte-x` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:souldrip` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:javeon` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:t-man` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:satl` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:tian` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:nelu` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:bogdvn` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:cosmo` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:moxu` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:mihaiul` PARTICIPATED_IN: not in the official MMB credit line, needs its own source

## Rows excluded (22) – full rows in excluded_rows.csv
- financials.csv: financial item without a value
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- talents.csv: talent not part of this campaign (context only)
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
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

## Added from the graph (0)
- none

## Entities added for referenced IDs
- none

## Referenced IDs not found anywhere (need a manual check)
- none
