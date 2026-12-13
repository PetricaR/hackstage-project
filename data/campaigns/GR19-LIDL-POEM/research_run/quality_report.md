# Quality report – GR19-LIDL-POEM

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:viata-de-familie-nu-e-cum-te-astepti-e-mai-tare`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 11 |
| `awards.csv` | 0 |
| `competitor_campaigns.csv` | 4 |
| `content.csv` | 2 |
| `entities.csv` | 67 |
| `events.csv` | 1 |
| `financials.csv` | 0 |
| `gaps.csv` | 4 |
| `kpis.csv` | 8 |
| `people.csv` | 8 |
| `relationships.csv` | 44 |
| `songs.csv` | 2 |
| `sources.csv` | 9 |
| `talent_brand_history.csv` | 19 |
| `talents.csv` | 2 |
| `timeline.csv` | 7 |

## CSV repairs
- none

## IDs mapped to the existing graph (6)
- `campaign:viata-de-familie-nu-e-cum-te-astepti-e-mai-tare` → `campaign:viata-de-familie-nu-e-cum-te-astepti-e-mai-tare` (campaign_key)
- `campaign:GR19-LIDL-POEM` → `campaign:viata-de-familie-nu-e-cum-te-astepti-e-mai-tare` (campaign_key)
- `agency:loops-production` → `company:loops-production` (name/alias match)
- `event:electric-castle-2019` → `festival:electric-castle` (name/alias match)
- `agency:loops-production` → `company:loops-production` (alias)
- `agency:loops` → `company:loops-production` (alias)

## Confidence downgraded to UNVERIFIED (third-party trackers) (0)
- none

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (0 notes)
- none

## Rows excluded (9) – full rows in excluded_rows.csv
- competitor_campaigns.csv: row has 10 fields, header 11
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- kpis.csv: view count replaced by the one read from the video page
- awards.csv: award not linked to this campaign or its brand/talents
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (23)
- account instagram:irinarimes for talent:irina-rimes (+followers)
- account youtube:irinarimesofficial for talent:irina-rimes
- account facebook:IrinaRimesOficial for talent:irina-rimes
- account tiktok:irinarimes for talent:irina-rimes
- talent:irina-rimes REPRESENTED_BY agency:wbt
- talent:irina-rimes WORKED_WITH brand:banca-transilvania
- talent:irina-rimes WORKED_WITH brand:lidl
- talent:irina-rimes WORKED_WITH brand:tuborg
- talent:irina-rimes WORKED_WITH brand:emag
- talent:irina-rimes WORKED_WITH brand:daar
- talent:irina-rimes WORKED_WITH brand:lego
- talent:irina-rimes WORKED_WITH brand:iqos
- talent:irina-rimes WORKED_WITH brand:spotify
- talent:irina-rimes WORKED_WITH brand:regina-maria
- talent:irina-rimes WORKED_WITH brand:zalando
- talent:irina-rimes WORKED_WITH brand:moldtelecom
- talent:irina-rimes WORKED_WITH brand:pepsi
- talent:irina-rimes WORKED_WITH brand:garnier
- account instagram:themotans for talent:the-motans (+followers)
- account youtube:UCVH4CfUtEZ6A0q2fJkOuCjw for talent:the-motans
- account facebook:themotans for talent:the-motans
- account tiktok:themotans for talent:the-motans
- talent:the-motans REPRESENTED_BY agency:wbt

## Entities added for referenced IDs
- agency:wbt (from graph)
- brand:banca-transilvania (from graph)
- brand:daar (from graph)
- brand:emag (from graph)
- brand:garnier (from graph)
- brand:iqos (from graph)
- brand:lego (from graph)
- brand:moldtelecom (from graph)
- brand:pepsi (from graph)
- brand:regina-maria (from graph)
- brand:spotify (from graph)
- brand:tuborg (from graph)
- brand:zalando (from graph)
- group:banca-transilvania-group (from graph)
- group:carlsberg-group (from graph)
- group:daar (from graph)
- group:l-oreal (from graph)
- group:pepsico (from graph)
- group:philip-morris-international (from graph)
- group:spotify (from graph)
- market:ro (standard market)
- song:lidl-povesti-in-timp-mashup (from songs.csv)

## Referenced IDs not found anywhere (need a manual check)
- market:si
