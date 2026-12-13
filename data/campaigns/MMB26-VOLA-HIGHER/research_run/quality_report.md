# Quality report – MMB26-VOLA-HIGHER

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:higher-standards`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 4 |
| `awards.csv` | 3 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 3 |
| `entities.csv` | 46 |
| `events.csv` | 0 |
| `financials.csv` | 1 |
| `gaps.csv` | 4 |
| `kpis.csv` | 3 |
| `people.csv` | 24 |
| `relationships.csv` | 29 |
| `songs.csv` | 1 |
| `sources.csv` | 5 |
| `talent_brand_history.csv` | 3 |
| `talents.csv` | 2 |
| `timeline.csv` | 5 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:MMB26-VOLA-HIGHER` → `campaign:higher-standards` (campaign_key)
- `campaign:higher-standards` → `campaign:higher-standards` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (0)
- none

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (6 notes)
- `content:youtube:dancing-and-falling`: date 2019 → 2019-02-02
- `content:youtube:gold`: date UNKNOWN → 2025-02-17
- CHECK `agency:rxm-creative` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `agency:better` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `company:2029-productions` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `talent:radu-osaciuc` PARTICIPATED_IN: not in the official MMB credit line, needs its own source

## Rows excluded (18) – full rows in excluded_rows.csv
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- awards.csv: duplicate of the same MMB category
- awards.csv: duplicate of the same MMB category
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (2)
- account youtube:DimitrisBats for talent:dimitris-bats
- account apple_music:Dimitri's Bats for talent:dimitris-bats

## Entities added for referenced IDs
- person:radu-osaciuc (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
