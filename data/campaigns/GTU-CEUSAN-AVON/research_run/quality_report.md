# Quality report – GTU-CEUSAN-AVON

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:alina-ceusan-x-avon`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 5 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 3 |
| `content.csv` | 1 |
| `entities.csv` | 47 |
| `events.csv` | 2 |
| `financials.csv` | 2 |
| `gaps.csv` | 3 |
| `kpis.csv` | 2 |
| `people.csv` | 4 |
| `relationships.csv` | 28 |
| `songs.csv` | 0 |
| `sources.csv` | 6 |
| `talent_brand_history.csv` | 21 |
| `talents.csv` | 2 |
| `timeline.csv` | 7 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:GTU-CEUSAN-AVON` → `campaign:alina-ceusan-x-avon` (campaign_key)
- `event:untold-2019` → `festival:untold` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (0)
- none

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (0 notes)
- none

## Rows excluded (8) – full rows in excluded_rows.csv
- financials.csv: company turnover/profit, not a campaign financial
- songs.csv: song not linked to this campaign (artist catalogue)
- kpis.csv: view count replaced by the one read from the video page
- awards.csv: award not linked to this campaign or its brand/talents
- relationships.csv: Global Records is the label, not the management agency
- relationships.csv: edge to an account that is not in accounts.csv (replaced by the graph account)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (15)
- account instagram:alinaceusan for talent:alina-ceusan (+followers)
- account tiktok:alinaceusan for talent:alina-ceusan
- account youtube:aceusan for talent:alina-ceusan
- talent:alina-ceusan WORKED_WITH brand:emag
- talent:alina-ceusan WORKED_WITH brand:paw-patrol-spin-master
- talent:alina-ceusan WORKED_WITH brand:diva-tv-channel
- talent:alina-ceusan WORKED_WITH brand:rowenta
- talent:alina-ceusan WORKED_WITH brand:motivi
- talent:alina-ceusan WORKED_WITH brand:handm
- talent:alina-ceusan WORKED_WITH brand:sephora
- talent:alina-ceusan WORKED_WITH brand:schwarzkopf
- talent:alina-ceusan WORKED_WITH brand:mac-cosmetics
- talent:alina-ceusan WORKED_WITH brand:daar-lab-created-diamonds
- talent:alina-ceusan WORKED_WITH brand:mastercard
- talent:alina-ceusan WORKED_WITH brand:pantene

## Entities added for referenced IDs
- brand:daar-lab-created-diamonds (from graph)
- brand:diva-tv-channel (from graph)
- brand:emag (from graph)
- brand:handm (from graph)
- brand:mastercard (from graph)
- brand:pantene (from graph)
- brand:paw-patrol-spin-master (from graph)
- brand:rowenta (from graph)
- brand:schwarzkopf (from graph)
- group:groupe-seb (from graph)
- group:h-m-group (from graph)
- group:henkel (from graph)
- group:l-oreal (from graph)
- group:lvmh (from graph)
- group:procter-gamble (from graph)
- group:spin-master (from graph)
- group:the-estee-lauder-companies (from graph)
- person:roxana-minea (from people.csv)

## Referenced IDs not found anywhere (need a manual check)
- none
