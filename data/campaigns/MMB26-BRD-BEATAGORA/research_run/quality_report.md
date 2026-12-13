# Quality report – MMB26-BRD-BEATAGORA

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:beatagora`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 3 |
| `awards.csv` | 2 |
| `competitor_campaigns.csv` | 2 |
| `content.csv` | 1 |
| `entities.csv` | 44 |
| `events.csv` | 2 |
| `financials.csv` | 4 |
| `gaps.csv` | 4 |
| `kpis.csv` | 8 |
| `people.csv` | 4 |
| `relationships.csv` | 39 |
| `songs.csv` | 2 |
| `sources.csv` | 8 |
| `talent_brand_history.csv` | 1 |
| `talents.csv` | 17 |
| `timeline.csv` | 8 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:beatagora` → `campaign:beatagora` (campaign_key)
- `campaign:MMB26-BRD-BEATAGORA` → `campaign:beatagora` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (0)
- none

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (21 notes)
- `content:yt-7j_nf249py8`: date UNKNOWN → 2026-09-04
- CHECK `content:yt-7j_nf249py8`: uploaded by "Televiziunea Adolescentilor", not a channel of this campaign's brand, talents or label
- CHECK `agency:glitch` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `company:decoristic` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `talent:zoli-toth` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:andrei-ilie` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:sorin-tanase` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:bubu-cernea` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:marcel-moldovan` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:claudiu-purcarin` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:cezar-popescu` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:cristian-comaroni` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:alex-zamfir` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:marius-pop` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:mihai-tacoi` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:zennyth` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:flight` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:radu-lestat` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:marin-dorian` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:pop-tobias` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:hints-botond` PARTICIPATED_IN: not in the official MMB credit line, needs its own source

## Rows excluded (5) – full rows in excluded_rows.csv
- events.csv: award show/gala, not a campaign event
- relationships.csv: edge of an excluded person/event/song/content item
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (4)
- account instagram:bubucernea for talent:bubu-cernea
- account tiktok:bubucernea for talent:bubu-cernea
- talent:bubu-cernea REPRESENTED_BY agency:influence-room
- account apple_music:UNKNOWN for talent:zennyth

## Entities added for referenced IDs
- agency:influence-room (from graph)
- market:ro (standard market)

## Referenced IDs not found anywhere (need a manual check)
- none
