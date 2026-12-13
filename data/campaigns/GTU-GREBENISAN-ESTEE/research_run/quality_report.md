# Quality report – GTU-GREBENISAN-ESTEE

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:carmen-grebenisan-x-estee-lauder`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 4 |
| `awards.csv` | 0 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 4 |
| `entities.csv` | 27 |
| `events.csv` | 0 |
| `financials.csv` | 0 |
| `gaps.csv` | 3 |
| `kpis.csv` | 0 |
| `people.csv` | 1 |
| `relationships.csv` | 20 |
| `songs.csv` | 0 |
| `sources.csv` | 12 |
| `talent_brand_history.csv` | 9 |
| `talents.csv` | 1 |
| `timeline.csv` | 9 |

## CSV repairs
- none

## IDs mapped to the existing graph (3)
- `campaign:carmen-grebenisan-x-estee-lauder` → `campaign:carmen-grebenisan-x-estee-lauder` (campaign_key)
- `campaign:GTU-GREBENISAN-ESTEE` → `campaign:carmen-grebenisan-x-estee-lauder` (campaign_key)
- `brand:l-oreal` → `brand:loreal-paris` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (5)
- entities.csv: market:ro (https://www.google.com/search?q=time+in+Romania)
- relationships.csv: talent:carmen-grebenisan (https://www.influencer-hero.com/blogs/top-romanian-instagram)
- relationships.csv: talent:carmen-grebenisan (https://www.famousbirthdays.com/people/carmen-grebenisan.htm)
- sources.csv: 47 (https://www.famousbirthdays.com/people/carmen-grebenisan.htm)
- sources.csv: 49 (https://www.influencer-hero.com/blogs/top-romanian-instagram)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (2 notes)
- `content:youtube-te908qpyaJE`: date 2025-05 → 2025-05-14
- CHECK `content:youtube-te908qpyaJE`: uploaded by "SORE MIHALACHE", not a channel of this campaign's brand, talents or label

## Rows excluded (20) – full rows in excluded_rows.csv
- entities.csv: row has 18 fields, header 17
- timeline.csv: row has 8 fields, header 7
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- people.csv: person with no role in this campaign
- people.csv: person with no role in this campaign
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: edge of an excluded person/event/song/content item
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (8)
- account instagram:grebenisancarmen for talent:carmen-grebenisan (+followers)
- account youtube:Carmen-Grebenisan for talent:carmen-grebenisan
- account facebook:grebenisancarmen for talent:carmen-grebenisan
- account tiktok:carmengrebenisan for talent:carmen-grebenisan
- talent:carmen-grebenisan WORKED_WITH brand:daar
- talent:carmen-grebenisan WORKED_WITH brand:revolut
- talent:carmen-grebenisan WORKED_WITH brand:pantene
- talent:carmen-grebenisan WORKED_WITH brand:rowenta

## Entities added for referenced IDs
- brand:daar (from graph)
- brand:pantene (from graph)
- brand:revolut (from graph)
- brand:rowenta (from graph)
- group:daar (from graph)
- group:groupe-seb (from graph)
- group:procter-gamble (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
