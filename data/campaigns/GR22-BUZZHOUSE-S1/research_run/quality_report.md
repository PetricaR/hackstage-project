# Quality report – GR22-BUZZHOUSE-S1

Generated automatically by `services/kg_postprocess.py`. Graph campaign ID: `campaign:buzz-house-summer-2022-first-edition`.

## Tables in data/

| Table | Rows |
|---|---:|
| `accounts.csv` | 54 |
| `awards.csv` | 0 |
| `competitor_campaigns.csv` | 1 |
| `content.csv` | 3 |
| `entities.csv` | 119 |
| `events.csv` | 1 |
| `financials.csv` | 2 |
| `gaps.csv` | 3 |
| `kpis.csv` | 5 |
| `people.csv` | 5 |
| `relationships.csv` | 130 |
| `songs.csv` | 1 |
| `sources.csv` | 9 |
| `talent_brand_history.csv` | 67 |
| `talents.csv` | 17 |
| `timeline.csv` | 7 |

## CSV repairs
- none

## IDs mapped to the existing graph (1)
- `campaign:GR22-BUZZHOUSE-S1` → `campaign:buzz-house-summer-2022-first-edition` (campaign_key)

## Confidence downgraded to UNVERIFIED (third-party trackers) (6)
- entities.csv: talent:vlad-neamtu (https://mocapp.net/in/vladneamtu0)
- entities.csv: account:instagram:vladneamtu (https://mocapp.net/in/vladneamtu0)
- entities.csv: account:tiktok:claudisky (https://mocapp.net/blog/tiktokeri-romani-top-tiktok-romania/)
- talents.csv: talent:vlad-neamtu (https://mocapp.net/in/vladneamtu0)
- talents.csv: talent:claudisky (https://mocapp.net/blog/tiktokeri-romani-top-tiktok-romania/)
- songs.csv: song:buzz-house-bifa spotify_url removed, not a valid link (https://metrics.musicstax.com/track/5i5kwgZxMj6BEXRzI3nUGW/)

## Automatic checks: YouTube pages and MMB credit line ("CHECK" needs a manual look) (5 notes)
- CHECK `content:youtube:bifa-video`: uploaded by "BuZzHouse", not a channel of this campaign's brand, talents or label
- CHECK `content:youtube:ep5`: uploaded by "BuZzHouse", not a channel of this campaign's brand, talents or label
- `content:youtube:buzz-buzz`: date 2023 → 2023-07-28
- CHECK `content:youtube:buzz-buzz`: uploaded by "BuZzHouse", not a channel of this campaign's brand, talents or label
- CHECK `song:buzz-house-bifa`: video uploaded by "BuZzHouse" (368777 views), song marked UNVERIFIED

## Rows excluded (8) – full rows in excluded_rows.csv
- entities.csv: row has 18 fields, header 17
- timeline.csv: row has 9 fields, header 7
- songs.csv: song not linked to this campaign (artist catalogue)
- talents.csv: talent not part of this campaign (context only)
- relationships.csv: talent not part of this campaign (context only)
- awards.csv: award not linked to this campaign or its brand/talents
- entities.csv: orphan context entity (referenced by no other row)
- entities.csv: orphan context entity (referenced by no other row)

## Added from the graph (133)
- account instagram:iamvelea for talent:alex-velea
- account youtube:AlexVelea for talent:alex-velea
- account facebook:alexveleaonline for talent:alex-velea
- account tiktok:iamvelea for talent:alex-velea
- talent:alex-velea REPRESENTED_BY agency:wbt
- talent:alex-velea WORKED_WITH brand:tuborg
- talent:alex-velea WORKED_WITH brand:cartofisserie
- account tiktok:alexasstory for talent:alexas-story
- account instagram:alinaceusan for talent:alina-ceusan (+followers)
- account youtube:aceusan for talent:alina-ceusan
- account facebook:alina.ceusan for talent:alina-ceusan
- account tiktok:alinaceusan for talent:alina-ceusan
- talent:alina-ceusan REPRESENTED_BY agency:wbt
- talent:alina-ceusan WORKED_WITH brand:travel-matters-park-hyatt-maldives-hadahaa
- talent:alina-ceusan WORKED_WITH brand:ludic-toys
- talent:alina-ceusan WORKED_WITH brand:banca-transilvania
- talent:alina-ceusan WORKED_WITH brand:daar-lab-created-diamonds
- talent:alina-ceusan WORKED_WITH brand:dior-beauty
- talent:alina-ceusan WORKED_WITH brand:diva-tv-channel
- talent:alina-ceusan WORKED_WITH brand:handm
- talent:alina-ceusan WORKED_WITH brand:mac-cosmetics
- talent:alina-ceusan WORKED_WITH brand:mastercard
- talent:alina-ceusan WORKED_WITH brand:maybelline
- talent:alina-ceusan WORKED_WITH brand:motivi
- talent:alina-ceusan WORKED_WITH brand:paw-patrol-spin-master
- talent:alina-ceusan WORKED_WITH brand:rowenta
- talent:alina-ceusan WORKED_WITH brand:schwarzkopf
- talent:alina-ceusan WORKED_WITH brand:sephora
- talent:alina-ceusan WORKED_WITH brand:emag
- talent:alina-ceusan WORKED_WITH brand:pantene
- talent:alina-ceusan WORKED_WITH brand:salvati-copiii-romania
- talent:alina-ceusan WORKED_WITH brand:bioderma
- account instagram:antonia for talent:antonia (+followers)
- account youtube:antoniaofficial for talent:antonia
- account facebook:AntoniaOfficial for talent:antonia
- account tiktok:antonia for talent:antonia
- talent:antonia REPRESENTED_BY agency:wbt
- talent:antonia SIGNED_TO company:global-records
- talent:antonia WORKED_WITH brand:handm
- talent:antonia WORKED_WITH brand:mac-cosmetics
- talent:antonia WORKED_WITH brand:maybelline
- talent:antonia WORKED_WITH brand:revolut
- talent:antonia WORKED_WITH brand:rowenta
- talent:antonia WORKED_WITH brand:sephora
- talent:antonia WORKED_WITH brand:tefal
- account instagram:bromania for talent:bromania (+followers)
- account youtube:BRomaniaNOW for talent:bromania
- account facebook:BRomaniaNOW for talent:bromania
- account tiktok:bromania for talent:bromania
- talent:bromania REPRESENTED_BY agency:wbt
- talent:bromania WORKED_WITH brand:bcr
- talent:bromania WORKED_WITH brand:decathlon
- talent:bromania WORKED_WITH brand:frutti-fresh
- account instagram:grebenisancarmen for talent:carmen-grebenisan (+followers)
- account youtube:Carmen-Grebenisan for talent:carmen-grebenisan
- account facebook:grebenisancarmen for talent:carmen-grebenisan
- account tiktok:carmengrebenisan for talent:carmen-grebenisan
- talent:carmen-grebenisan REPRESENTED_BY agency:wbt
- talent:carmen-grebenisan WORKED_WITH brand:daar
- talent:carmen-grebenisan WORKED_WITH brand:sinsay
- talent:carmen-grebenisan WORKED_WITH brand:vinted
- talent:carmen-grebenisan WORKED_WITH brand:revolut
- talent:carmen-grebenisan WORKED_WITH brand:pantene
- talent:carmen-grebenisan WORKED_WITH brand:rowenta
- account instagram:cezaracristescu for talent:cezara-cristescu (+followers)
- account youtube:CezaraCristescu for talent:cezara-cristescu
- account tiktok:cezaracristescu for talent:cezara-cristescu
- talent:cezara-cristescu REPRESENTED_BY agency:wbt
- talent:cezara-cristescu REPRESENTED_BY agency:influence-room
- talent:cezara-cristescu SIGNED_TO company:cat-music
- talent:cezara-cristescu WORKED_WITH brand:always
- talent:cezara-cristescu WORKED_WITH brand:brd
- talent:cezara-cristescu WORKED_WITH brand:byd
- talent:cezara-cristescu WORKED_WITH brand:dior-beauty
- talent:cezara-cristescu WORKED_WITH brand:kitkat
- talent:cezara-cristescu WORKED_WITH brand:lamborghini
- talent:cezara-cristescu WORKED_WITH brand:pantene
- talent:cezara-cristescu WORKED_WITH brand:takko-fashion
- talent:cezara-cristescu WORKED_WITH brand:victorias-secret
- talent:cezara-cristescu WORKED_WITH brand:mac-cosmetics
- account youtube:claudisky for talent:claudisky
- account instagram:matrosdenis for talent:denis-matros
- account tiktok:denismtr for talent:denis-matros
- talent:denis-matros REPRESENTED_BY agency:wbt
- account instagram:graure for talent:graure
- account youtube:graure for talent:graure
- account facebook:graureoctavian for talent:graure
- account tiktok:graure for talent:graure
- talent:graure REPRESENTED_BY agency:wbt
- account instagram:inna for talent:inna (+followers)
- account youtube:INNA for talent:inna
- account facebook:Inna for talent:inna
- account tiktok:inna for talent:inna
- talent:inna REPRESENTED_BY agency:wbt
- talent:inna SIGNED_TO company:global-records
- talent:inna WORKED_WITH brand:wizz-air
- talent:inna WORKED_WITH brand:banca-transilvania
- talent:inna WORKED_WITH brand:lidl
- talent:inna WORKED_WITH brand:maybelline
- talent:inna WORKED_WITH brand:huawei
- talent:inna WORKED_WITH brand:coca-cola
- talent:inna WORKED_WITH brand:pepsi
- talent:inna WORKED_WITH brand:spotify
- talent:inna WORKED_WITH brand:samsung
- account instagram:av.jasminesaraj for talent:jasmine-saraj
- account tiktok:avocatjasminesaraj for talent:jasmine-saraj
- talent:jasmine-saraj REPRESENTED_BY agency:squad-influencers
- talent:jasmine-saraj WORKED_WITH brand:lidl
- talent:jasmine-saraj WORKED_WITH brand:schwarzkopf
- account instagram:minellimusic for talent:minelli
- account youtube:UCsWV6xMRN2Xx9LL3S4MRbEw for talent:minelli
- account facebook:MinelliOfficial for talent:minelli
- account tiktok:minelli_music for talent:minelli
- talent:minelli REPRESENTED_BY agency:wbt
- talent:minelli SIGNED_TO company:global-records
- account instagram:nicolecherry for talent:nicole-cherry
- account youtube:UCAQSE0ps8htNtmO_vR8dmDw for talent:nicole-cherry
- account facebook:NicoleCherry for talent:nicole-cherry
- account tiktok:nicolecherry for talent:nicole-cherry
- talent:nicole-cherry REPRESENTED_BY agency:wbt
- talent:nicole-cherry SIGNED_TO company:global-records
- talent:nicole-cherry REPRESENTED_BY agency:influence-room
- talent:nicole-cherry WORKED_WITH brand:coca-cola
- account instagram:oliviaaddams for talent:olivia-addams
- account youtube:UCITKUFviQQWOeBKkfN2_XKA for talent:olivia-addams
- account facebook:oliviaaddamsmusic for talent:olivia-addams
- account tiktok:oliviaaddams for talent:olivia-addams
- talent:olivia-addams REPRESENTED_BY agency:wbt
- talent:olivia-addams SIGNED_TO company:roton-music
- account instagram:vladneamtu0 for talent:vlad-neamtu
- account tiktok:vladneamtu0 for talent:vlad-neamtu
- talent:vlad-neamtu REPRESENTED_BY agency:wbt
- talent:vlad-neamtu REPRESENTED_BY agency:iconic-talents-united

## Entities added for referenced IDs
- agency:iconic-talents-united (from graph)
- agency:influence-room (from graph)
- agency:squad-influencers (from graph)
- agency:wbt (from graph)
- brand:always (from graph)
- brand:bcr (from graph)
- brand:brd (from graph)
- brand:byd (from graph)
- brand:cartofisserie (from graph)
- brand:coca-cola (from graph)
- brand:daar (from graph)
- brand:daar-lab-created-diamonds (from graph)
- brand:decathlon (from graph)
- brand:dior-beauty (from graph)
- brand:diva-tv-channel (from graph)
- brand:emag (from graph)
- brand:frutti-fresh (from graph)
- brand:handm (from graph)
- brand:huawei (from graph)
- brand:kitkat (from graph)
- brand:lamborghini (from graph)
- brand:ludic-toys (from graph)
- brand:mac-cosmetics (from graph)
- brand:mastercard (from graph)
- brand:maybelline (from graph)
- brand:motivi (from graph)
- brand:pantene (from graph)
- brand:paw-patrol-spin-master (from graph)
- brand:revolut (from graph)
- brand:rowenta (from graph)
- brand:salvati-copiii-romania (from graph)
- brand:schwarzkopf (from graph)
- brand:sephora (from graph)
- brand:sinsay (from graph)
- brand:spotify (from graph)
- brand:takko-fashion (from graph)
- brand:tefal (from graph)
- brand:travel-matters-park-hyatt-maldives-hadahaa (from graph)
- brand:tuborg (from graph)
- brand:victorias-secret (from graph)
- brand:vinted (from graph)
- brand:wizz-air (from graph)
- campaign:buzz-house-summer-2022-first-edition (from graph)
- company:cat-music (from graph)
- company:roton-music (from graph)
- group:banca-transilvania-group (from graph)
- group:carlsberg-group (from graph)
- group:daar (from graph)
- group:erste-group (from graph)
- group:groupe-seb (from graph)
- group:h-m-group (from graph)
- group:henkel (from graph)
- group:l-oreal (from graph)
- group:lpp (from graph)
- group:lvmh (from graph)
- group:mastercard-inc (from graph)
- group:naos (from graph)
- group:nestle (from graph)
- group:procter-gamble (from graph)
- group:schwarz-group (from graph)
- group:societe-generale (from graph)
- group:spin-master (from graph)
- group:spotify (from graph)
- group:the-coca-cola-company (from graph)
- group:the-estee-lauder-companies (from graph)
- group:volkswagen-group (from graph)
- group:wizz-air-holdings (from graph)
- talent:adi-istrate (from graph)

## Referenced IDs not found anywhere (need a manual check)
- brand:UNKNOWN
