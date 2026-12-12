"""Build the curated final table set for MMB26-COKE-TOUR (v2 schema).

Inputs merged by hand: v2 agent output, v1 agent output, the existing talent graph
(data/graph_v1/wbt), and a web re-check of primary sources on 2026-12-12.
IDs follow the existing graph (talent:rares-maris, agency:mccann, festival:*, ...).
"""
import csv
import sys
from pathlib import Path

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
U = "UNKNOWN"
TODAY = "2026-12-12"
C = "campaign:coca-cola-on-tour"
S, E = "2026-05-04", "2026-07-15"

# ── Source URLs ──────────────────────────────────────────────────────────────
TC = "https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour"
CAMP = "https://www.coca-cola.com/ro/ro/offerings/coke-on-tour"
VOTE = "https://www.coca-cola.com/ro/ro/offerings/voteaza-orasul"
MMB = "https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/"
BIZ = "https://www.revistabiz.ro/premiile-primei-gale-mmb-music-x-brands-awards/"
GOD = "https://www.godmother.ro/portfolio/coca-cola-on-tour-2026-un-autocar-reinventat-si-startul-unui-turneu-de-vara-de-neuitat/"
NIB = "https://nibiru.net/en/article/coca-cola-nibiru-primul-an"
CRNH = "https://cokescan.ro/crnh/"
CRNKFC = "https://cokescan.ro/crn-kfc/"
P2 = "https://cokescan.ro/coke-on-tour-2026/"
PP = "https://www.premiilepiata.ro/wp-content/uploads/2026/09/Cel-mai-puternic-brand-Coca-Cola-campanii.pdf"
MME = "https://www.mme.ro/commercials"
WS1 = "https://webstockawards.ro/best-influencer-marketing-campaign/"
WS2 = "https://webstockawards.ro/best-digital-experience-innovation-campaign/"
WBTPORT = "https://www.wbt.ro/portofolio"
GTU = "https://globaltalentunited.com/talents/"
GR = "https://globalrecords.com/our-artists/"
WBTAWARD = "https://www.instagram.com/p/Dfri1RKDtVw/"
SELLY_IG = "https://www.instagram.com/p/DYweQdDt6Dm/"
SELLY_YT = "https://www.youtube.com/watch?v=ejHoxKLiJTc"
NIB_VLOG = "https://www.youtube.com/watch?v=xV1aj4OGMJM"
EMAG_NIB = "https://nibiru.net/en/article/emag-nibiru-2026"
PEPSI = "https://www.iqads.ro/articol/76248/bring-it-back-pepsi-nostalgia-anilor-2000-devine-o-experienta-reala"
AMCHAM = "https://www.amcham.ro/news-from-members/coca-cola-romania-strengthens-its-leadership-team"
BR = "https://business-review.eu/profiles1/whoss-news/coca-cola-romania-strengthens-its-leadership-team-and-announces-new-appointments-within-the-local-organization-300154"
HYPE = "https://hypeauditor.com/youtube/UCtke4StIE5z2EiF85Zeqb-A/"
CHART_ERIKA = "https://chartmetric.com/de/artist/4309547"
SOUNDCHARTS = "https://soundcharts.com/en/artists/spotify-monthly-listener"
SELLY_TT_SRC = "https://www.portugalbusinessesnews.com/post/top-10-influencers-in-romania-in-2026"
FAVIKON = "https://www.favikon.com/blog/top-romania-youtubers"
NEVERSEA = "https://www.youtube.com/watch?v=DNTHEzgk3FI"
SELLY_MEDIA = "https://www.alexandrumoise.ro/blog/cel-mai-tanar-intern-wbt-nibiru"
KG = "internal:graph/data/wbt/kg_bq/kg_graph.json"
WBT_SOCIAL = "internal:graph/data/wbt/wbt_talent_social.csv"
WBT_TALENTS = "internal:graph/data/wbt/wbt_talents.csv"


