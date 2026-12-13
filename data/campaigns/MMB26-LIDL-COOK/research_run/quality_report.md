# Quality report – MMB26-LIDL-COOK

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:let-us-cook`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 6 |
| `awards.csv` | 5 |
| `competitor_campaigns.csv` | 2 |
| `content.csv` | 6 |
| `entities.csv` | 53 |
| `events.csv` | 1 |
| `financials.csv` | 0 |
| `gaps.csv` | 4 |
| `kpis.csv` | 5 |
| `people.csv` | 20 |
| `relationships.csv` | 35 |
| `songs.csv` | 0 |
| `sources.csv` | 4 |
| `talent_brand_history.csv` | 5 |
| `talents.csv` | 7 |
| `timeline.csv` | 6 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:MMB26-LIDL-COOK` → `campaign:let-us-cook` (campaign_key)
- `campaign:let-us-cook` → `campaign:let-us-cook` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (3)
- entities.csv: talent:amy-claire (https://mocapp.net/in/amy-claire)
- relationships.csv: talent:dj-ma-ta (https://infludata.com/rankings/top-20-influencer-romania-spo)
- talents.csv: talent:amy-claire (https://mocapp.net/in/amy-claire)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (10 notes)
- `content:lidl-yt-ep2-short1`: date 2026-06-01 → 2026-06-19
- `content:lidl-yt-ep2-full`: date 2026-06-01 → 2026-06-08
- `content:lidl-yt-ep3-full`: date 2026-07-01 → 2026-07-04
- CHECK `content:coca-cola-adam-ad`: uploaded by "Chefi la furculițe", not a channel of this campaign's brand, talents or label
- CHECK `company:studioset` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `talent:dragos-neacsa` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:amy-claire` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:maria-zvinca` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:bianca-adam` PARTICIPATED_IN: not in the official MMB credit line, needs its own source
- CHECK `talent:beatheice` PARTICIPATED_IN: not in the official MMB credit line, needs its own source

## Rows excluded (9) – full rows in excluded_rows.csv
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- events.csv: event not part of this campaign (e.g. award gala)
- kpis.csv: view count replaced by the one read from the video page
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: award edge without a row in awards.csv
- relationships.csv: award edge without a row in awards.csv
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (0)
- none

## Entities added for referenced IDs
- award:mmb-2026-bronze (from awards.csv)
- award:mmb-2026-silver (from awards.csv)
- award:webstock-2026-bronze (from awards.csv)
- award:webstock-2026-nom-content (from awards.csv)
- award:webstock-2026-nom-social (from awards.csv)
- market:ro (standard market)
- person:alex-jujan (from people.csv)
- person:ana-puiu (from people.csv)
- person:andrei-popa (from people.csv)
- person:beatrice-pirtac (from people.csv)
- person:cristina-stroiu (from people.csv)
- person:denis-rusanovski (from people.csv)
- person:elena-camelia-ene (from people.csv)
- person:germina-ion (from people.csv)
- person:ioana-alexandra-dumitrescu (from people.csv)
- person:ioana-ciobanu (from people.csv)
- person:ioana-munteanu (from people.csv)
- person:lavinia-stroilescu (from people.csv)
- person:mihai-feflea (from people.csv)
- person:oana-radu (from people.csv)
- person:radu-rebei (from people.csv)
- person:raluca-ioana-nistor (from people.csv)
- person:raluca-ioanovici (from people.csv)
- person:stefan-derscariu (from people.csv)
- person:stefania-grigorescu (from people.csv)
- person:vlad-nicorici (from people.csv)

## Referenced IDs not found anywhere (need a manual check)
- none
