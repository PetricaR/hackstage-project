# Quality report – IG26-BT-INCEPUTURI

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:sustinem-cele-mai-grele-inceputuri`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 4 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 0 |
| `content.csv` | 5 |
| `entities.csv` | 47 |
| `events.csv` | 1 |
| `financials.csv` | 2 |
| `gaps.csv` | 4 |
| `kpis.csv` | 5 |
| `people.csv` | 6 |
| `relationships.csv` | 20 |
| `songs.csv` | 0 |
| `sources.csv` | 5 |
| `talent_brand_history.csv` | 21 |
| `talents.csv` | 1 |
| `timeline.csv` | 3 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:IG26-BT-INCEPUTURI` → `campaign:sustinem-cele-mai-grele-inceputuri` (campaign_key)
- `campaign:sustinem-cele-mai-grele-inceputuri` → `campaign:sustinem-cele-mai-grele-inceputuri` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (3)
- relationships.csv: talent:alina-ceusan (https://creatodex.com/en/alinaceusan)
- sources.csv: 5 (https://creatodex.com/en/alinaceusan)
- talents.csv: talent:alina-ceusan (https://creatodex.com/en/alinaceusan)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (3 notes)
- `content:youtube-foreo-2018`: date 2018-04-01 → 2018-04-15
- `content:youtube-motivi-elle-2019`: date 2019-04-01 → 2019-03-25
- `content:youtube-maldives-2022`: date 2022-10-01 → 2022-10-21

## Rows excluded (5) – full rows in excluded_rows.csv
- relationships.csv: edge to an account that is not in accounts.csv (replaced by the graph account)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (18)
- account instagram:alinaceusan for talent:alina-ceusan (+followers)
- account youtube:aceusan for talent:alina-ceusan
- account facebook:alina.ceusan for talent:alina-ceusan
- account tiktok:alinaceusan for talent:alina-ceusan
- talent:alina-ceusan WORKED_WITH brand:ludic-toys
- talent:alina-ceusan WORKED_WITH brand:diva-tv-channel
- talent:alina-ceusan WORKED_WITH brand:handm
- talent:alina-ceusan WORKED_WITH brand:mac-cosmetics
- talent:alina-ceusan WORKED_WITH brand:mastercard
- talent:alina-ceusan WORKED_WITH brand:maybelline
- talent:alina-ceusan WORKED_WITH brand:paw-patrol-spin-master
- talent:alina-ceusan WORKED_WITH brand:rowenta
- talent:alina-ceusan WORKED_WITH brand:schwarzkopf
- talent:alina-ceusan WORKED_WITH brand:sephora
- talent:alina-ceusan WORKED_WITH brand:emag
- talent:alina-ceusan WORKED_WITH brand:pantene
- talent:alina-ceusan WORKED_WITH brand:salvati-copiii-romania
- talent:alina-ceusan WORKED_WITH brand:bioderma

## Entities added for referenced IDs
- brand:bioderma (from graph)
- brand:diva-tv-channel (from graph)
- brand:emag (from graph)
- brand:handm (from graph)
- brand:ludic-toys (from graph)
- brand:mac-cosmetics (from graph)
- brand:maybelline (from graph)
- brand:pantene (from graph)
- brand:paw-patrol-spin-master (from graph)
- brand:rowenta (from graph)
- brand:schwarzkopf (from graph)
- brand:sephora (from graph)
- group:groupe-seb (from graph)
- group:h-m-group (from graph)
- group:henkel (from graph)
- group:l-oreal (from graph)
- group:lvmh (from graph)
- group:mastercard-inc (from graph)
- group:naos (from graph)
- group:procter-gamble (from graph)
- group:spin-master (from graph)
- group:the-estee-lauder-companies (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
