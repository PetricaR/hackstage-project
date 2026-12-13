# Quality report – MMB26-MAIB-VISA

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:maib-visa-electric-spring`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 4 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 4 |
| `content.csv` | 7 |
| `entities.csv` | 49 |
| `events.csv` | 1 |
| `financials.csv` | 2 |
| `gaps.csv` | 3 |
| `kpis.csv` | 8 |
| `people.csv` | 6 |
| `relationships.csv` | 53 |
| `songs.csv` | 0 |
| `sources.csv` | 8 |
| `talent_brand_history.csv` | 4 |
| `talents.csv` | 14 |
| `timeline.csv` | 6 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:MMB26-MAIB-VISA` → `campaign:maib-visa-electric-spring` (campaign_key)
- `campaign:maib-visa-electric-spring` → `campaign:maib-visa-electric-spring` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (5)
- entities.csv: agency:uta (https://bookingagentinfo.com/celebrity/morten/)
- entities.csv: talent:morten (https://bookingagentinfo.com/celebrity/morten/)
- relationships.csv: talent:morten (https://bookingagentinfo.com/celebrity/morten/)
- sources.csv: source_109 (https://bookingagentinfo.com/celebrity/andrew-rayel/)
- talents.csv: talent:morten (https://bookingagentinfo.com/celebrity/morten/)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (24 notes)
- `content:youtube-8pYfju7nPI4`: date 2026-01-01 → 2026-01-21
- `content:youtube-tMY4jPBbDwI`: date 2026-01-01 → 2026-01-12
- `content:youtube-dyDhAZUy7RE`: date 2026-03-07 → 2026-03-11
- CHECK `content:youtube-dyDhAZUy7RE`: uploaded by "WorldMixNation", not a channel of this campaign's brand, talents or label
- `content:youtube-qMK8A243W2g`: date 2026-03-03 → 2026-03-02
- `content:youtube-xI6DY-3VLhY`: date 2026-02-18 → 2025-02-17
- CHECK `content:youtube-xI6DY-3VLhY`: "Memory Loss Presents: ARCADIA 002 | Progressive House | Melodic House & Techno [Live DJ Set]" is from 2025-02-17, far from the date given; probably another video
- CHECK `content:youtube-xI6DY-3VLhY`: uploaded by "Memory Loss Music", not a channel of this campaign's brand, talents or label
- `content:youtube-Q_GYt6gqYCs`: date 2025-03-01 → 2025-03-02
- CHECK `company:bisconcert` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `talent:morten` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:andrew-rayel` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:youna` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:taly-shum` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:anil-aras` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:magic-flowers` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:mishy` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:skyweep` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:mavrin` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:terra-blvck` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:od-slash` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:moushie` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:flade` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:cats` PARTICIPATED_IN: not in the official MMB credit line, needs its own source

## Rows excluded (37) – full rows in excluded_rows.csv
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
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
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (4)
- account instagram:andrew_rayel for talent:andrew-rayel
- account youtube:AndrewRayel for talent:andrew-rayel
- account instagram:mortenofficial for talent:morten
- account instagram:younamusic for talent:youna

## Entities added for referenced IDs
- none

## Referenced IDs not found anywhere (need a manual check)
- none
