# Quality report – GR22-BUZZHOUSE-W2

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:buzz-house-winter-edition-second-edition`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 13 |
| `awards.csv` | 1 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 1 |
| `entities.csv` | 62 |
| `events.csv` | 1 |
| `financials.csv` | 1 |
| `gaps.csv` | 4 |
| `kpis.csv` | 1 |
| `people.csv` | 1 |
| `relationships.csv` | 62 |
| `songs.csv` | 0 |
| `sources.csv` | 6 |
| `talent_brand_history.csv` | 18 |
| `talents.csv` | 17 |
| `timeline.csv` | 5 |

## CSV repairs
- none

## IDs mapped to the existing graph (1)
- `campaign:GR22-BUZZHOUSE-W2` → `campaign:buzz-house-winter-edition-second-edition` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (0)
- none

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (1 notes)
- CHECK `content:youtube:u2509ylzHiU`: uploaded by "BuZzHouse", not a channel of this campaign's brand, talents or label

## Rows excluded (6) – full rows in excluded_rows.csv
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- talent_brand_history.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (41)
- talent:adi-istrate REPRESENTED_BY agency:wbt
- talent:anamaria-trotea REPRESENTED_BY agency:wbt
- account instagram:cezaracristescu for talent:cezara-cristescu (+followers)
- account tiktok:cezaracristescu for talent:cezara-cristescu
- account youtube:CezaraCristescu for talent:cezara-cristescu
- talent:cezara-cristescu REPRESENTED_BY agency:wbt
- talent:cezara-cristescu WORKED_WITH brand:always
- talent:cezara-cristescu WORKED_WITH brand:takko-fashion
- talent:cezara-cristescu WORKED_WITH brand:lamborghini
- talent:cezara-cristescu WORKED_WITH brand:byd
- talent:cezara-cristescu WORKED_WITH brand:victorias-secret
- talent:cezara-cristescu WORKED_WITH brand:brd
- talent:cezara-cristescu WORKED_WITH brand:kitkat
- talent:cezara-cristescu WORKED_WITH brand:pantene
- talent:cezara-cristescu WORKED_WITH brand:dior-beauty
- account instagram:costimax23 for talent:costi-max
- account tiktok:costimax23 for talent:costi-max
- account youtube:CostiMax for talent:costi-max
- talent:costi-max REPRESENTED_BY agency:wbt
- talent:costi-max WORKED_WITH brand:shav
- talent:costi-max WORKED_WITH brand:xtb
- talent:costi-max WORKED_WITH brand:chilis
- talent:costi-max WORKED_WITH brand:coca-cola
- talent:costi-max WORKED_WITH brand:hartia-elfi
- talent:denis-matros REPRESENTED_BY agency:wbt
- account instagram:erikaaaisac for talent:erika-isac (+followers)
- account tiktok:erikaisac for talent:erika-isac
- account youtube:erikaisacmusic for talent:erika-isac
- talent:erika-isac REPRESENTED_BY agency:wbt
- talent:erika-isac SIGNED_TO company:global-records
- talent:erika-isac WORKED_WITH brand:nike
- talent:erika-isac WORKED_WITH brand:coca-cola
- account instagram:holymolly.guacamolly for talent:holy-molly
- account tiktok:ZMLJSKq2w for talent:holy-molly
- account youtube:HolyMollyMusic for talent:holy-molly
- talent:holy-molly REPRESENTED_BY agency:wbt
- talent:holy-molly SIGNED_TO company:global-records
- talent:holy-molly WORKED_WITH brand:brd
- talent:marius-craciun REPRESENTED_BY agency:wbt
- talent:olivia-addams REPRESENTED_BY agency:wbt
- talent:vlad-neamtu REPRESENTED_BY agency:wbt

## Entities added for referenced IDs
- agency:wbt (from graph)
- brand:always (from graph)
- brand:brd (from graph)
- brand:byd (from graph)
- brand:chilis (from graph)
- brand:coca-cola (from graph)
- brand:dior-beauty (from graph)
- brand:hartia-elfi (from graph)
- brand:kitkat (from graph)
- brand:lamborghini (from graph)
- brand:nike (from graph)
- brand:pantene (from graph)
- brand:shav (from graph)
- brand:takko-fashion (from graph)
- brand:victorias-secret (from graph)
- brand:xtb (from graph)
- group:brinker-international (from graph)
- group:lvmh (from graph)
- group:nestle (from graph)
- group:procter-gamble (from graph)
- group:societe-generale (from graph)
- group:the-coca-cola-company (from graph)
- group:volkswagen-group (from graph)

## Referenced IDs not found anywhere (need a manual check)
- none
