# Quality report – GTU-RUSU-ARDEALUL

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:ionut-rusu-x-pate-ardealul`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 4 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 5 |
| `entities.csv` | 24 |
| `events.csv` | 0 |
| `financials.csv` | 1 |
| `gaps.csv` | 3 |
| `kpis.csv` | 7 |
| `people.csv` | 3 |
| `relationships.csv` | 19 |
| `songs.csv` | 1 |
| `sources.csv` | 7 |
| `talent_brand_history.csv` | 3 |
| `talents.csv` | 1 |
| `timeline.csv` | 7 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:ionut-rusu-x-pate-ardealul` → `campaign:ionut-rusu-x-pate-ardealul` (campaign_key)
- `campaign:GTU-RUSU-ARDEALUL` → `campaign:ionut-rusu-x-pate-ardealul` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (0)
- none

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (4 notes)
- `content:youtube:prxaf2uf9s`: date 2020-08 → 2020-08-02
- `content:youtube:jddn0lyw5ma`: date 2020-08 → 2020-08-04
- `content:youtube:kpritwqaf3a`: date 2020-08 → 2020-08-04
- `content:youtube:tw1gdsuofcg`: date 2020-08 → 2020-08-18

## Rows excluded (10) – full rows in excluded_rows.csv
- relationships.csv: row has 11 fields, header 12
- relationships.csv: row has 11 fields, header 12
- relationships.csv: row has 11 fields, header 12
- relationships.csv: row has 11 fields, header 12
- relationships.csv: row has 11 fields, header 12
- relationships.csv: row has 11 fields, header 12
- events.csv: event not part of this campaign (e.g. award gala)
- awards.csv: award not linked to this campaign or its brand/talents
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (5)
- account instagram:ionutrusu for talent:ionut-rusu
- account youtube:UCFNRjNWYjtahdVoxMzaXKNw for talent:ionut-rusu
- account facebook:Ionut.Rusu.Comedy for talent:ionut-rusu
- account tiktok:ionutrusu for talent:ionut-rusu
- talent:ionut-rusu REPRESENTED_BY agency:wbt

## Entities added for referenced IDs
- song:fainosag-jingle (from songs.csv)

## Referenced IDs not found anywhere (need a manual check)
- none
