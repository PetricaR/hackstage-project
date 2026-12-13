# Quality report – MMB26-COKE-TWIST

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:when-one-twist-isnt-enough`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 5 |
| `awards.csv` | 3 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 0 |
| `entities.csv` | 43 |
| `events.csv` | 0 |
| `financials.csv` | 0 |
| `gaps.csv` | 3 |
| `kpis.csv` | 0 |
| `people.csv` | 20 |
| `relationships.csv` | 66 |
| `songs.csv` | 0 |
| `sources.csv` | 8 |
| `talent_brand_history.csv` | 4 |
| `talents.csv` | 1 |
| `timeline.csv` | 6 |

## CSV repairs
- none

## IDs mapped to the existing graph (5)
- `campaign:when-one-twist-isnt-enough` → `campaign:when-one-twist-isnt-enough` (campaign_key)
- `campaign:MMB26-COKE-TWIST` → `campaign:when-one-twist-isnt-enough` (campaign_key)
- `campaign:wizz-away` → `campaign:wizz-away-a-summer-anthem-with-a-boarding-pass` (name/alias match)
- `campaign:setting-the-tone` → `campaign:setting-the-tone-season-after-season` (name/alias match)
- `campaign:avon-color-up` → `campaign:color-up-your-summer-look` (name/alias match)

## Confidence downgraded to UNVERIFIED (third-party trackers) (1)
- songs.csv: song:rares-azi-pot-sa-mor-fericit youtube_url removed, not a valid link (https://www.youtube.com/channel/UC0fFhAcvNI5cRgZODXN_29Q?app)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (2 notes)
- CHECK `agency:essence-mediacom` CREDITED_ON: not in the official MMB credit line, needs its own source
- CHECK `agency:ogilvy-romania` CREDITED_ON: not in the official MMB credit line, needs its own source

## Rows excluded (65) – full rows in excluded_rows.csv
- financials.csv: money attached to a talent/person, not to the campaign
- kpis.csv: KPI sourced from a profile/channel page, not from the campaign
- events.csv: event not part of this campaign (e.g. award gala)
- content.csv: profile/channel URL, not an individual content item
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- relationships.csv: relationship belongs to another campaign
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- awards.csv: MMB award of another campaign (not in the official list for this one)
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

## Added from the graph (7)
- account instagram:raresmaris for talent:rares-maris (+followers)
- account youtube:UC0fFhAcvNI5cRgZODXN_29Q for talent:rares-maris
- account facebook:Raresmarisdarian for talent:rares-maris
- account tiktok:marisrares for talent:rares-maris
- account spotify:rareș for talent:rares-maris
- talent:rares-maris REPRESENTED_BY agency:wbt
- talent:rares-maris WORKED_WITH brand:the-coca-cola-company

## Entities added for referenced IDs
- agency:wbt (from graph)
- brand:the-coca-cola-company (from graph)
- person:adriana-lungu (from graph)
- person:alexandra-cotfas (from graph)
- person:alexandru-lacatusu (from graph)
- person:andra-balan (from graph)
- person:andreea-cindea (from graph)
- person:andreea-mitrica (from graph)
- person:andrei-mihailescu (from graph)
- person:bogdan-teodorescu (from graph)
- person:denissa-mic (from graph)
- person:elena-balan (from graph)
- person:georgiana-lungu (from graph)
- person:irina-matei (from graph)
- person:iuliana-nedelcu (from graph)
- person:laura-serban (from graph)
- person:madalina-patachia (from graph)
- person:mihaela-craciunescu (from graph)
- person:mihaela-nita (from graph)
- person:octavian-aftanasa (from graph)
- person:sonia-ardelean (from graph)
- person:tatiana-grigorescu (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
