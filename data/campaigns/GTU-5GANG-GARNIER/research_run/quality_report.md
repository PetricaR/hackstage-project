# Quality report – GTU-5GANG-GARNIER

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:5gang-x-garnier-x-graure`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 9 |
| `awards.csv` | 0 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 2 |
| `entities.csv` | 38 |
| `events.csv` | 0 |
| `financials.csv` | 0 |
| `gaps.csv` | 4 |
| `kpis.csv` | 2 |
| `people.csv` | 0 |
| `relationships.csv` | 20 |
| `songs.csv` | 0 |
| `sources.csv` | 7 |
| `talent_brand_history.csv` | 21 |
| `talents.csv` | 3 |
| `timeline.csv` | 3 |

## CSV repairs
- none

## IDs mapped to the existing graph (2)
- `campaign:GTU-5GANG-GARNIER` → `campaign:5gang-x-garnier-x-graure` (campaign_key)
- `campaign:5gang-x-garnier-x-graure` → `campaign:5gang-x-garnier-x-graure` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (17)
- entities.csv: talent:5gang (https://www.famousbirthdays.com/bands/5gang.html)
- entities.csv: talent:selly (https://www.thefamouspeople.com/romanian-list-of-youtubers.p)
- entities.csv: talent:gami-os (https://www.famousbirthdays.com/bands/5gang.html)
- entities.csv: talent:exploit (https://www.famousbirthdays.com/bands/5gang.html)
- entities.csv: talent:madalin-serban (https://www.famousbirthdays.com/bands/5gang.html)
- entities.csv: talent:painutz (https://www.famousbirthdays.com/bands/5gang.html)
- entities.csv: talent:diana-condurache (https://www.famousbirthdays.com/bands/5gang.html)
- entities.csv: account:youtube:selly (https://www.nexlev.io/youtube-stats/@selly)
- relationships.csv: talent:selly (https://www.wikidata.org/wiki/Q63877341)
- sources.csv: 70 (https://www.nexlev.io/youtube-stats/@selly)
- talents.csv: talent:5gang (https://www.famousbirthdays.com/bands/5gang.html)
- talents.csv: talent:selly (https://www.wikidata.org/wiki/Q63877341)
- talents.csv: talent:gami-os (https://www.famousbirthdays.com/bands/5gang.html)
- talents.csv: talent:exploit (https://www.famousbirthdays.com/bands/5gang.html)
- talents.csv: talent:madalin-serban (https://www.famousbirthdays.com/bands/5gang.html)
- talents.csv: talent:painutz (https://www.famousbirthdays.com/bands/5gang.html)
- talents.csv: talent:diana-condurache (https://www.famousbirthdays.com/bands/5gang.html)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (0 notes)
- none

## Rows excluded (19) – full rows in excluded_rows.csv
- financials.csv: financial item without a value
- events.csv: event not part of this campaign (e.g. award gala)
- people.csv: person with no role in this campaign
- people.csv: person with no role in this campaign
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- talents.csv: talent not part of this campaign (context only)
- kpis.csv: view count replaced by the one read from the video page
- relationships.csv: edge of an excluded person/event/song/content item
- awards.csv: award not linked to this campaign or its brand/talents
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (21)
- account youtube:5gang for talent:5gang
- account instagram:graure for talent:graure
- account youtube:graure for talent:graure
- account facebook:graureoctavian for talent:graure
- account tiktok:graure for talent:graure
- talent:graure REPRESENTED_BY agency:wbt
- account instagram:selly for talent:selly (+followers)
- account youtube:Selly for talent:selly
- account facebook:SellyOficial for talent:selly
- account tiktok:selly for talent:selly
- talent:selly WORKED_WITH brand:hartia-elfi
- talent:selly WORKED_WITH brand:tohani
- talent:selly WORKED_WITH brand:aqua-carpatica
- talent:selly WORKED_WITH brand:yabbadabbadoo
- talent:selly WORKED_WITH brand:mobilfox
- talent:selly WORKED_WITH brand:elis-pavaje
- talent:selly WORKED_WITH brand:emag
- talent:selly WORKED_WITH brand:coca-cola
- talent:selly WORKED_WITH brand:lidl
- talent:selly WORKED_WITH brand:bubble-pop
- talent:selly WORKED_WITH brand:puma

## Entities added for referenced IDs
- brand:aqua-carpatica (from graph)
- brand:bubble-pop (from graph)
- brand:coca-cola (from graph)
- brand:elis-pavaje (from graph)
- brand:emag (from graph)
- brand:hartia-elfi (from graph)
- brand:lidl (from graph)
- brand:mobilfox (from graph)
- brand:puma (from graph)
- brand:tohani (from graph)
- brand:yabbadabbadoo (from graph)
- group:british-american-tobacco (from graph)
- group:procter-gamble (from graph)
- group:schwarz-group (from graph)
- group:the-coca-cola-company (from graph)
- group:yum-brands (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
