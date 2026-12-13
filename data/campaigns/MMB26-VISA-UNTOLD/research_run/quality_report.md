# Quality report – MMB26-VISA-UNTOLD

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:untold-creators-by-visa-from-first-step-to-mainstage`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 6 |
| `awards.csv` | 2 |
| `competitor_campaigns.csv` | 2 |
| `content.csv` | 8 |
| `entities.csv` | 49 |
| `events.csv` | 3 |
| `financials.csv` | 1 |
| `gaps.csv` | 3 |
| `kpis.csv` | 11 |
| `people.csv` | 2 |
| `relationships.csv` | 25 |
| `songs.csv` | 1 |
| `sources.csv` | 5 |
| `talent_brand_history.csv` | 3 |
| `talents.csv` | 8 |
| `timeline.csv` | 5 |

## CSV repairs
- none

## IDs mapped to the existing graph (7)
- `campaign:MMB26-VISA-UNTOLD` → `campaign:untold-creators-by-visa-from-first-step-to-mainstage` (campaign_key)
- `campaign:untold-creators-by-visa-from-first-step-to-mainstage` → `campaign:untold-creators-by-visa-from-first-step-to-mainstage` (campaign_key)
- `brand:unicredit` → `brand:unicredit-bank` (name/alias match)
- `talent:rares` → `talent:rares-maris` (name/alias match)
- `company:overground-music` → `unclear:overground-music` (existing unclear: node)
- `agency:ironic-distors` → `unclear:ironic-distors` (existing unclear: node)
- `agency:zbor` → `unclear:zbor` (existing unclear: node)

## Confidence downgraded to UNVERIFIED (third-party trackers) (1)
- entities.csv: talent:ashpot (https://music.youtube.com/search?q=%232025creators)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (15 notes)
- `content:yt-sasac-mix`: date UNKNOWN → 2026-05-29
- `content:yt-sima-mix`: date UNKNOWN → 2026-05-28
- `content:yt-lorenzio-mix`: date UNKNOWN → 2026-05-28
- CHECK `content:yt-lorenzio-mix`: "AFTERMATH - UNTOLD CREATORS BY VISA MIX 2026" does not name `talent:lorenzio` in its title, description or channel; probably another performer
- `content:yt-gome-untold`: date 2025-09-01 → 2025-09-05
- `content:yt-belle-live`: date 2025-10-01 → 2025-10-03
- CHECK `talent:marius-moga` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:goldcher` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:george-hora` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:ag-swifty` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:gome` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:belle` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:sasac` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:sima` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:lorenzio` PARTICIPATED_IN: not in the official MMB credit line, needs its own source

## Rows excluded (61) – full rows in excluded_rows.csv
- events.csv: event not part of this campaign (e.g. award gala)
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: award edge without a row in awards.csv
- awards.csv: award not linked to this campaign or its brand/talents
- awards.csv: award not linked to this campaign or its brand/talents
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
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (7)
- account youtube:belle_music for talent:belle
- account spotify:goldcher for talent:goldcher
- account instagram:i_am_gome for talent:gome
- account tiktok:mariusmoga for talent:marius-moga
- account instagram:iammariusmoga for talent:marius-moga (+followers)
- talent:marius-moga WORKED_WITH brand:dedeman
- talent:marius-moga WORKED_WITH brand:rospin

## Entities added for referenced IDs
- award:mmb-2026-shortlist (from graph)
- award:mmb-2026-silver (from graph)
- brand:dedeman (from graph)
- brand:rospin (from graph)
- event:creators-closing-party-2025 (from graph)
- group:erste-group (from graph)
- song:goldcher-irina-rimes-dudadu-flip (from graph)
- talent:cojo (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