def write(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows:
            if len(r) != len(header):
                raise ValueError(f"{name}: row has {len(r)} fields, header {len(header)}: {r[:3]}")
            w.writerow([U if v is None or v == "" else v for v in r])


# ── entities.csv ─────────────────────────────────────────────────────────────
ENT_H = ["entity_id", "name", "entity_type", "subtype", "aliases", "description", "country", "city",
         "website", "category", "subcategory", "parent_group_id", "external_ids", "campaign_role",
         "evidence_url", "evidence_type", "confidence"]
ents = [
    # Talents
    ["talent:selly", "Selly", "Talent", "influencer", "Andrei Șelaru",
     "Romanian YouTuber, creator and entrepreneur (Selly Media Network). Internal data and the v2 report describe him as NIBIRU CEO and Beach, Please! co-organizer: not modeled as a relationship yet.",
     "Romania", "Bucharest", "https://selly.ro/", "Entertainment", "vlogging", "", "youtube:UCtke4StIE5z2EiF85Zeqb-A",
     "content_creator", MMB, "award_credit", "CONFIRMED"],
    ["talent:erika-isac", "Erika Isac", "Talent", "artist", "erikaaaisac",
     "Romanian singer, songwriter and dancer (pop-urban / hip-hop); Global Records artist.",
     "Romania", "", "", "Music", "pop-urban / hip-hop", "", "youtube:UCuYDs7jdglTrLBNyFgHY7ZA;chartmetric:4309547",
     "featured_artist", MMB, "award_credit", "CONFIRMED"],
    ["talent:rares-maris", "Rareș", "Talent", "artist", "Rareș Mariș; Rares; raresmaris",
     "Romanian pop artist; Global Records artist.",
     "Romania", "", "", "Music", "pop", "", "youtube:UC0fFhAcvNI5cRgZODXN_29Q",
     "featured_artist", MMB, "award_credit", "CONFIRMED"],
    ["talent:idk", "IDK", "Talent", "artist", "idkxsh",
     "Romanian trap artist; played a Coca-Cola concert at NIBIRU.",
     "Romania", "", "", "Music", "trap", "", "", "performer", NIB, "press_release", "CONFIRMED"],
    # Brands
    ["brand:coca-cola", "Coca-Cola", "Brand", "beverage", "Coke", "Soft drink brand; main brand of the campaign.",
     "Romania", "", "https://www.coca-cola.com/ro/ro", "Food & drink", "soft drinks", "group:the-coca-cola-company", "",
     "main_sponsor", TC, "official_rules", "CONFIRMED"],
    ["brand:the-coca-cola-company", "The Coca-Cola Company", "Brand", "corporate brand", "TCCC",
     "Corporate brand credited on 'When one twist isn't enough' (existing graph node).",
     "USA", "Atlanta", "https://www.coca-colacompany.com/", "Food & drink", "soft drinks", "group:the-coca-cola-company", "",
     "", MMB, "award_credit", "CONFIRMED"],
    ["brand:pepsi", "Pepsi", "Brand", "beverage", "", "Competing soft drink brand (PepsiCo).",
     "Romania", "", "", "Food & drink", "soft drinks", "group:pepsico", "", "competitor", PEPSI, "trade_press", "UNVERIFIED"],
    ["brand:emag", "eMAG", "Brand", "retail", "", "Romanian e-commerce retailer.", "Romania", "", "", "Retail", "electronics & e-commerce", "", "", "", KG, "other", "CONFIRMED"],
    ["brand:nike", "Nike", "Brand", "apparel", "", "Sportswear brand.", "", "", "", "Fashion & accessories", "sportswear", "", "", "", KG, "other", "CONFIRMED"],
    ["brand:puma", "Puma", "Brand", "apparel", "", "Sportswear brand (not yet in the graph).", "", "", "", "Fashion & accessories", "sportswear", "", "", "", FAVIKON, "third_party_tracker", "UNVERIFIED"],
    ["brand:lidl", "Lidl", "Brand", "retail", "", "Grocery retailer.", "", "", "", "Retail", "grocery", "group:schwarz-group", "", "", KG, "other", "CONFIRMED"],
    ["brand:banca-transilvania", "Banca Transilvania", "Brand", "finance", "", "Romanian bank.", "Romania", "", "", "Finance", "bank", "", "", "", KG, "other", "CONFIRMED"],
    ["brand:aqua-carpatica", "Aqua Carpatica", "Brand", "beverage", "", "Bottled water brand; competes with Dorna (The Coca-Cola Company group).", "Romania", "", "", "Food & drink", "bottled water", "", "", "", KG, "other", "CONFIRMED"],
    ["brand:tohani", "Tohani", "Brand", "beverage", "", "Wine brand.", "Romania", "", "", "Food & drink", "wine", "", "", "", KG, "other", "CONFIRMED"],
    ["brand:hartia-elfi", "Hârtia Elfi", "Brand", "household", "", "Paper products brand.", "Romania", "", "", "Household", "paper products", "", "", "", KG, "other", "CONFIRMED"],
    ["brand:mobilfox", "Mobilfox", "Brand", "retail", "", "Phone accessories retailer.", "Romania", "", "", "Retail", "phone accessories", "", "", "", KG, "other", "CONFIRMED"],
    ["brand:elis-pavaje", "Elis Pavaje", "Brand", "services", "", "Construction materials.", "Romania", "", "", "Services", "construction materials", "", "", "", KG, "other", "CONFIRMED"],
    ["brand:yabbadabbadoo", "YabbaDabbaDoo", "Brand", "", "", "Category not classified yet.", "", "", "", "", "", "", "", "", KG, "other", "CONFIRMED"],
    ["brand:bubble-pop", "Bubble Pop", "Brand", "", "", "Category and owner not classified yet.", "", "", "", "", "", "", "", "", KG, "other", "CONFIRMED"],
    # Brand groups
    ["group:the-coca-cola-company", "The Coca-Cola Company", "BrandGroup", "", "TCCC", "Parent company of the Coca-Cola brand (and Dorna).", "USA", "Atlanta", "https://www.coca-colacompany.com/", "Food & drink", "", "", "", "brand_owner", KG, "other", "CONFIRMED"],
    ["group:pepsico", "PepsiCo", "BrandGroup", "", "", "Parent company of Pepsi.", "USA", "", "https://www.pepsico.ro/", "Food & drink", "", "", "", "", KG, "other", "CONFIRMED"],
    ["group:schwarz-group", "Schwarz Group", "BrandGroup", "", "", "Parent company of Lidl.", "Germany", "", "", "Retail", "", "", "", "", KG, "other", "CONFIRMED"],
    # Companies
    ["company:coca-cola-hbc-romania", "Coca-Cola HBC Romania S.R.L.", "Company", "bottler", "Coca-Cola HBC",
     "Campaign organizer. Bottler of The Coca-Cola Company brands in Romania; part of the Coca-Cola HBC group (a separate company, not a subsidiary of The Coca-Cola Company).",
     "Romania", "Bucharest", "", "Food & drink", "soft drinks", "", "cui:RO474152;onrc:J2024012733402",
     "organizer", TC, "official_rules", "CONFIRMED"],
    ["company:coca-cola-services-sa", "Coca-Cola Services SA", "Company", "technology/platform", "",
     "Implements and operates the campaign website, code mechanism, database and draws; affiliate of The Coca-Cola Company.",
     "Belgium", "Brussels", "", "Food & drink", "", "group:the-coca-cola-company", "vat:BE0462525791",
     "platform_operator", TC, "official_rules", "CONFIRMED"],
    ["company:global-records", "Global Records", "Company", "record_label", "Global",
     "Romanian independent record label; operates the WBT talent agency.",
     "Romania", "Bucharest", "https://globalrecords.com/", "Music", "label", "", "", "talent", MMB, "award_credit", "CONFIRMED"],
    ["company:multi-media-est", "Multi Media Est", "Company", "production", "MME",
     "Production company for commercials; campaign spot listed in its portfolio (per v1/v2, not re-checked).",
     "Romania", "Bucharest", "https://www.mme.ro/", "Production", "video", "", "", "production", MME, "agency_portfolio", "UNVERIFIED"],
    ["company:selly-media-network", "Selly Media Network", "Company", "other", "Selly Media",
     "Media network owned by Selly (from v1; relationship to the campaign not confirmed).",
     "Romania", "", "", "Media", "", "", "", "", SELLY_MEDIA, "other", "UNVERIFIED"],
    # Agencies
    ["agency:mccann", "McCann Worldgroup Romania", "Agency", "creative", "McCann; McCann Romania",
     "Credited on the award entry; creative role assumed (the credit list does not label roles).",
     "Romania", "Bucharest", "", "Advertising", "creative", "", "", "creative", MMB, "award_credit", "CONFIRMED"],
    ["agency:wpp-media", "WPP Media", "Agency", "media", "",
     "Credited on the award entry; media role assumed (the credit list does not label roles).",
     "Romania", "Bucharest", "", "Advertising", "media", "", "", "media", MMB, "award_credit", "CONFIRMED"],
    ["agency:godmother", "Godmother", "Agency", "experiential/event", "",
     "Brand-experience agency; rebuilt the tour bus and ran the launch party.",
     "Romania", "Bucharest", "https://www.godmother.ro/", "Advertising", "experiential", "", "", "experiential", GOD, "agency_portfolio", "CONFIRMED"],
    ["agency:syscom-digital", "Syscom Digital S.R.L.", "Agency", "other",
     "Agenția Digitală (in the rules)",
     "Promotion administration: drafts the rules, supervises the promotion, allocates prizes and manages winners as processor (persoană împuternicită) for the organizer.",
     "Romania", "Bucharest", "", "Advertising", "promotion administration", "", "cui:RO25946293;onrc:J40/9256/2009",
     "promotion_administration", TC, "official_rules", "CONFIRMED"],
    ["agency:wbt", "WBT", "Agency", "talent_management", "We Believe in Talents; GTU; Global Talent United",
     "Talent management agency (rebrand of GTU), operated by Global Records. Represents Selly, Erika Isac and Rareș.",
     "Romania", "Bucharest", "https://www.wbt.ro/", "Talent management", "", "", "", "talent", WBTPORT, "agency_portfolio", "CONFIRMED"],
    ["agency:vml-romania", "VML Romania", "Agency", "creative", "", "Credited on 'When one twist isn't enough' (The Coca-Cola Company × Rareș).",
     "Romania", "", "", "Advertising", "creative", "", "", "", MMB, "award_credit", "CONFIRMED"],
    # Campaigns
    [C, "Coca-Cola on Tour", "Campaign", "promotion + live music tour", "Coke on Tour; Coke On Tour",
     "Summer 2026 on-pack code promotion (CokeScan) with festival-ticket prizes, a 'Vote the city' tour bus and festival activations.",
     "Romania", "", CAMP, "Food & drink", "soft drinks", "", "campaign_key:MMB26-COKE-TOUR;site:cokescan.ro",
     "", TC, "official_rules", "CONFIRMED"],
    ["campaign:when-one-twist-isnt-enough", "When one twist isn't enough", "Campaign", "artist x brand", "",
     "The Coca-Cola Company × Rareș campaign; MMB 2026 Gold, Best Artist × Brand Collaboration.",
     "Romania", "", "", "Food & drink", "soft drinks", "", "campaign_key:MMB26-COKE-TWIST", "related_campaign", MMB, "award_credit", "CONFIRMED"],
    ["campaign:pepsi-doza-de-amintiri-offline", "Doza de Amintiri Offline", "Campaign", "experiential", "Bring it Back",
     "Pepsi 60-years-in-Romania retro experience, summer 2026.",
     "Romania", "", "", "Food & drink", "soft drinks", "", "", "competitor_campaign", PEPSI, "trade_press", "UNVERIFIED"],
    # Events / festivals (graph uses festival:* without year)
    ["festival:nostalgia", "Nostalgia", "Event", "festival", "", "Festival; 25 ticket prizes in the promotion.", "Romania", "Bucharest", "", "", "", "", "", "prize_tickets", TC, "official_rules", "CONFIRMED"],
    ["festival:kapital", "Kapital", "Event", "festival", "", "Festival, cancelled in 2026; ticket prizes converted to cash (Act adițional 2).", "Romania", "Bucharest", "", "", "", "", "", "prize_tickets", TC, "official_rules", "CONFIRMED"],
    ["festival:beach-please", "Beach, Please!", "Event", "festival", "Beach Please", "Hip-hop/trap festival; Coca-Cola 15 m observation installation; 25 ticket prizes.", "Romania", "Costinești", "", "", "", "", "", "activation + prize_tickets", NIB, "press_release", "CONFIRMED"],
    ["festival:electric-castle", "Electric Castle", "Event", "festival", "", "Festival; 25 ticket prizes.", "Romania", "Bonțida", "", "", "", "", "", "prize_tickets", TC, "official_rules", "CONFIRMED"],
    ["festival:nibiru-retrograde", "Nibiru Retrograde", "Event", "festival", "NIBIRU", "Festival at the NIBIRU seaside resort; 100 subscription prizes.", "Romania", "", "https://nibiru.net/", "", "", "", "", "prize_tickets", TC, "official_rules", "CONFIRMED"],
    ["event:gust-obor-kickoff", "Coke on Tour launch party (Gust Obor)", "Event", "launch_event", "", "Launch party: reveal of the rebuilt tour bus, photo booth.", "Romania", "Bucharest", "", "", "", "", "", "launch", GOD, "agency_portfolio", "CONFIRMED"],
    ["event:coke-on-tour-bus-tour", "Coke on Tour bus tour", "Event", "tour_stop", "", "Rebuilt DJ tour bus touring cities chosen by public vote ('Votează orașul').", "Romania", "", "", "", "", "", "", "activation", GOD, "agency_portfolio", "CONFIRMED"],
    ["event:coke-on-tour-nibiru-hub", "Coca-Cola space and prize redemption center at NIBIRU", "Event", "pop_up", "", "Coca-Cola presence at the NIBIRU resort; redemption center open 16.07–23.08.2026, evenings.", "Romania", "", "", "", "", "", "", "activation", CRNH, "brand_site", "CONFIRMED"],
    ["event:coke-on-tour-redemption-terrace", "Prize redemption point (restaurant upper terrace)", "Event", "pop_up", "crn-kfc", "Redemption point 'on the restaurant's upper terrace'; the URL slug suggests KFC but the page does not name it.", "Romania", "", "", "", "", "", "", "activation", CRNKFC, "brand_site", "UNVERIFIED"],
    ["event:idk-concert-nibiru-2026", "IDK concert at the Coca-Cola space, NIBIRU", "Event", "concert", "", "Concert by IDK in the Coca-Cola space; date not published.", "Romania", "", "", "", "", "", "", "activation", NIB, "press_release", "CONFIRMED"],
    # People (business roles only)
    ["person:iuliana-nedelcu", "Iuliana Nedelcu", "Person", "executive", "", "Senior Director Marketing, Coca-Cola HBC Romania (appointed 2026-09, after the campaign).", "Romania", "Bucharest", "", "", "", "", "", "", AMCHAM, "press_release", "UNVERIFIED"],
    ["person:amruta-vaidya", "Amruta Vaidya", "Person", "executive", "", "General Manager, Coca-Cola HBC Romania.", "Romania", "Bucharest", "", "", "", "", "", "", BR, "trade_press", "UNVERIFIED"],
    ["person:rachel-ring", "Rachel Ring", "Person", "executive", "", "MMB 2026 jury member (Global Music Marketing Lead per Revista Biz); not a campaign participant.", "", "", "", "", "", "", "", "jury", BIZ, "trade_press", "UNVERIFIED"],
    ["person:catalin-dobre", "Cătălin Dobre", "Person", "executive", "", "MMB 2026 jury member (Chief Creative Officer, McCann Romania per Revista Biz); not credited as a campaign participant.", "Romania", "Bucharest", "", "", "", "", "", "jury", BIZ, "trade_press", "UNVERIFIED"],
    # Awards
    ["award:mmb-2026-grand-prix", "MMB Music x Brands Awards 2026 – Grand Prix", "Award", "grand_prix", "", "", "Romania", "Bucharest", MMB, "", "", "", "", "", MMB, "award_credit", "CONFIRMED"],
    ["award:mmb-2026-gold-best-live-music-x-brand-experience", "MMB 2026 – Best Live Music × Brand Experience (Gold)", "Award", "gold", "", "", "Romania", "Bucharest", MMB, "", "", "", "", "", MMB, "award_credit", "CONFIRMED"],
    ["award:mmb-2026-bronze-best-brand-integration-in-music-content", "MMB 2026 – Best Brand Integration in Music Content (Bronze)", "Award", "bronze", "", "", "Romania", "Bucharest", MMB, "", "", "", "", "", MMB, "award_credit", "CONFIRMED"],
    ["award:mmb-2026-special-best-brand", "MMB 2026 – Special Award 'Best Brand' (Music's Strongest Ally)", "Award", "special", "", "Awarded to the Coca-Cola brand, not to this campaign entry.", "Romania", "Bucharest", MMB, "", "", "", "", "", MMB, "award_credit", "CONFIRMED"],
    ["award:mmb-2026-gold-best-artist-x-brand-collaboration", "MMB 2026 – Best Artist × Brand Collaboration (Gold)", "Award", "gold", "", "Won by 'When one twist isn't enough'.", "Romania", "Bucharest", MMB, "", "", "", "", "", MMB, "award_credit", "CONFIRMED"],
    ["award:webstock-best-influencer-marketing-campaign", "Webstock Awards – Best Influencer Marketing Campaign (nominee)", "Award", "nomination", "", "Edition banner on the page: gala 22 October 2027.", "Romania", "", WS1, "", "", "", "", "", WS1, "award_credit", "CONFIRMED"],
    ["award:webstock-best-digital-experience-innovation-campaign", "Webstock Awards – Best Digital Experience & Innovation Campaign (nominee)", "Award", "nomination", "", "Edition banner on the page: gala 22 October 2027.", "Romania", "", WS2, "", "", "", "", "", WS2, "award_credit", "CONFIRMED"],
    # Songs
    ["song:dar-ar-naiba-dragoste-in-tine", "Dar-ar naiba dragoste în tine", "Song", "", "", "Rareș and Erika Isac; link to the campaign not confirmed.", "", "", "", "", "", "", "chartmetric_track:79598740", "", "https://chartmetric.com/track/79598740", "third_party_tracker", "UNVERIFIED"],
    ["song:idk-nr-1", "NR 1", "Song", "", "", "IDK; possibly performed at the NIBIRU concert (not confirmed).", "", "", "", "", "", "", "", "", "https://kworb.net/spotify/country/ro_weekly_totals.html", "third_party_tracker", "UNVERIFIED"],
    ["song:idk-cleopatra", "CLEOPATRA", "Song", "", "", "IDK; possibly performed at the NIBIRU concert (not confirmed).", "", "", "", "", "", "", "", "", "https://kworb.net/spotify/country/ro_daily_totals.html", "third_party_tracker", "UNVERIFIED"],
    ["song:erika-isac-macarena", "Macarena", "Song", "", "", "Erika Isac; link to the campaign not confirmed.", "", "", "", "", "", "", "", "", "https://www.womeninmusic.ro/echo_speakers/erika-isac/", "other", "UNVERIFIED"],
    # Market
    ["market:ro", "Romania", "Market", "country", "RO", "", "Romania", "", "", "", "", "", "iso:RO", "", TC, "official_rules", "CONFIRMED"],
]
write("entities.csv", ENT_H, ents)
ENT_IDS = {r[0] for r in ents}

# ── accounts.csv ─────────────────────────────────────────────────────────────
ACC_H = ["account_id", "owner_id", "platform", "handle", "url", "platform_id", "verified", "followers",
         "followers_observed_at", "metric_source", "evidence_url"]
accs = [
    ["account:instagram:selly", "talent:selly", "instagram", "selly", "https://www.instagram.com/selly/", "", "yes", "2236890", "2026-12-08", "platform", WBT_SOCIAL],
    ["account:tiktok:selly", "talent:selly", "tiktok", "selly", "https://www.tiktok.com/@selly", "", "", "2300000", "2026-11-01", "third_party", SELLY_TT_SRC],
    ["account:youtube:selly", "talent:selly", "youtube", "Selly", "https://www.youtube.com/channel/UCtke4StIE5z2EiF85Zeqb-A", "UCtke4StIE5z2EiF85Zeqb-A", "", "3960000", "2026-11-01", "third_party", HYPE],
    ["account:instagram:erikaaaisac", "talent:erika-isac", "instagram", "erikaaaisac", "https://www.instagram.com/erikaaaisac/", "", "yes", "225380", "2026-12-08", "platform", WBT_SOCIAL],
    ["account:tiktok:erikaisac", "talent:erika-isac", "tiktok", "erikaisac", "https://www.tiktok.com/@erikaisac", "", "", "780200", "2026-11-01", "third_party", CHART_ERIKA],
    ["account:youtube:erikaisacmusic", "talent:erika-isac", "youtube", "erikaisacmusic", "https://www.youtube.com/channel/UCuYDs7jdglTrLBNyFgHY7ZA", "UCuYDs7jdglTrLBNyFgHY7ZA", "", "", "", "", KG],
    ["account:spotify:erika-isac", "talent:erika-isac", "spotify", "", "", "", "", "224500", "2026-11-01", "third_party", CHART_ERIKA],
    ["account:instagram:raresmaris", "talent:rares-maris", "instagram", "raresmaris", "https://www.instagram.com/raresmaris/", "", "yes", "151355", "2026-12-08", "platform", WBT_SOCIAL],
    ["account:tiktok:marisrares", "talent:rares-maris", "tiktok", "marisrares", "https://www.tiktok.com/@marisrares", "", "", "", "", "", GTU],
    ["account:youtube:raresmaris", "talent:rares-maris", "youtube", "raresmaris", "https://www.youtube.com/channel/UC0fFhAcvNI5cRgZODXN_29Q", "UC0fFhAcvNI5cRgZODXN_29Q", "", "", "", "", KG],
    ["account:spotify:rares-maris", "talent:rares-maris", "spotify", "", "", "", "", "597000", "2026-11-01", "third_party", SOUNDCHARTS],
    ["account:instagram:idkxsh", "talent:idk", "instagram", "idkxsh", "https://www.instagram.com/idkxsh/", "", "yes", "133564", "2026-12-08", "platform", WBT_SOCIAL],
]
write("accounts.csv", ACC_H, accs)

# ── talents.csv ──────────────────────────────────────────────────────────────
TAL_H = ["talent_id", "stage_name", "legal_name", "talent_type", "niche_topics", "languages", "city", "country",
         "management_agency_id", "label_id", "status", "official_site", "booking_contact", "evidence_url",
         "evidence_type", "confidence"]
tals = [
    ["talent:selly", "Selly", "Andrei Șelaru", "influencer", "entertainment; humor; lifestyle; vlogging", "Romanian", "Bucharest", "Romania", "agency:wbt", "", "active", "https://selly.ro/", "business@selly.ro", WBTPORT, "agency_portfolio", "CONFIRMED"],
    ["talent:erika-isac", "Erika Isac", "", "artist", "pop-urban; hip-hop; trap", "Romanian", "", "Romania", "agency:wbt", "company:global-records", "active", "", "", GR, "agency_portfolio", "CONFIRMED"],
    ["talent:rares-maris", "Rareș", "Rareș Mariș", "artist", "pop", "Romanian", "", "Romania", "agency:wbt", "company:global-records", "active", "", "", GR, "agency_portfolio", "CONFIRMED"],
    ["talent:idk", "IDK", "", "artist", "trap; hip-hop", "Romanian", "", "Romania", "", "", "active", "", "", NIB, "press_release", "CONFIRMED"],
]
write("talents.csv", TAL_H, tals)

# ── talent_brand_history.csv ─────────────────────────────────────────────────
TBH_H = ["talent_id", "brand_id", "brand_name", "brand_category", "brand_subcategory", "parent_group_id",
         "partnership_type", "campaign_name", "start_date", "end_date", "is_competitor_of_campaign_brand",
         "overlaps_campaign_period", "evidence_url", "evidence_type", "confidence"]
tbh = [
    ["talent:selly", "brand:coca-cola", "Coca-Cola", "Food & drink", "soft drinks", "group:the-coca-cola-company", "campaign", "Coca-Cola on Tour", "2026-05-25", "2026-11-13", "no", "yes", SELLY_IG, "talent_post", "CONFIRMED"],
    ["talent:selly", "brand:emag", "eMAG", "Retail", "electronics & e-commerce", "", "campaign", "iZi to Win (NIBIRU)", "2026-06-21", "2026-11-06", "no", "yes", EMAG_NIB, "press_release", "CORROBORATED"],
    ["talent:selly", "brand:banca-transilvania", "Banca Transilvania", "Finance", "bank", "", "sponsored_post", "", "2026-06-08", "2026-12-09", "no", "yes", "https://www.instagram.com/p/Dd7TM5yDvir/", "talent_post", "CONFIRMED"],
    ["talent:selly", "brand:lidl", "Lidl", "Retail", "grocery", "group:schwarz-group", "sponsored_post", "", "2026-05-27", "2026-08-16", "no", "yes", "https://www.instagram.com/p/DcHESc2tLLa/", "talent_post", "CONFIRMED"],
    ["talent:selly", "brand:mobilfox", "Mobilfox", "Retail", "phone accessories", "", "sponsored_post", "", "2026-06-20", "2026-06-30", "no", "yes", "https://www.youtube.com/watch?v=nIcjfF0nf3A", "talent_post", "CONFIRMED"],
    ["talent:selly", "brand:hartia-elfi", "Hârtia Elfi", "Household", "paper products", "", "sponsored_post", "", "2026-01-04", "2026-06-30", "no", "yes", "https://www.youtube.com/watch?v=MPLeOnJmESY", "talent_post", "CONFIRMED"],
    ["talent:selly", "brand:aqua-carpatica", "Aqua Carpatica", "Food & drink", "bottled water", "", "sponsored_post", "", "2026-01-13", "2026-02-17", "no (adjacent: competes with Dorna, same group as Coca-Cola)", "no", "https://www.youtube.com/watch?v=CzatF27KNY4", "talent_post", "CONFIRMED"],
    ["talent:selly", "brand:tohani", "Tohani", "Food & drink", "wine", "", "sponsored_post", "", "2026-02-02", "2026-02-17", "no", "no", "https://www.youtube.com/watch?v=7w5xKhcruyk", "talent_post", "CONFIRMED"],
    ["talent:selly", "brand:yabbadabbadoo", "YabbaDabbaDoo", "", "", "", "sponsored_post", "", "2026-01-14", "2026-01-14", "no", "no", "https://www.youtube.com/watch?v=tfirSy1aS-o", "talent_post", "CONFIRMED"],
    ["talent:selly", "brand:elis-pavaje", "Elis Pavaje", "Services", "construction materials", "", "sponsored_post", "", "2026-10-13", "2026-10-14", "no", "no", "https://www.youtube.com/watch?v=_hsP_jOHFNQ", "talent_post", "CONFIRMED"],
    ["talent:selly", "brand:bubble-pop", "Bubble Pop", "", "", "", "campaign", "When pop culture meets Bubble Pop", "2026", "2026", "no", "unknown", "https://www.instagram.com/p/DT3MmHZjIjL/", "agency_portfolio", "CONFIRMED"],
    ["talent:selly", "brand:puma", "Puma", "Fashion & accessories", "sportswear", "", "ambassador", "", "", "", "no", "unknown", FAVIKON, "third_party_tracker", "UNVERIFIED"],
    ["talent:erika-isac", "brand:coca-cola", "Coca-Cola", "Food & drink", "soft drinks", "group:the-coca-cola-company", "campaign", "Coca-Cola on Tour", S, E, "no", "yes", MMB, "award_credit", "CONFIRMED"],
    ["talent:erika-isac", "brand:coca-cola", "Coca-Cola", "Food & drink", "soft drinks", "group:the-coca-cola-company", "event_performance", "Coke Studio at Neversea", "2023-07", "2023-07", "no", "no", NEVERSEA, "talent_post", "UNVERIFIED"],
    ["talent:erika-isac", "brand:nike", "Nike", "Fashion & accessories", "sportswear", "", "campaign", "", "2026", "2026", "no", "unknown", "https://www.instagram.com/p/DX9RE1-M5sc/", "agency_portfolio", "CONFIRMED"],
    ["talent:rares-maris", "brand:coca-cola", "Coca-Cola", "Food & drink", "soft drinks", "group:the-coca-cola-company", "campaign", "Coca-Cola on Tour", S, E, "no", "yes", MMB, "award_credit", "CONFIRMED"],
    ["talent:rares-maris", "brand:the-coca-cola-company", "The Coca-Cola Company", "Food & drink", "soft drinks", "group:the-coca-cola-company", "campaign", "When one twist isn't enough", "2026", "2026", "no", "unknown", MMB, "award_credit", "CONFIRMED"],
    ["talent:idk", "brand:coca-cola", "Coca-Cola", "Food & drink", "soft drinks", "group:the-coca-cola-company", "event_performance", "Coca-Cola on Tour (NIBIRU concert)", "2026", "2026", "no", "yes", NIB, "press_release", "CONFIRMED"],
]
write("talent_brand_history.csv", TBH_H, tbh)

# ── content.csv ──────────────────────────────────────────────────────────────
CON_H = ["content_id", "platform", "account_id", "creator_id", "content_url", "publication_date", "format",
         "brand_id", "campaign_id", "promotion_type", "paid_label_visible", "song_id", "views", "likes",
         "comments", "shares", "metrics_checked_at", "evidence_type"]
cons = [
    ["content:ig-selly-2026-05-25-cokeontour", "instagram", "account:instagram:selly", "talent:selly", SELLY_IG, "2026-05-25", "post", "brand:coca-cola", C, "paid", "yes", "", "", "", "", "", TODAY, "talent_post"],
    ["content:yt-selly-pauza-scurta-coca-cola", "youtube", "account:youtube:selly", "talent:selly", SELLY_YT, "", "short", "brand:coca-cola", C, "paid", "yes", "", "", "", "", "", TODAY, "talent_post"],
    ["content:ig-wbt-coke-on-tour-awards", "instagram", "", "agency:wbt", WBTAWARD, "2026-11-13", "post", "brand:coca-cola", C, "organic", "no", "", "", "", "", "", TODAY, "agency_portfolio"],
    ["content:tv-spot-coke-on-tour", "tv", "", "company:multi-media-est", MME, "2026-05", "tv_spot", "brand:coca-cola", C, "brand_owned", "no", "", "", "", "", "", TODAY, "agency_portfolio"],
    ["content:web-voteaza-orasul", "web", "", "brand:coca-cola", VOTE, "2026-05", "article", "brand:coca-cola", C, "brand_owned", "no", "", "", "", "", "", TODAY, "brand_site"],
    ["content:web-godmother-case-study", "web", "", "agency:godmother", GOD, "2026", "article", "brand:coca-cola", C, "brand_owned", "no", "", "", "", "", "", TODAY, "agency_portfolio"],
    ["content:yt-exploring-nibiru-before-sunset", "youtube", "", "", NIB_VLOG, "2026-08-04", "youtube_video", "", "", "unknown", "unknown", "", "", "", "", "", TODAY, "other"],
]
write("content.csv", CON_H, cons)

# ── songs.csv ────────────────────────────────────────────────────────────────
SONG_H = ["song_id", "title", "artist_ids_with_roles", "label_id", "release_date", "isrc", "spotify_url",
          "youtube_url", "usage_in_campaign", "plays_or_views", "metrics_checked_at", "evidence_url", "confidence"]
songs = [
    ["song:dar-ar-naiba-dragoste-in-tine", "Dar-ar naiba dragoste în tine", "talent:rares-maris=main;talent:erika-isac=main", "company:global-records", "", "", "", "", "unverified (v2: content_background)", "", TODAY, "https://chartmetric.com/track/79598740", "UNVERIFIED"],
    ["song:idk-nr-1", "NR 1", "talent:idk=main", "", "", "", "", "", "unverified (v2: performed_live)", "", TODAY, "https://kworb.net/spotify/country/ro_weekly_totals.html", "UNVERIFIED"],
    ["song:idk-cleopatra", "CLEOPATRA", "talent:idk=main", "", "", "", "", "", "unverified (v2: performed_live)", "", TODAY, "https://kworb.net/spotify/country/ro_daily_totals.html", "UNVERIFIED"],
    ["song:erika-isac-macarena", "Macarena", "talent:erika-isac=main", "", "", "", "", "", "unverified (v2: performed_live)", "", TODAY, "https://www.womeninmusic.ro/echo_speakers/erika-isac/", "UNVERIFIED"],
]
write("songs.csv", SONG_H, songs)

# ── events.csv ───────────────────────────────────────────────────────────────
EV_H = ["event_id", "name", "event_type", "city", "venue", "start_date", "end_date", "organizer_id",
        "sponsor_ids", "talent_ids", "brand_integration", "attendance", "campaign_id", "evidence_url", "confidence"]
evs = [
    ["event:gust-obor-kickoff", "Coke on Tour launch party", "launch_event", "Bucharest", "Gust Obor", "2026-05", "2026-05", "agency:godmother", "brand:coca-cola", "", "Reveal of the rebuilt DJ tour bus; Coca-Cola photo booth", "", C, GOD, "CONFIRMED"],
    ["event:coke-on-tour-bus-tour", "Coke on Tour bus tour", "tour_stop", "", "", "2026-05", "2026-07", "agency:godmother", "brand:coca-cola", "", "Tour cities chosen by public vote (Iași 19%, Craiova 13.1%)", "", C, VOTE, "CORROBORATED"],
    ["festival:nostalgia", "Nostalgia 2026", "festival", "Bucharest", "Băneasa", "2026-06-25", "2026-06-28", "", "", "", "25 ticket prizes", "", C, TC, "CONFIRMED"],
    ["festival:kapital", "Kapital 2026 (cancelled)", "festival", "Bucharest", "Arena Națională", "2026-07-03", "2026-07-05", "", "", "", "25 ticket prizes, converted to cash after cancellation (Act adițional 2)", "", C, TC, "CONFIRMED"],
    ["festival:beach-please", "Beach, Please! 2026", "festival", "Costinești", "", "2026-07-08", "2026-07-12", "", "brand:coca-cola", "", "15 m Coca-Cola observation installation; dance-floor games; photo experiences; 25 ticket prizes", "", C, NIB, "CONFIRMED"],
    ["festival:electric-castle", "Electric Castle 2026", "festival", "Bonțida", "Banffy Castle", "2026-07-16", "2026-07-19", "", "", "", "25 ticket prizes", "", C, TC, "CONFIRMED"],
    ["event:coke-on-tour-nibiru-hub", "Coca-Cola space and redemption center at NIBIRU", "pop_up", "", "NIBIRU resort", "2026-07-16", "2026-08-23", "", "brand:coca-cola", "talent:idk", "Relaxation space, artist meet-ups, prize redemption (Sun–Thu 20:00–00:00; Fri–Sat 20:00–02:00)", "", C, CRNH, "CONFIRMED"],
    ["event:idk-concert-nibiru-2026", "IDK concert at the Coca-Cola space", "concert", "", "NIBIRU resort", "", "", "", "brand:coca-cola", "talent:idk", "Coca-Cola music spot; 'drew a large crowd'", "", C, NIB, "CONFIRMED"],
    ["event:coke-on-tour-redemption-terrace", "Prize redemption point (restaurant upper terrace)", "pop_up", "", "Restaurant upper terrace (URL slug 'crn-kfc')", "", "", "", "brand:coca-cola", "", "Prize redemption (Fri–Sat 20:00–02:00; Sun 20:00–24:00)", "", C, CRNKFC, "UNVERIFIED"],
    ["festival:nibiru-retrograde", "Nibiru Retrograde 2026", "festival", "", "NIBIRU resort", "2026-08-28", "2026-08-30", "", "", "", "100 subscription prizes", "", C, TC, "CONFIRMED"],
]
write("events.csv", EV_H, evs)

# ── timeline.csv ─────────────────────────────────────────────────────────────
TL_H = ["date", "date_status", "activity", "location", "entity_ids", "description", "source_url"]
tl = [
    ["2026-04-30", "CONFIRMED", "Rules amended", "Romania", f"{C};company:coca-cola-hbc-romania", "Act adițional 2 (notarized no. 342) registered; dates unchanged.", TC],
    ["2026-05-04", "CONFIRMED", "Campaign start", "Romania", f"{C};brand:coca-cola", "Code promotion opens at 10:00:00.", TC],
    ["2026-05", "CONFIRMED", "Launch party", "Bucharest (Gust Obor)", "event:gust-obor-kickoff;agency:godmother", "Rebuilt tour bus revealed.", GOD],
    ["2026-05-25", "CONFIRMED", "Selly paid post", "Instagram", f"talent:selly;{C}", "Instagram post with #CokeOnTour #AD.", SELLY_IG],
    ["2026-05-29", "CONFIRMED", "Second promo phase", "Romania", C, "'Cumpără Coca-Cola și poți câștiga sunetul verii' phase starts (from v1; not re-checked).", P2],
    ["2026-06-15", "ESTIMATED", "Phase change", "Romania", C, "Sources disagree: v1 says initial end date before an extension; v2 says phase-1 cutoff. The rules give one period, 04.05–15.07.", GOD],
    ["2026-06-25", "CONFIRMED", "Nostalgia festival (prize)", "Bucharest", "festival:nostalgia", "Festival dates 25–28 June.", TC],
    ["2026-07-03", "CONFIRMED", "Kapital festival cancelled", "Bucharest", "festival:kapital;agency:syscom-digital", "Kapital prizes replaced with cash value.", TC],
    ["2026-07-08", "CONFIRMED", "Beach, Please! activation", "Costinești", "festival:beach-please;brand:coca-cola", "15 m Coca-Cola installation; festival 8–12 July.", NIB],
    ["2026-07-15", "CONFIRMED", "Campaign end", "Romania", C, "Code promotion closes at 23:59:59.", TC],
    ["2026-07-16", "CONFIRMED", "NIBIRU redemption center opens", "NIBIRU resort", "event:coke-on-tour-nibiru-hub", "Open until 23.08.2026.", CRNH],
    ["2026-07-16", "CONFIRMED", "Electric Castle (prize)", "Bonțida", "festival:electric-castle", "Festival dates 16–19 July.", TC],
    ["2026-08-23", "CONFIRMED", "NIBIRU redemption center closes", "NIBIRU resort", "event:coke-on-tour-nibiru-hub", "", CRNH],
    ["2026-08-28", "CONFIRMED", "Nibiru Retrograde (prize)", "NIBIRU resort", "festival:nibiru-retrograde", "Festival dates 28–30 August.", TC],
    ["2026-11-10", "CONFIRMED", "MMB Music x Brands Awards", "Bucharest", f"{C};award:mmb-2026-grand-prix", "Grand Prix, Gold and Bronze.", BIZ],
    ["2026-11-13", "CONFIRMED", "WBT posts the awards", "Instagram", f"agency:wbt;{C}", "Agency post crediting Erika Isac, Rareș and Selly.", WBTAWARD],
]
write("timeline.csv", TL_H, tl)

# ── people.csv ───────────────────────────────────────────────────────────────
PPL_H = ["person_id", "name", "title", "organization_id", "campaign_role", "public_profile_url", "evidence_url", "confidence"]
ppl = [
    ["person:iuliana-nedelcu", "Iuliana Nedelcu", "Senior Director Marketing", "company:coca-cola-hbc-romania", "none (appointed 2026-09, after the campaign)", "", AMCHAM, "UNVERIFIED"],
    ["person:amruta-vaidya", "Amruta Vaidya", "General Manager", "company:coca-cola-hbc-romania", "none known", "", BR, "UNVERIFIED"],
    ["person:rachel-ring", "Rachel Ring", "Global Music Marketing Lead", "", "jury", "", BIZ, "UNVERIFIED"],
    ["person:catalin-dobre", "Cătălin Dobre", "Chief Creative Officer", "agency:mccann", "jury", "", BIZ, "UNVERIFIED"],
]
write("people.csv", PPL_H, ppl)

# ── competitor_campaigns.csv ─────────────────────────────────────────────────
CC_H = ["campaign_name", "brand_id", "parent_group_id", "subcategory", "market", "start_date", "end_date",
        "talent_ids", "agency_ids", "notes", "evidence_url"]
ccs = [
    ["Doza de Amintiri Offline", "brand:pepsi", "group:pepsico", "soft drinks", "Romania", "2026-05", "2026-08", "", "", "Pepsi 60 years in Romania: retro exhibition and new flavors (dates from v2, not re-checked).", PEPSI],
    ["Pepsi – Webstock Gold, Best Influencer Marketing Campaign", "brand:pepsi", "group:pepsico", "soft drinks", "Romania", "", "", "", "", "Beat Coca-Cola on Tour in the same Webstock category; campaign name not stated on the page.", WS1],
]
write("competitor_campaigns.csv", CC_H, ccs)

# ── kpis.csv ─────────────────────────────────────────────────────────────────
K_H = ["kpi", "value", "unit", "measurement_period", "source_url", "data_classification", "confidence"]
kpis = [
    ["Total prizes", "201", "prizes", f"{S} to {E}", TC, "ACTUAL", "CONFIRMED"],
    ["Prize split", "1 grand prize; 25 each Nostalgia, Kapital, Beach Please, Electric Castle; 100 Nibiru subscriptions", "prizes", f"{S} to {E}", TC, "ACTUAL", "CONFIRMED"],
    ["Daily max code entries per user", "5", "entries/day", f"{S} to {E}", TC, "TARGET", "CONFIRMED"],
    ["Vote the city – Iași share", "19", "percent", "2026-05", VOTE, "ACTUAL", "CONFIRMED"],
    ["Vote the city – Craiova share", "13.1", "percent", "2026-05", VOTE, "ACTUAL", "CONFIRMED"],
    ["Beach, Please! installation height", "15", "metres", "2026-07", NIB, "ACTUAL", "CONFIRMED"],
    ["MMB 2026 awards won", "3", "awards", "2026-11", MMB, "ACTUAL", "CONFIRMED"],
    ["Webstock nominations", "2", "nominations", "2027 edition", WS1, "ACTUAL", "CONFIRMED"],
    ["Sales uplift", "", "percent", "2026-Q2/Q3", "", "ACTUAL", "UNKNOWN"],
    ["Codes entered / participants", "", "count", f"{S} to {E}", "", "ACTUAL", "UNKNOWN"],
]
write("kpis.csv", K_H, kpis)

# ── awards.csv ───────────────────────────────────────────────────────────────
AW_H = ["award_id", "award_show", "year", "category", "result", "level", "credited_entity_ids", "credited_as_listed", "source_url"]
CRED_IDS = "talent:erika-isac;talent:rares-maris;talent:selly;talent:idk;brand:coca-cola;agency:mccann;agency:wpp-media;agency:godmother;company:global-records"
CRED_TXT = "Erika Isac, Rares, Selly, IDK, Coca-Cola, McCann, WPP Media, Godmother, Global Records"
aws = [
    ["award:mmb-2026-grand-prix", "MMB Music x Brands Awards", "2026", "Grand Prix", "WIN", "Grand Prix", CRED_IDS, CRED_TXT, MMB],
    ["award:mmb-2026-gold-best-live-music-x-brand-experience", "MMB Music x Brands Awards", "2026", "Best Live Music × Brand Experience", "WIN", "Gold", CRED_IDS, CRED_TXT, MMB],
    ["award:mmb-2026-bronze-best-brand-integration-in-music-content", "MMB Music x Brands Awards", "2026", "Best Brand Integration in Music Content", "WIN", "Bronze", CRED_IDS, CRED_TXT, MMB],
    ["award:mmb-2026-special-best-brand", "MMB Music x Brands Awards", "2026", "Special Award: Best Brand (Music's Strongest Ally)", "WIN", "Special", "brand:coca-cola", "COCA-COLA (brand award, not this campaign entry)", MMB],
    ["award:webstock-best-influencer-marketing-campaign", "Webstock Awards", "2027", "Best Influencer Marketing Campaign", "NOMINATION", "Nominee", "brand:coca-cola", "Coca-Cola On Tour (Coca-Cola)", WS1],
    ["award:webstock-best-digital-experience-innovation-campaign", "Webstock Awards", "2027", "Best Digital Experience & Innovation Campaign", "NOMINATION", "Nominee", "brand:coca-cola", "Coke On Tour (Coca-Cola)", WS2],
]
write("awards.csv", AW_H, aws)

# ── financials.csv ───────────────────────────────────────────────────────────
F_H = ["item", "value", "currency", "classification", "applies_to_id", "assumptions", "source_url"]
fins = [
    ["Total prize pool value", "272660.49", "RON", "CONFIRMED", C, "As stated in the rules (sec. 6.2)", TC],
    ["Grand prize value", "72062.89", "RON", "CONFIRMED", C, "Incl. VAT", TC],
    ["Grand prize value incl. tax", "80002.89", "RON", "CONFIRMED", C, "Incl. VAT and income tax", TC],
    ["Grand prize transport reimbursement limit", "7000.00", "RON", "CONFIRMED", C, "Maximum allowance for the grand-prize winner (v2; not re-checked)", TC],
    ["Kapital grand prize cash replacement", "9807.92", "RON", "CONFIRMED", "festival:kapital", "Incl. VAT, per Act adițional 2 (v2; not re-checked verbatim)", TC],
    ["Kapital weekly prize cash replacement", "683.10", "RON", "CONFIRMED", "festival:kapital", "Incl. VAT, per Act adițional 2 (v2; not re-checked verbatim)", TC],
    ["Experiential & BTL production", "425000", "EUR", "ESTIMATED", C, "v1 model estimate, unsourced: bus overhaul and 15 m installation", ""],
    ["Talent & influencer fees (total)", "200000", "EUR", "ESTIMATED", C, "v1 model estimate, unsourced: 4 top-tier local talents; not per talent", ""],
    ["Media buying", "650000", "EUR", "ESTIMATED", C, "v1 model estimate, unsourced: national omnichannel laydown over 10 weeks", ""],
    ["Creative & AV production", "250000", "EUR", "ESTIMATED", C, "v1 model estimate, unsourced", ""],
]
write("financials.csv", F_H, fins)

# ── relationships.csv ────────────────────────────────────────────────────────
R_H = ["source_id", "relationship_type", "target_id", "role", "properties", "campaign_id", "valid_from",
       "valid_to", "evidence_url", "evidence_type", "confidence", "notes"]
NONE = "none"


def rel(s, t, o, role="", props="", camp=C, vf=S, vt=E, url=TC, et="official_rules", conf="CONFIRMED", notes=""):
    return [s, t, o, role, props or NONE, camp, vf, vt, url, et, conf, notes or NONE]


rels = [
    rel(C, "FOR_BRAND", "brand:coca-cola", "main_sponsor"),
    rel(C, "RUN_BY", "company:coca-cola-hbc-romania", "organizer"),
    rel(C, "RUN_BY", "company:coca-cola-services-sa", "platform_operator", "scope=website;mechanism;database;draws"),
    rel("agency:syscom-digital", "CREDITED_ON", C, "promotion_administration", "scope=rules;supervision;prize allocation;winner management"),
    rel("agency:mccann", "CREDITED_ON", C, "creative", url=MMB, et="award_credit", notes="Role inferred; the award credit list does not label roles"),
    rel("agency:wpp-media", "CREDITED_ON", C, "media", url=MMB, et="award_credit", notes="Role inferred; the award credit list does not label roles"),
    rel("agency:godmother", "CREDITED_ON", C, "experiential", "scope=tour bus;launch party", url=GOD, et="agency_portfolio"),
    rel("company:global-records", "CREDITED_ON", C, "talent", url=MMB, et="award_credit", notes="Role inferred; label of Erika Isac and Rareș, operates WBT"),
    rel("company:multi-media-est", "CREDITED_ON", C, "production", url=MME, et="agency_portfolio", conf="UNVERIFIED", notes="From v1/v2; not re-checked"),
    rel("talent:selly", "PARTICIPATED_IN", C, "content_creator", "deliverables=paid Instagram post;paid YouTube video", url=MMB, et="award_credit",
        notes="v2 calls him ambassador with festival hosting; not confirmed"),
    rel("talent:erika-isac", "PARTICIPATED_IN", C, "featured_artist", url=MMB, et="award_credit", notes="Exact deliverables not published"),
    rel("talent:rares-maris", "PARTICIPATED_IN", C, "featured_artist", url=MMB, et="award_credit", notes="Exact deliverables not published"),
    rel("talent:idk", "PARTICIPATED_IN", C, "performer", "deliverables=concert at NIBIRU", vf="2026-07-16", vt="2026-08-23", url=NIB, et="press_release",
        notes="Concert date not published; period = NIBIRU hub opening"),
    rel("talent:selly", "REPRESENTED_BY", "agency:wbt", "", "exclusive=unknown", camp="", vf="2018", vt="2026", url=WBTPORT, et="agency_portfolio",
        notes="Also on GTU roster 2018 (Forbes) and influencermarketing.ro"),
    rel("talent:erika-isac", "REPRESENTED_BY", "agency:wbt", "", "exclusive=unknown", camp="", vf="2025", vt="2026", url=WBTPORT, et="agency_portfolio"),
    rel("talent:rares-maris", "REPRESENTED_BY", "agency:wbt", "", "exclusive=unknown", camp="", vf="2025", vt="2026", url=WBTPORT, et="agency_portfolio"),
    rel("talent:erika-isac", "SIGNED_TO", "company:global-records", "", "contract_type=unknown", camp="", vf="", vt="", url=GR, et="agency_portfolio"),
    rel("talent:rares-maris", "SIGNED_TO", "company:global-records", "", "contract_type=unknown", camp="", vf="", vt="", url=GR, et="agency_portfolio"),
    rel("agency:wbt", "IN_GROUP", "company:global-records", "operated_by", camp="", vf="", vt="", url=KG, et="other",
        notes="IN_GROUP used for agency→owner; graph note: Global Records operates wbt.ro"),
    rel("brand:coca-cola", "IN_GROUP", "group:the-coca-cola-company", camp="", vf="", vt="", url=KG, et="other"),
    rel("brand:the-coca-cola-company", "IN_GROUP", "group:the-coca-cola-company", camp="", vf="", vt="", url=KG, et="other"),
    rel("brand:pepsi", "IN_GROUP", "group:pepsico", camp="", vf="", vt="", url=KG, et="other"),
    rel("brand:lidl", "IN_GROUP", "group:schwarz-group", camp="", vf="", vt="", url=KG, et="other"),
    rel("company:coca-cola-services-sa", "IN_GROUP", "group:the-coca-cola-company", "affiliate", camp="", vf="", vt=""),
    rel("brand:coca-cola", "COMPETES_WITH", "brand:pepsi", "", "basis=same subcategory and market;different groups", camp="", vf="", vt="", url=KG, et="other"),
    rel(C, "IN_MARKET", "market:ro"),
    rel(C, "WON_AWARD", "award:mmb-2026-grand-prix", "", "result=win", vf="2026-11-10", vt="2026-11-10", url=MMB, et="award_credit"),
    rel(C, "WON_AWARD", "award:mmb-2026-gold-best-live-music-x-brand-experience", "", "result=win;level=gold", vf="2026-11-10", vt="2026-11-10", url=MMB, et="award_credit"),
    rel(C, "WON_AWARD", "award:mmb-2026-bronze-best-brand-integration-in-music-content", "", "result=win;level=bronze", vf="2026-11-10", vt="2026-11-10", url=MMB, et="award_credit"),
    rel(C, "WON_AWARD", "award:webstock-best-influencer-marketing-campaign", "", "result=nomination", vf="", vt="", url=WS1, et="award_credit"),
    rel(C, "WON_AWARD", "award:webstock-best-digital-experience-innovation-campaign", "", "result=nomination", vf="", vt="", url=WS2, et="award_credit"),
    rel("brand:coca-cola", "WON_AWARD", "award:mmb-2026-special-best-brand", "", "result=win", camp="", vf="2026-11-10", vt="2026-11-10", url=MMB, et="award_credit",
        notes="Brand-level award, not this campaign"),
    # Activations
    rel(C, "ACTIVATED_AT", "festival:beach-please", "on-site activation + prize tickets", vf="2026-07-08", vt="2026-07-12", url=NIB, et="press_release",
        notes="ACTIVATED_AT matches the existing graph predicate"),
    rel(C, "ACTIVATED_AT", "festival:nostalgia", "prize tickets", vf="2026-06-25", vt="2026-06-28"),
    rel(C, "ACTIVATED_AT", "festival:kapital", "prize tickets (cancelled; cash)", vf="2026-07-03", vt="2026-07-05"),
    rel(C, "ACTIVATED_AT", "festival:electric-castle", "prize tickets", vf="2026-07-16", vt="2026-07-19"),
    rel(C, "ACTIVATED_AT", "festival:nibiru-retrograde", "prize subscriptions", vf="2026-08-28", vt="2026-08-30"),
    rel("brand:coca-cola", "SPONSORS", "festival:beach-please", "", vf="2026-07-08", vt="2026-07-12", url=NIB, et="press_release"),
    rel("event:gust-obor-kickoff", "PART_OF_CAMPAIGN", C, vf="2026-05", vt="2026-05", url=GOD, et="agency_portfolio"),
    rel("event:gust-obor-kickoff", "ORGANIZED_BY", "agency:godmother", vf="2026-05", vt="2026-05", url=GOD, et="agency_portfolio"),
    rel("event:coke-on-tour-bus-tour", "PART_OF_CAMPAIGN", C, vf="2026-05", vt="2026-07", url=GOD, et="agency_portfolio"),
    rel("event:coke-on-tour-bus-tour", "ORGANIZED_BY", "agency:godmother", vf="2026-05", vt="2026-07", url=GOD, et="agency_portfolio"),
    rel("event:coke-on-tour-nibiru-hub", "PART_OF_CAMPAIGN", C, vf="2026-07-16", vt="2026-08-23", url=CRNH, et="brand_site"),
    rel("event:coke-on-tour-redemption-terrace", "PART_OF_CAMPAIGN", C, vf="", vt="", url=CRNKFC, et="brand_site", conf="UNVERIFIED"),
    rel("event:idk-concert-nibiru-2026", "PART_OF_CAMPAIGN", C, vf="", vt="", url=NIB, et="press_release"),
    rel("talent:idk", "PERFORMED_AT", "event:idk-concert-nibiru-2026", vf="", vt="", url=NIB, et="press_release"),
    # Content
    rel("talent:selly", "CREATED", "content:ig-selly-2026-05-25-cokeontour", vf="2026-05-25", vt="2026-05-25", url=SELLY_IG, et="talent_post"),
    rel("content:ig-selly-2026-05-25-cokeontour", "PROMOTES", "brand:coca-cola", "", "promotion_type=paid", vf="2026-05-25", vt="2026-05-25", url=SELLY_IG, et="talent_post"),
    rel("content:ig-selly-2026-05-25-cokeontour", "PART_OF_CAMPAIGN", C, vf="2026-05-25", vt="2026-05-25", url=SELLY_IG, et="talent_post"),
    rel("talent:selly", "CREATED", "content:yt-selly-pauza-scurta-coca-cola", vf="", vt="", url=SELLY_YT, et="talent_post"),
    rel("content:yt-selly-pauza-scurta-coca-cola", "PROMOTES", "brand:coca-cola", "", "promotion_type=paid", vf="", vt="", url=SELLY_YT, et="talent_post",
        notes="'@Coca-Cola #ad' in title; link to this campaign assumed from the period"),
    rel("agency:wbt", "CREATED", "content:ig-wbt-coke-on-tour-awards", vf="2026-11-13", vt="2026-11-13", url=WBTAWARD, et="agency_portfolio"),
    rel("company:multi-media-est", "CREATED", "content:tv-spot-coke-on-tour", vf="2026-05", vt="2026-05", url=MME, et="agency_portfolio", conf="UNVERIFIED"),
    rel("content:tv-spot-coke-on-tour", "PART_OF_CAMPAIGN", C, url=MME, et="agency_portfolio", conf="UNVERIFIED"),
    # People
    rel("person:iuliana-nedelcu", "WORKS_AT", "company:coca-cola-hbc-romania", "", "title=Senior Director Marketing", camp="", vf="2026-09", vt="", url=AMCHAM, et="press_release", conf="UNVERIFIED"),
    rel("person:amruta-vaidya", "WORKS_AT", "company:coca-cola-hbc-romania", "", "title=General Manager", camp="", vf="", vt="", url=BR, et="trade_press", conf="UNVERIFIED"),
    rel("person:catalin-dobre", "WORKS_AT", "agency:mccann", "", "title=Chief Creative Officer", camp="", vf="", vt="", url=BIZ, et="trade_press", conf="UNVERIFIED"),
    # Songs (unconfirmed campaign usage, kept as artist facts)
    rel("talent:rares-maris", "PERFORMS", "song:dar-ar-naiba-dragoste-in-tine", "main", camp="", vf="", vt="", url="https://chartmetric.com/track/79598740", et="third_party_tracker", conf="UNVERIFIED"),
    rel("talent:erika-isac", "PERFORMS", "song:dar-ar-naiba-dragoste-in-tine", "main", camp="", vf="", vt="", url="https://chartmetric.com/track/79598740", et="third_party_tracker", conf="UNVERIFIED"),
    rel("talent:idk", "PERFORMS", "song:idk-nr-1", "main", camp="", vf="", vt="", url="https://kworb.net/spotify/country/ro_weekly_totals.html", et="third_party_tracker", conf="UNVERIFIED"),
    rel("talent:idk", "PERFORMS", "song:idk-cleopatra", "main", camp="", vf="", vt="", url="https://kworb.net/spotify/country/ro_daily_totals.html", et="third_party_tracker", conf="UNVERIFIED"),
    rel("talent:erika-isac", "PERFORMS", "song:erika-isac-macarena", "main", camp="", vf="", vt="", url="https://www.womeninmusic.ro/echo_speakers/erika-isac/", et="other", conf="UNVERIFIED"),
    rel("talent:rares-maris", "COLLABORATED_WITH", "talent:erika-isac", "", "context=song", camp="", vf="", vt="", url="https://chartmetric.com/track/79598740", et="third_party_tracker", conf="UNVERIFIED"),
    # Related campaign of the same brand group
    rel("campaign:when-one-twist-isnt-enough", "FOR_BRAND", "brand:the-coca-cola-company", "main_sponsor", camp="campaign:when-one-twist-isnt-enough", vf="2026", vt="2026", url=MMB, et="award_credit"),
    rel("talent:rares-maris", "PARTICIPATED_IN", "campaign:when-one-twist-isnt-enough", "featured_artist", camp="campaign:when-one-twist-isnt-enough", vf="2026", vt="2026", url=MMB, et="award_credit"),
    rel("agency:vml-romania", "CREDITED_ON", "campaign:when-one-twist-isnt-enough", "creative", camp="campaign:when-one-twist-isnt-enough", vf="2026", vt="2026", url=MMB, et="award_credit"),
    rel("campaign:when-one-twist-isnt-enough", "WON_AWARD", "award:mmb-2026-gold-best-artist-x-brand-collaboration", "", "result=win;level=gold", camp="campaign:when-one-twist-isnt-enough", vf="2026-11-10", vt="2026-11-10", url=MMB, et="award_credit"),
    rel("campaign:pepsi-doza-de-amintiri-offline", "FOR_BRAND", "brand:pepsi", "main_sponsor", camp="campaign:pepsi-doza-de-amintiri-offline", vf="2026-05", vt="2026-08", url=PEPSI, et="trade_press", conf="UNVERIFIED"),
]
# HAS_ACCOUNT for every account
for a in accs:
    rels.append(rel(a[1], "HAS_ACCOUNT", a[0], "", f"verified={a[6] or 'unknown'}", camp="", vf="", vt="", url=a[10],
                    et="other" if a[10].startswith("internal:") else ("third_party_tracker" if a[9] == "third_party" else "other"),
                    conf="CONFIRMED" if a[6] == "yes" else "UNVERIFIED"))
write("relationships.csv", R_H, rels)

# ── gaps.csv ─────────────────────────────────────────────────────────────────
G_H = ["gap", "entity_id", "graph_question", "why_it_matters", "suggested_source"]
gaps = [
    ["Talent fees and contract terms (exclusivity, term)", "talent:selly;talent:erika-isac;talent:rares-maris;talent:idk", "Q2;Q3", "Needed for exclusivity checks and revenue", "Internal contracts (WBT / Global Records)"],
    ["Exact deliverables and role of each talent", C, "Q1;Q4", "Only award credits; roles for Erika Isac and Rareș are not public", "WBT campaign brief; McCann case study"],
    ["Per-post metrics (views, likes, comments)", "content:ig-selly-2026-05-25-cokeontour;content:yt-selly-pauza-scurta-coca-cola", "Q4", "Content performance by category", "YouTube Data API; Instagram Graph API with talent consent"],
    ["More campaign posts by Erika Isac, Rareș, IDK", "talent:erika-isac;talent:rares-maris;talent:idk", "Q4", "Only Selly's posts are known", "Talent profiles; Meta Ad Library (Coca-Cola page)"],
    ["IDK representation and booking", "talent:idk", "Q9", "Management agency unknown (shares a booking agent with Rareș per internal notes)", "IDK Instagram bio; WBT roster"],
    ["Spotify artist IDs and TikTok handle verification", "talent:erika-isac;talent:rares-maris;talent:idk", "Q6;Q10", "TikTok handles come from the GTU site only; Spotify IDs missing", "Spotify Web API; TikTok profiles"],
    ["Songs actually used in the campaign", C, "Q8", "Song links to the campaign are unconfirmed", "TV spot credits (MME); McCann; Global Records"],
    ["IDK concert date", "event:idk-concert-nibiru-2026", "Q10", "Event timeline", "NIBIRU press office; IDK posts"],
    ["Codes entered, participants, sales uplift", C, "Q3", "Only prize data is public", "Coca-Cola HBC; award case-study video"],
    ["Selly as NIBIRU / Beach, Please! co-organizer", "talent:selly", "Q2", "Possible conflict of interest; not modeled (needs an OWNS/ORGANIZES relation)", "ONRC company records; NIBIRU site"],
    ["NIBIRU season dates", "festival:nibiru-retrograde", "Q10", "v2 gives 16.07–06.09 (from the eMAG NIBIRU article); the Coca-Cola redemption center ran 16.07–23.08", "nibiru.net"],
    ["Webstock edition year", "award:webstock-best-influencer-marketing-campaign", "Q10", "Page banner shows a 22 October 2027 gala", "webstockawards.ro"],
]
write("gaps.csv", G_H, gaps)

# ── sources.csv ──────────────────────────────────────────────────────────────
SRC_H = ["source_id", "title", "url", "publisher", "publication_date", "evidence_type", "evidence", "confidence",
         "related_entity_ids", "last_verified"]
srcs = [
    ["SRC-001", "Termeni și condiții Coke on Tour", TC, "Coca-Cola HBC Romania", "2026-05", "official_rules", "Organizer, CUI, Coca-Cola Services and Syscom roles, dates, prizes, festivals, Act adițional 2", "CONFIRMED", f"{C};company:coca-cola-hbc-romania;company:coca-cola-services-sa;agency:syscom-digital", TODAY],
    ["SRC-002", "MMB Music x Brands Awards – Winners 2026", MMB, "Mastering the Music Business", "2026-11", "award_credit", "Grand Prix, Gold, Bronze and credit list; Special Award; When one twist isn't enough", "CONFIRMED", f"{C};campaign:when-one-twist-isnt-enough", TODAY],
    ["SRC-003", "Premiile primei gale MMB Music x Brands Awards", BIZ, "Revista Biz", "2026-11-10", "trade_press", "Award results, jury", "CONFIRMED", f"{C};person:rachel-ring;person:catalin-dobre", "2026-12-12"],
    ["SRC-004", "Coca-Cola On Tour 2026 – un autocar reinventat", GOD, "Godmother", "2026", "agency_portfolio", "Tour bus and launch party", "CONFIRMED", "agency:godmother;event:gust-obor-kickoff;event:coke-on-tour-bus-tour", "2026-12-12"],
    ["SRC-005", "Coca-Cola NIBIRU – primul an", NIB, "NIBIRU", "2026", "press_release", "15 m installation at Beach, Please!; IDK concert", "CONFIRMED", "festival:beach-please;talent:idk;event:idk-concert-nibiru-2026", TODAY],
    ["SRC-006", "CokeScan – NIBIRU redemption center", CRNH, "Coca-Cola", "2026", "brand_site", "Open 16.07–23.08.2026; hours", "CONFIRMED", "event:coke-on-tour-nibiru-hub", TODAY],
    ["SRC-007", "CokeScan – redemption point (crn-kfc)", CRNKFC, "Coca-Cola", "2026", "brand_site", "Restaurant upper terrace; hours", "CONFIRMED", "event:coke-on-tour-redemption-terrace", TODAY],
    ["SRC-008", "Webstock – Best Influencer Marketing Campaign", WS1, "Webstock Awards", "", "award_credit", "Coca-Cola On Tour nominee; Pepsi Gold", "CONFIRMED", f"{C};brand:pepsi", TODAY],
    ["SRC-009", "Webstock – Best Digital Experience & Innovation Campaign", WS2, "Webstock Awards", "", "award_credit", "Coke On Tour nominee", "CONFIRMED", C, TODAY],
    ["SRC-010", "Selly – Instagram post #CokeOnTour #AD", SELLY_IG, "Selly", "2026-05-25", "talent_post", "Paid post", "CONFIRMED", "talent:selly", "2026-12-10"],
    ["SRC-011", "Pauză scurtă, revenim în 250 mili. @Coca-Cola #ad", SELLY_YT, "Selly (YouTube)", "", "talent_post", "Paid video", "CONFIRMED", "talent:selly", TODAY],
    ["SRC-012", "WBT – Instagram post on Coca-Cola on Tour awards", WBTAWARD, "WBT", "2026-11-13", "agency_portfolio", "Credits Erika Isac, Rareș, Selly", "CONFIRMED", "agency:wbt", "2026-12-10"],
    ["SRC-013", "WBT portfolio", WBTPORT, "WBT", "", "agency_portfolio", "Roster: Selly, Erika Isac, Rareș", "CONFIRMED", "agency:wbt", "2026-12-10"],
    ["SRC-014", "Global Records – our artists", GR, "Global Records", "", "agency_portfolio", "Erika Isac and Rareș signed", "CONFIRMED", "company:global-records", "2026-12-10"],
    ["SRC-015", "Global Talent United – talents", GTU, "GTU (former WBT)", "2025", "agency_portfolio", "Roster and social handles", "CONFIRMED", "agency:wbt", "2026-12-10"],
    ["SRC-016", "Votează orașul", VOTE, "Coca-Cola", "2026-05", "brand_site", "City vote shares", "CONFIRMED", C, "2026-12-12"],
    ["SRC-017", "MME – commercials", MME, "Multi Media Est", "", "agency_portfolio", "Campaign spot (per v1/v2)", "UNVERIFIED", "company:multi-media-est", "2026-12-10"],
    ["SRC-018", "Cel mai puternic brand – Coca-Cola campanii (PDF)", PP, "Premiile Piața", "2026-09", "trade_press", "Mechanics, Gen Z targeting (v1)", "UNVERIFIED", C, "2026-12-10"],
    ["SRC-019", "CokeScan – Coke on Tour 2026", P2, "Coca-Cola", "2026", "brand_site", "Second promo phase from 29.05 (v1)", "UNVERIFIED", C, "2026-12-10"],
    ["SRC-020", "eMAG at NIBIRU 2026", EMAG_NIB, "NIBIRU", "2026", "press_release", "Selly × eMAG iZi to Win", "UNVERIFIED", "talent:selly;brand:emag", "2026-12-12"],
    ["SRC-021", "Bring it back: Pepsi nostalgia", PEPSI, "IQads", "2026", "trade_press", "Pepsi competitor campaign", "UNVERIFIED", "brand:pepsi", "2026-12-12"],
    ["SRC-022", "Coca-Cola Romania leadership team (AmCham)", AMCHAM, "AmCham Romania", "2026-09", "press_release", "Iuliana Nedelcu appointment", "UNVERIFIED", "person:iuliana-nedelcu", "2026-12-12"],
    ["SRC-023", "Coca-Cola Romania leadership (Business Review)", BR, "Business Review", "2026-09", "trade_press", "Amruta Vaidya GM", "UNVERIFIED", "person:amruta-vaidya", "2026-12-12"],
    ["SRC-024", "Exploring NIBIRU Before Sunset", NIB_VLOG, "unknown channel", "2026-08-04", "other", "NIBIRU vlog; v1 attributes it to Selly; channel and brand mentions not confirmed", "UNVERIFIED", "", TODAY],
    ["SRC-025", "Internal talent graph", KG, "internal", "2026-12-11", "other", "Verified handles, WBT representation, Selly brand ties (L1/L3 evidence)", "CONFIRMED", "talent:selly;talent:erika-isac;talent:rares-maris;talent:idk", "2026-12-11"],
    ["SRC-026", "Internal social snapshot", WBT_SOCIAL, "internal", "2026-12-08", "other", "Instagram followers, collected 2026-12-08", "CONFIRMED", "talent:selly;talent:erika-isac;talent:rares-maris;talent:idk", "2026-12-08"],
    ["SRC-027", "Third-party audience trackers", f"{HYPE};{CHART_ERIKA};{SOUNDCHARTS}", "HypeAuditor; Chartmetric; Soundcharts", "2026-11", "third_party_tracker", "YouTube subscribers, TikTok followers, Spotify listeners", "UNVERIFIED", "talent:selly;talent:erika-isac;talent:rares-maris", "2026-12-12"],
]
write("sources.csv", SRC_H, srcs)

# ── Referential check ────────────────────────────────────────────────────────
missing = set()
for r in rels:
    for x in (r[0], r[2]):
        if x not in ENT_IDS and not x.startswith(("account:", "content:")):
            missing.add(x)
print("entities:", len(ents), "relationships:", len(rels), "accounts:", len(accs), "content:", len(cons),
      "talent_brand_history:", len(tbh), "events:", len(evs), "sources:", len(srcs))
print("relationship endpoints missing from entities:", sorted(missing) or "none")
