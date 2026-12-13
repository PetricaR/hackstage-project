# Quality report – MMB26-BCR-18ANI

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:18-ani-the-parents-anthem-sung-for-their-kids`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 3 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 2 |
| `content.csv` | 3 |
| `entities.csv` | 26 |
| `events.csv` | 1 |
| `financials.csv` | 0 |
| `gaps.csv` | 3 |
| `kpis.csv` | 5 |
| `people.csv` | 1 |
| `relationships.csv` | 25 |
| `songs.csv` | 2 |
| `sources.csv` | 5 |
| `talent_brand_history.csv` | 3 |
| `talents.csv` | 2 |
| `timeline.csv` | 2 |

## CSV repairs
- none

## IDs mapped to the existing graph (4)
- `campaign:18-ani-the-parents-anthem-sung-for-their-kids` → `campaign:18-ani-the-parents-anthem-sung-for-their-kids` (campaign_key)
- `campaign:MMB26-BCR-18ANI` → `campaign:18-ani-the-parents-anthem-sung-for-their-kids` (campaign_key)
- `event:beach-please-2026` → `festival:beach-please` (name/alias match)
- `campaign:untold-card-2024` → `campaign:untold-digital-and-physical-card` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (0)
- none

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (4 notes)
- `content:youtube-generatii-music-video`: date 2025-12-16 → 2025-12-17
- `content:youtube-generatii-lyrics`: date UNKNOWN → 2025-12-15
- `content:youtube-vorbeste-lumea-segment`: date UNKNOWN → 2026-02-02
- CHECK `content:youtube-vorbeste-lumea-segment`: uploaded by "Vorbește Lumea", not a channel of this campaign's brand, talents or label

## Rows excluded (10) – full rows in excluded_rows.csv
- financials.csv: financial item without a value
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- awards.csv: MMB award of another campaign (not in the official list for this one)
- relationships.csv: award edge without a row in awards.csv
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (6)
- account youtube:Cojo10KYU for talent:cojo
- talent:cojo REPRESENTED_BY company:10kyu-studios
- talent:cojo WORKED_WITH brand:bcr
- account youtube:TudorChirilaOnline for talent:tudor-chirila
- account tiktok:tudorchirilauoficial for talent:tudor-chirila
- talent:tudor-chirila WORKED_WITH brand:bcr

## Entities added for referenced IDs
- group:raiffeisen-bank-international (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
