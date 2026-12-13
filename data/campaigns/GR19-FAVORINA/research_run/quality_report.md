# Quality report – GR19-FAVORINA

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:de-azi-paaaana-de-craciun-favorina-christmas`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 3 |
| `awards.csv` | 0 |
| `competitor_campaigns.csv` | 2 |
| `content.csv` | 1 |
| `entities.csv` | 25 |
| `events.csv` | 1 |
| `financials.csv` | 0 |
| `gaps.csv` | 3 |
| `kpis.csv` | 2 |
| `people.csv` | 2 |
| `relationships.csv` | 28 |
| `songs.csv` | 1 |
| `sources.csv` | 5 |
| `talent_brand_history.csv` | 2 |
| `talents.csv` | 3 |
| `timeline.csv` | 5 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:GR19-FAVORINA` → `campaign:de-azi-paaaana-de-craciun-favorina-christmas` (campaign_key)
- `talent:alex-cotoi` → `talent:sickotoy` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (0)
- none

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (0 notes)
- none

## Rows excluded (6) – full rows in excluded_rows.csv
- sources.csv: row has 11 fields, header 10
- financials.csv: financial item without a value
- kpis.csv: view count replaced by the one read from the video page
- awards.csv: award not linked to this campaign or its brand/talents
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (3)
- account instagram:delia for talent:delia (+followers)
- talent:delia REPRESENTED_BY agency:wbt
- talent:sickotoy REPRESENTED_BY agency:wbt

## Entities added for referenced IDs
- agency:wbt (from graph)
- brand:lidl (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
