# Quality report – GR22-HBOMAX-IRINA

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:irina-rimes-pe-drumul-meu-documentary-miniseries`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 9 |
| `awards.csv` | 0 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 5 |
| `entities.csv` | 51 |
| `events.csv` | 0 |
| `financials.csv` | 1 |
| `gaps.csv` | 5 |
| `kpis.csv` | 2 |
| `people.csv` | 12 |
| `relationships.csv` | 42 |
| `songs.csv` | 1 |
| `sources.csv` | 10 |
| `talent_brand_history.csv` | 10 |
| `talents.csv` | 8 |
| `timeline.csv` | 6 |

## CSV repairs
- none

## IDs mapped to the existing graph (1)
- `campaign:GR22-HBOMAX-IRINA` → `campaign:irina-rimes-pe-drumul-meu-documentary-miniseries` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (0)
- none

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (6 notes)
- `content:youtube-trailer-pe-drumul-meu-alt`: date 2022-05-19 → 2023-03-15
- CHECK `content:youtube-trailer-pe-drumul-meu-alt`: "Irina Rimes On My Way (2022)   Serial TV" is from 2023-03-15, far from the date given; probably another video
- CHECK `content:youtube-trailer-pe-drumul-meu-alt`: uploaded by "Telecinemateca la tine acasa", not a channel of this campaign's brand, talents or label
- `content:youtube-trailer-pe-drumul-meu-alt2`: date 2022-05-19 → 2022-06-16
- CHECK `content:youtube-trailer-pe-drumul-meu-alt2`: uploaded by "Adevărul", not a channel of this campaign's brand, talents or label
- `content:youtube-ep1-pe-drumul-meu`: date 2022-06-03 → 2022-05-23

## Rows excluded (58) – full rows in excluded_rows.csv
- entities.csv: row has 16 fields, header 17
- sources.csv: row has 12 fields, header 10
- sources.csv: row has 11 fields, header 10
- sources.csv: row has 11 fields, header 10
- financials.csv: company turnover/profit, not a campaign financial
- financials.csv: company turnover/profit, not a campaign financial
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- events.csv: event not part of this campaign (e.g. award gala)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: edge of an excluded person/event/song/content item
- relationships.csv: Global Records is the label, not the management agency
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (15)
- account instagram:irinarimes for talent:irina-rimes (+followers)
- account tiktok:irinarimes for talent:irina-rimes
- account youtube:irinarimesofficial for talent:irina-rimes
- talent:irina-rimes REPRESENTED_BY agency:wbt
- talent:irina-rimes WORKED_WITH brand:banca-transilvania
- talent:irina-rimes WORKED_WITH brand:iqos
- talent:irina-rimes WORKED_WITH brand:burn-energy
- talent:irina-rimes WORKED_WITH brand:daar-lab-created-diamonds
- talent:irina-rimes WORKED_WITH brand:emag
- talent:irina-rimes WORKED_WITH brand:lego
- account instagram:themotans for talent:the-motans (+followers)
- account tiktok:themotans for talent:the-motans
- account youtube:themotansofficial for talent:the-motans
- talent:the-motans REPRESENTED_BY agency:wbt
- talent:the-motans SIGNED_TO company:global-records

## Entities added for referenced IDs
- agency:wbt (from graph)
- brand:banca-transilvania (from graph)
- brand:burn-energy (from graph)
- brand:daar-lab-created-diamonds (from graph)
- brand:emag (from graph)
- brand:iqos (from graph)
- brand:lego (from graph)
- group:carlsberg-group (from graph)
- group:monster-beverage (from graph)
- group:philip-morris-international (from graph)
- group:schwarz-group (from graph)
- person:cristi-ochiu (from people.csv)
- person:valeria-vdovii (from people.csv)
- talent:the-motans (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
