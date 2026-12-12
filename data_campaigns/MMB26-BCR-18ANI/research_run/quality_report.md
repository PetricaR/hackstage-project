# Quality report – MMB26-BCR-18ANI

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:18-ani-the-parents-anthem-sung-for-their-kids`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 2 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 2 |
| `content.csv` | 3 |
| `entities.csv` | 26 |
| `events.csv` | 1 |
| `financials.csv` | 0 |
| `gaps.csv` | 3 |
| `kpis.csv` | 5 |
| `people.csv` | 1 |
| `relationships.csv` | 22 |
| `songs.csv` | 2 |
| `sources.csv` | 5 |
| `talent_brand_history.csv` | 1 |
| `talents.csv` | 2 |
| `timeline.csv` | 2 |

## CSV repairs
- none

## IDs mapped to the existing graph (8)
- `campaign:MMB26-BCR-18ANI` → `campaign:18-ani-the-parents-anthem-sung-for-their-kids` (campaign_key)
- `event:beach-please-2026` → `festival:beach-please` (name/alias match)
- `unclear:grf` → `agency:grf` (unclear prefix, typed from entity_type)
- `unclear:zbor` → `company:zbor` (unclear prefix, typed from entity_type)
- `unclear:dan-opris` → `person:dan-opris` (unclear prefix, typed from entity_type)
- `unclear:ironic-distors` → `person:ironic-distors` (unclear prefix, typed from entity_type)
- `unclear:vama-veche` → `company:vama-veche` (unclear prefix, typed from entity_type)
- `unclear:vama-veche` → `talent:vama-veche` (alias)

## Confidence downgraded to UNVERIFIED (third-party trackers) (0)
- none

## YouTube pages read ("CHECK" needs a manual look) (4 notes)
- `content:youtube-generatii-music-video`: date 2025-12-16 → 2025-12-17
- `content:youtube-generatii-lyrics`: date UNKNOWN → 2025-12-15
- `content:youtube-vorbeste-lumea-segment`: date UNKNOWN → 2026-02-02
- CHECK `content:youtube-vorbeste-lumea-segment`: uploaded by "Vorbește Lumea", not a channel of this campaign's brand, talents or label

## Rows excluded (11) – full rows in excluded_rows.csv
- financials.csv: financial item without a value
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- relationships.csv: talent not part of this campaign (context only)
- awards.csv: MMB award of another campaign (not in the official list for this one)
- relationships.csv: award edge without a row in awards.csv
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (0)
- none

## Entities added for referenced IDs
- group:raiffeisen-bank-international (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
