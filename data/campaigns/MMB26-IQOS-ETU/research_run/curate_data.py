"""Curate MMB26-IQOS-ETU: automatic post-processing, then manual fixes from a web re-check
of primary sources (2026-12-12).

    python data/campaigns/MMB26-IQOS-ETU/research_run/curate_data.py

1. services.kg_postprocess.postprocess(): research_run/raw_tables -> data/ (graph IDs, repairs, enrichment)
2. Manual layer below: corrections and additions verified on the source pages listed in SRC.
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import U, Table, load_tables, postprocess, save_tables  # noqa: E402

KEY = "MMB26-IQOS-ETU"
C = "campaign:iqos-enjoy-the-unexpected"
TODAY = "2026-12-12"
MMB = "https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/"
LAUNCH = "https://www.iqads.ro/articol/72181/irina-rimes-x-roman-tolici-cea-mai-noua-colaborare-a-brandului-iqos-a-fost"
MAMAIA = "https://www.iqads.ro/articol/72848/iqos-x-irina-rimes-x-roman-tolici-peste-3-000-de-participanti-la-evenimentul-de"
HOTNEWS = "https://hotnews.ro/irina-rimes-x-roman-tolici-cele-mai-importante-momente-ale-unei-colaborari-inedite-sub-semnatura-iqos-curios-2073621"
BEA = "https://beaworldfestival.com/eubea_events/iqos-forever-curious-campaign/"
GOD = "https://www.godmother.ro/godmother-impreuna-cu-irina-rimes-si-roman-tolici-semneaza-un-proiect-romanesc-nominalizat-la-bea-world-2025/"
TIFF = "https://culturaladuba.ro/iqos-ii-aduce-pe-irina-rimes-si-roman-tolici-la-tiff-2025-muzica-si-arta-vizuala-reunite-intr-o-dubla-colaborare-p/"
TOLICI = "https://romantolici.ro/contact/"
RECAP = "https://www.youtube.com/watch?v=7NTt4wFArJg"
START, END = "2025-06-06", "2025-08-16"

GODMOTHER_TEAM = ["Alice Gavril", "Anca Moraru", "Cristina Rotaru", "Alexandra Mihălcioiu", "Ioana Pop", "Carmen Mazilu",
                  "Ilinca Ghişoiu", "Ruxandra Sereş", "Marius Greaca", "Florin Ungureanu", "Valentin Văcăruş",
                  "Mirela Similea", "Claudiu Lovin", "Alina Niculescu-Manea", "Bogdan Moraru", "Rareș Antemir",
                  "Gabi Niculae", "Eduard Einhorn", "George Anghelescu"]
PM_TEAM = ["Marek Gebski", "Bogdan Jurge", "Adina Enache", "Gina Banu", "Roxana Niculae", "Adriana Chiţac", "Andra Badea",
           "Livia Neca", "Iulia Godeanu", "Alina Munteanu", "Vlad Vădăstreanu", "Horia Ceauş", "Andreea Constantin",
           "Victor Cringeanu", "Cătălina Stambol", "Adrian Vegh", "Daniel Muscaliuc"]
TITLES = {"Alice Gavril": "Managing Partner", "Marek Gebski": "SFP (Smoke-Free Products) Director",
          "Valentin Văcăruş": "Managing Director / Partner"}


def pid(name: str) -> str:
    from services.kg_postprocess import slug
    return "person:" + slug(name)


def row(t: Table, **kw) -> dict:
    return {h: U for h in t.header} | {k: v for k, v in kw.items() if k in t.header}


def upsert(t: Table, key: str, value: str, **kw) -> None:
    for r in t.rows:
        if r.get(key) == value:
            r.update({k: v for k, v in kw.items() if k in t.header})
            return
    t.rows.append(row(t, **{key: value}, **kw))


def drop(t: Table, pred) -> None:
    t.rows = [r for r in t.rows if not pred(r)]


def rel(t: Table, s, typ, o, role=U, props=U, camp=C, vf=START, vt=END, url=U, et="other", conf="CONFIRMED", notes=U):
    drop(t, lambda r: (r["source_id"], r["relationship_type"], r["target_id"]) == (s, typ, o))
    t.rows.append(row(t, source_id=s, relationship_type=typ, target_id=o, role=role, properties=props, campaign_id=camp,
                      valid_from=vf, valid_to=vt, evidence_url=url, evidence_type=et, confidence=conf, notes=notes))


def rename_id(tables, old: str, new: str) -> None:
    for t in tables.values():
        for r in t.rows:
            for h in t.header:
                if r[h] and old in r[h]:
                    r[h] = r[h].replace(old, new)


def main() -> None:
    summary = postprocess(CAMPAIGN_DIR, KEY)
    data = CAMPAIGN_DIR / "data"
    T = load_tables(data)
    E, R = T["entities.csv"], T["relationships.csv"]

    rename_id(T, "company:philip-morris-trading-srl", "company:philip-morris-trading")

    # ── Entities ──
    upsert(E, "entity_id", C, aliases="IQOS Forever Curious; Forever Curious – Enjoy the Unexpected; IQOS Curios",
           description="Campaign-manifesto launched 6 June 2025: Irina Rimes (2 original songs) × Roman Tolici (2 artworks, "
                       "Night Song and Day Song), a campaign film and a series of 10 concerts and interactive events "
                       "(Romaero, TIFF Cluj, Flight Festival Timișoara, Fratelli Mamaia).",
           country="Romania", category="Tobacco", subcategory="heated tobacco", external_ids=f"campaign_key:{KEY}",
           evidence_url=GOD, evidence_type="agency_portfolio", confidence="CONFIRMED")
    upsert(E, "entity_id", "company:philip-morris-trading", name="Philip Morris Trading SRL", aliases="Philip Morris România",
           campaign_role="client / advertiser", evidence_url=BEA, evidence_type="award_credit")
    upsert(E, "entity_id", "agency:godmother", name="Godmother", aliases="Godmother SRL; member of 27Names",
           subtype="experiential/event", campaign_role="brand experience 360: strategy, creative, design, production, implementation",
           evidence_url=GOD, evidence_type="agency_portfolio", confidence="CONFIRMED")
    upsert(E, "entity_id", "company:27names", name="27Names", entity_type="Company", subtype="agency group",
           description="Agency group; Godmother is a member (BEA World entry).", country="Romania",
           evidence_url=BEA, evidence_type="award_credit", confidence="CONFIRMED")
    upsert(E, "entity_id", "agency:creative-market", subtype="other", external_ids=U,
           description="Credited on the MMB 2026 entry; its role is not stated in any source found.",
           campaign_role="credited (role not stated)", evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
    upsert(E, "entity_id", "agency:wbt", subtype="talent_management", external_ids=U,
           description="Talent management agency (rebrand of GTU), operated by Global Records; credited on the MMB entry.",
           campaign_role="talent", evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
    for a in ("agency:the-brunch-affair", "agency:kristal-groove"):
        upsert(E, "entity_id", a, subtype="experiential/event", campaign_role="afterparty concept (Romaero, Hangar 3)",
               evidence_url=LAUNCH, evidence_type="brand_post", confidence="CONFIRMED")
    upsert(E, "entity_id", "agency:mobius-gallery", name="Mobius Gallery", entity_type="Agency", subtype="art gallery",
           description="Gallery named as Roman Tolici's contact for enquiries.", website="https://www.mobius-gallery.com/",
           country="Romania", city="Bucharest", evidence_url=TOLICI, evidence_type="brand_site", confidence="CONFIRMED")
    # IRONIC is the director's alias, not a production company; Barna Nemethi is not credited on the campaign.
    drop(E, lambda r: r["entity_id"] in ("agency:ironic", "talent:barna-nemethi", "person:stefan-lucian"))
    drop(R, lambda r: "agency:ironic" in (r["source_id"], r["target_id"]) or "talent:barna-nemethi" in (r["source_id"], r["target_id"])
         or "person:stefan-lucian" in (r["source_id"], r["target_id"]))
    upsert(E, "entity_id", "person:ironic", name="IRONIC", entity_type="Person", subtype="director", aliases="regizorul IRONIC",
           description="Director credited (by alias) for the campaign recap film.", campaign_role="director",
           evidence_url=HOTNEWS, evidence_type="brand_post", confidence="CONFIRMED")
    upsert(E, "entity_id", "person:bogdan-moldoveanu", name="Bogdan Moldoveanu", entity_type="Person", subtype="director",
           aliases="Hypno", description="Director of the 'Vara asta' music video.", campaign_role="director (music video)",
           evidence_url=MAMAIA, evidence_type="brand_post", confidence="CONFIRMED")
    for tid, name, desc, url in (
        ("talent:emil-vergazov", "Emil Vergazov", "Percussionist; percussion show at the Mamaia event.", MAMAIA),
        ("talent:andrei-comaroni", "Andrei Comaroni", "Guitarist; played with Irina Rimes at the TIFF opening (unplugged).", TIFF),
        ("talent:cristian-comaroni", "Cristian Comaroni", "Guitarist; played with Irina Rimes at the TIFF opening (unplugged).", TIFF),
    ):
        upsert(E, "entity_id", tid, name=name, entity_type="Talent", subtype="artist", description=desc, country="Romania",
               category="Music", campaign_role="performer", evidence_url=url, evidence_type="brand_post", confidence="CONFIRMED")
    upsert(E, "entity_id", "award:mmb-2026-special-best-artist", name="MMB 2026 – Special Award 'Best Artist' (Brands' Favourite Voice)",
           entity_type="Award", subtype="special", description="Awarded to Irina Rimes (artist-level award, not this campaign).",
           evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
    upsert(E, "entity_id", "award:bea-world-2025-shortlist", name="BEA World 2025 – Musical Event (shortlist)",
           evidence_url=GOD, evidence_type="agency_portfolio", confidence="CONFIRMED")
    upsert(E, "entity_id", "award:mmb-2026-shortlist-artist-collab", name="MMB 2026 – Best Artist × Brand Collaboration (shortlist)",
           entity_type="Award", subtype="shortlist", evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")

    # ── People: full credited teams (Godmother case study) ──
    P = T["people.csv"]
    P.rows = []
    for team, org in ((GODMOTHER_TEAM, "agency:godmother"), (PM_TEAM, "company:philip-morris-trading")):
        for name in team:
            p = pid(name)
            P.rows.append(row(P, person_id=p, name=name, title=TITLES.get(name, U), organization_id=org,
                              campaign_role="credited team", evidence_url=GOD, evidence_type="agency_portfolio",
                              confidence="CONFIRMED"))
            upsert(E, "entity_id", p, name=name, entity_type="Person", subtype="executive" if name in TITLES else U,
                   description=f"{TITLES.get(name, 'Team member')}, credited on the project ({org.split(':')[1]}).",
                   campaign_role="credited team", evidence_url=GOD, evidence_type="agency_portfolio", confidence="CONFIRMED")
            rel(R, p, "WORKS_AT", org, props=f"title={TITLES.get(name, U)}", camp=U, vf=U, vt=U, url=GOD, et="agency_portfolio")
            rel(R, p, "CREDITED_PERSON_ON", C, role="credited team", url=GOD, et="agency_portfolio")
    for p_id, name, title, url in (("person:ironic", "IRONIC", "Director (alias)", HOTNEWS),
                                   ("person:bogdan-moldoveanu", "Bogdan Moldoveanu (Hypno)", "Director, 'Vara asta' music video", MAMAIA)):
        P.rows.append(row(P, person_id=p_id, name=name, title=title, organization_id=U, campaign_role="director",
                          evidence_url=url, evidence_type="brand_post", confidence="CONFIRMED"))
        rel(R, p_id, "CREDITED_PERSON_ON", C, role="director", url=url, et="brand_post")

    # ── Relationships ──
    rel(R, C, "RUN_BY", "company:philip-morris-trading", role="client / advertiser", url=BEA, et="award_credit")
    rel(R, "agency:godmother", "CREDITED_ON", C, role="experiential", props="scope=strategy;creative;design;production;implementation",
        url=GOD, et="agency_portfolio")
    rel(R, "agency:creative-market", "CREDITED_ON", C, role="credited (role not stated)", url=MMB, et="award_credit")
    for a in ("agency:the-brunch-affair", "agency:kristal-groove"):
        rel(R, a, "CREDITED_ON", C, role="afterparty concept", vf=START, vt=START, url=LAUNCH, et="brand_post")
    rel(R, "agency:godmother", "IN_GROUP", "company:27names", role="member", camp=U, vf=U, vt=U, url=BEA, et="award_credit")
    rel(R, "brand:iqos", "CLIENT_OF", "agency:godmother", props="services=brand experience", camp=U, vf="2025", vt="2025",
        url=GOD, et="agency_portfolio")
    rel(R, "talent:roman-tolici", "REPRESENTED_BY", "agency:mobius-gallery", props="exclusive=unknown", camp=U, vf=U, vt=U,
        url=TOLICI, et="brand_site", notes="Gallery named as contact for enquiries on the artist's site")
    for tid, url in (("talent:emil-vergazov", MAMAIA), ("talent:andrei-comaroni", TIFF), ("talent:cristian-comaroni", TIFF)):
        rel(R, tid, "PARTICIPATED_IN", C, role="performer", url=url, et="brand_post")
    rel(R, "talent:irina-rimes", "PARTICIPATED_IN", C, role="songwriter/composer; performer",
        props="deliverables=2 original songs;concerts;meet & greets", url=GOD, et="agency_portfolio")
    rel(R, "talent:roman-tolici", "PARTICIPATED_IN", C, role="visual artist", props="deliverables=2 artworks (Night Song, Day Song)",
        url=GOD, et="agency_portfolio")
    rel(R, "talent:andrei-comaroni", "PERFORMED_AT", "event:tiff-cluj-2025", vf="2025-06-13", vt="2025-06-13", url=TIFF, et="brand_post")
    rel(R, "talent:cristian-comaroni", "PERFORMED_AT", "event:tiff-cluj-2025", vf="2025-06-13", vt="2025-06-13", url=TIFF, et="brand_post")
    rel(R, "talent:emil-vergazov", "PERFORMED_AT", "event:fratelli-mamaia-2025", vf="2025-08-15", vt="2025-08-16", url=MAMAIA, et="brand_post")
    rel(R, C, "WON_AWARD", "award:mmb-2026-gold-live-music", props="result=win;level=gold", vf="2026-11-10", vt="2026-11-10", url=MMB, et="award_credit")
    rel(R, C, "WON_AWARD", "award:mmb-2026-shortlist-artist-collab", props="result=shortlist", vf="2026-11-10", vt="2026-11-10", url=MMB, et="award_credit")
    rel(R, C, "WON_AWARD", "award:bea-world-2025-shortlist", props="result=shortlist;category=Musical Event", vf="2025-11-19", vt="2025-11-19", url=GOD, et="agency_portfolio")
    rel(R, "talent:irina-rimes", "WON_AWARD", "award:mmb-2026-special-best-artist", props="result=win", camp=U, vf="2026-11-10", vt="2026-11-10",
        url=MMB, et="award_credit", notes="Artist-level award")
    for s in ("song:irina-rimes-cat-face-un-zambet", "song:irina-rimes-vara-asta"):
        rel(R, "talent:irina-rimes", "PERFORMS", s, role="main", camp=U, vf=U, vt=U, url=HOTNEWS, et="brand_post")
    rel(R, "song:irina-rimes-cat-face-un-zambet", "USED_IN", C, role="original song, premiered at launch; performed at TIFF",
        vf="2025-06-06", vt=END, url=HOTNEWS, et="brand_post")
    rel(R, "song:irina-rimes-vara-asta", "USED_IN", C, role="original song, premiered at Mamaia", vf="2025-08-16", vt=END, url=MAMAIA, et="brand_post")
    rel(R, "person:bogdan-moldoveanu", "CREDITED_PERSON_ON", C, role="director (Vara asta music video)", url=MAMAIA, et="brand_post")

    # ── Content ──
    CT = T["content.csv"]
    CT.rows = []
    for cid, plat, creator, url, d, fmt, ptype, et in (
        ("content:yt-iqos-enjoy-the-unexpected-film", "youtube", "person:ironic", RECAP, U, "youtube_video", "brand_owned", "brand_post"),
        ("content:artwork-night-song", "offline", "talent:roman-tolici", HOTNEWS, "2025-06-06", "artwork", "brand_owned", "brand_post"),
        ("content:artwork-day-song", "offline", "talent:roman-tolici", MAMAIA, "2025-08-16", "artwork", "brand_owned", "brand_post"),
    ):
        CT.rows.append(row(CT, content_id=cid, platform=plat, creator_id=creator, content_url=url, publication_date=d, format=fmt,
                           brand_id="brand:iqos", campaign_id=C, promotion_type=ptype, paid_label_visible="no",
                           metrics_checked_at=TODAY, evidence_type=et))
        rel(R, creator, "CREATED", cid, vf=d, vt=d, url=url, et=et)
        rel(R, cid, "PART_OF_CAMPAIGN", C, vf=d, vt=d, url=url, et=et)

    # ── Songs ──
    S = T["songs.csv"]
    upsert(S, "song_id", "song:irina-rimes-cat-face-un-zambet", release_date="2025-06-06",
           usage_in_campaign="original song, premiered at launch (Romaero); performed unplugged at TIFF", evidence_url=HOTNEWS,
           evidence_type="brand_post", confidence="CONFIRMED")
    upsert(S, "song_id", "song:irina-rimes-vara-asta", release_date="2025-08-16", youtube_url=U,
           usage_in_campaign="original song, premiered at Fratelli Mamaia; music video by Hypno", evidence_url=MAMAIA,
           evidence_type="brand_post", confidence="CONFIRMED")

    # ── Events ──
    EV = T["events.csv"]
    upsert(EV, "event_id", "event:romaero-launch-2025", venue="Romaero Băneasa, Hangar 2 (afterparty Hangar 3)", attendance="3000+",
           organizer_id="agency:godmother", talent_ids="talent:irina-rimes;talent:roman-tolici",
           brand_integration="Campaign launch; premiere of 'Cât face un zâmbet'; Night Song on screens; afterparty by The Brunch Affair and Kristal Groove",
           evidence_url=LAUNCH, evidence_type="brand_post", confidence="CONFIRMED")
    upsert(EV, "event_id", "event:tiff-cluj-2025", venue="Piața Unirii stage; Muzeul de Artă Cluj", start_date="2025-06-13", end_date="2025-06-21",
           talent_ids="talent:irina-rimes;talent:roman-tolici;talent:andrei-comaroni;talent:cristian-comaroni",
           brand_integration="Opening unplugged concert (13 June); Night Song exhibited at the Art Museum until 21 June; closing party at The Villa (21 June)",
           evidence_url=TIFF, evidence_type="brand_post", confidence="CONFIRMED")
    upsert(EV, "event_id", "event:flight-festival-2025", name="IQOS x Flight Festival Timișoara", start_date="2025-06-21", end_date="2025-06-21",
           talent_ids="talent:irina-rimes", brand_integration="Irina Rimes concert and meet & greet",
           evidence_url=HOTNEWS, evidence_type="brand_post", confidence="CONFIRMED")
    upsert(EV, "event_id", "event:fratelli-mamaia-2025", start_date="2025-08-15", end_date="2025-08-16", attendance="3000+",
           talent_ids="talent:irina-rimes;talent:roman-tolici;talent:emil-vergazov",
           brand_integration="Second part of the campaign: premieres of 'Vara asta' and Day Song; percussion show; meet & greet (16 August)",
           evidence_url=MAMAIA, evidence_type="brand_post", confidence="CONFIRMED")
    upsert(EV, "event_id", "event:diploma-show-2025", confidence="UNVERIFIED")

    # ── Timeline ──
    TL = T["timeline.csv"]
    TL.rows = []
    for d, st, act, loc, ids, desc, url in (
        ("2025-06-06", "CONFIRMED", "Campaign launch", "Romaero Băneasa, Bucharest", f"{C};event:romaero-launch-2025", "3,000+ guests; premiere of 'Cât face un zâmbet'", LAUNCH),
        ("2025-06-13", "CONFIRMED", "TIFF opening concert", "Piața Unirii, Cluj-Napoca", "event:tiff-cluj-2025;talent:irina-rimes", "Unplugged concert with Andrei and Cristian Comaroni; Night Song at the Art Museum", TIFF),
        ("2025-06-21", "CONFIRMED", "Flight Festival concert", "Timișoara", "event:flight-festival-2025;talent:irina-rimes", "Concert and meet & greet", HOTNEWS),
        ("2025-06-21", "CONFIRMED", "TIFF closing party", "The Villa, Cluj-Napoca", "event:tiff-cluj-2025", "Night Song exhibition ends", TIFF),
        ("2025-08-15", "CONFIRMED", "Mamaia event (part 2)", "Fratelli Beach & Club, Mamaia", "event:fratelli-mamaia-2025", "3,000+ participants; 15–16 August", MAMAIA),
        ("2025-08-16", "CONFIRMED", "Premieres of 'Vara asta' and Day Song", "Mamaia", "song:irina-rimes-vara-asta;content:artwork-day-song", "Plus meet & greet", HOTNEWS),
        ("2025-09-26", "CONFIRMED", "Campaign recap published", "Online", "content:yt-iqos-enjoy-the-unexpected-film", "HotNews recap with the campaign film", HOTNEWS),
        ("2025-10", "ESTIMATED", "DIPLOMA Show exhibition", "ARCUB, Bucharest", "event:diploma-show-2025;talent:roman-tolici", "From the agent; not re-checked", U),
        ("2025-11-19", "CONFIRMED", "BEA World 2025 shortlist", "Online", "award:bea-world-2025-shortlist;agency:godmother", "Musical Event category", GOD),
        ("2026-11-10", "CONFIRMED", "MMB Music x Brands Awards", "Bucharest", "award:mmb-2026-gold-live-music", "Gold, Best Live Music × Brand Experience", MMB),
    ):
        TL.rows.append(row(TL, date=d, date_status=st, activity=act, location=loc, entity_ids=ids, description=desc, source_url=url))
    for r in R.rows:  # campaign period on campaign-level edges
        if r["campaign_id"] == C and r["valid_to"] == "2025-10-31":
            r["valid_to"] = END

    # ── KPIs ──
    K = T["kpis.csv"]
    K.rows = []
    for k, v, unit, per, url in (
        ("Launch attendance (Romaero)", "3000+", "guests", "2025-06-06", LAUNCH),
        ("Mamaia attendance", "3000+", "participants", "2025-08-15 to 2025-08-16", MAMAIA),
        ("Original songs", "2", "songs", f"{START} to {END}", GOD),
        ("Artworks", "2", "artworks", f"{START} to {END}", GOD),
        ("Concerts and interactive events", "10", "events", f"{START} to {END}", GOD),
        ("Campaign films", "1", "videos", f"{START} to {END}", GOD),
    ):
        K.rows.append(row(K, kpi=k, value=v, unit=unit, measurement_period=per, source_url=url, data_classification="ACTUAL", confidence="CONFIRMED"))

    # ── Awards ──
    A = T["awards.csv"]
    A.rows = []
    credit_ids = "talent:irina-rimes;talent:roman-tolici;brand:iqos;agency:godmother;agency:creative-market;company:global-records;agency:wbt"
    credit_txt = "Irina Rimes, Roman Tolici, IQOS, Godmother, Creative Market, Global Records, WBT"
    for aid, show, year, cat, res, lvl, ids, txt, url in (
        ("award:mmb-2026-gold-live-music", "MMB Music x Brands Awards", "2026", "Best Live Music × Brand Experience", "WIN", "Gold", credit_ids, credit_txt, MMB),
        ("award:mmb-2026-shortlist-artist-collab", "MMB Music x Brands Awards", "2026", "Best Artist × Brand Collaboration", "SHORTLIST", "Shortlist", credit_ids, credit_txt, MMB),
        ("award:bea-world-2025-shortlist", "BEA World Festival", "2025", "Musical Event", "SHORTLIST", "Shortlist", "agency:godmother;company:philip-morris-trading;talent:irina-rimes;talent:roman-tolici", "Godmother – member of 27Names; client Philip Morris Trading", GOD),
        ("award:mmb-2026-special-best-artist", "MMB Music x Brands Awards", "2026", "Special Award: Best Artist (Brands' Favourite Voice)", "WIN", "Special", "talent:irina-rimes", "IRINA RIMES (artist award, not this campaign)", MMB),
    ):
        A.rows.append(row(A, award_id=aid, award_show=show, year=year, category=cat, result=res, level=lvl,
                          credited_entity_ids=ids, credited_as_listed=txt, source_url=url))

    # ── Talents ──
    TA = T["talents.csv"]
    drop(TA, lambda r: r["talent_id"] == "talent:barna-nemethi")
    for tid, name, niche, url in (("talent:emil-vergazov", "Emil Vergazov", "percussion", MAMAIA),
                                  ("talent:andrei-comaroni", "Andrei Comaroni", "guitar", TIFF),
                                  ("talent:cristian-comaroni", "Cristian Comaroni", "guitar", TIFF)):
        upsert(TA, "talent_id", tid, stage_name=name, talent_type="artist", niche_topics=niche, country="Romania",
               status="active", evidence_url=url, evidence_type="brand_post", confidence="CONFIRMED")
    upsert(TA, "talent_id", "talent:roman-tolici", evidence_url=TOLICI, evidence_type="brand_site")

    # ── Talent brand history: other MMB 2026 entries of Irina Rimes ──
    H = T["talent_brand_history.csv"]
    # Campaign dates, not the award year (checked in each campaign's own dataset).
    period = {"brand:tuborg": ("2023-11-29", "2026-12-31"), "brand:avon": ("2024-07-05", "2024-08-31"), "brand:regina-maria": ("2024-07-29", "2024-08-29")}
    for b, bname, cat, sub, grp, camp, url in (
        ("brand:tuborg", "Tuborg", "Food & drink", "beer", "group:carlsberg-group", "Setting the Tone, Season After Season (MMB 2026 Bronze)", MMB),
        ("brand:avon", "Avon", "Beauty", "cosmetics", U, "Color-Up Your Summer Look (MMB 2026 Silver; with Oxygen)", MMB),
        ("brand:regina-maria", "Regina Maria", "Health", "private healthcare", U, "How are you feeling, UNTOLD? (MMB 2026 Bronze, Music for Good)", MMB),
    ):
        drop(H, lambda r: r["talent_id"] == "talent:irina-rimes" and r["brand_id"] == b and r["campaign_name"] in (U, camp))
        H.rows.append(row(H, talent_id="talent:irina-rimes", brand_id=b, brand_name=bname, brand_category=cat, brand_subcategory=sub,
                          parent_group_id=grp, partnership_type="campaign", campaign_name=camp, start_date=period[b][0], end_date=period[b][1],
                          is_competitor_of_campaign_brand="no", overlaps_campaign_period="yes" if b == "brand:tuborg" else "no", evidence_url=url,
                          evidence_type="award_credit", confidence="CONFIRMED"))
    if not any(r["entity_id"] == "brand:regina-maria" for r in E.rows):
        E.rows.append(row(E, entity_id="brand:regina-maria", name="Regina Maria", entity_type="Brand", category="Health",
                          subcategory="private healthcare", country="Romania", evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED"))

    # ── Gaps ──
    G = T["gaps.csv"]
    for gap, eid, q, why, src in (
        ("Barna Nemethi's involvement", "talent:irina-rimes", "Q10", "The raw research linked him to the campaign film; the sources credit only 'IRONIC'", "Campaign film credits"),
        ("Identity of the director 'IRONIC'", "person:ironic", "Q10", "Credited by alias only", "Film credits; Godmother"),
        ("Creative Market's role", "agency:creative-market", "Q5", "Credited on MMB but no role stated; company registration not verified", "MMB entry form; Creative Market"),
        ("WBT company registration number", "agency:wbt", "Q10", "Raw research gave cui:52883850; not verified", "ONRC / termene.ro"),
        ("Campaign film date and views", "content:yt-iqos-enjoy-the-unexpected-film", "Q4", "Video page not readable", "YouTube Data API"),
        ("Campaign end date", C, "Q10", "Last confirmed event is 16 August 2025; DIPLOMA Show link not re-checked", "Philip Morris / Godmother"),
    ):
        G.rows.append(row(G, gap=gap, entity_id=eid, graph_question=q, why_it_matters=why, suggested_source=src))

    # ── Sources ──
    SR = T["sources.csv"]
    for i, (title, url, pub, d, et, ev) in enumerate((
        ("MMB Music x Brands Awards – Winners 2026", MMB, "Mastering the Music Business", "2026-11", "award_credit", "Gold and shortlist; credit line; Irina Rimes' other entries"),
        ("Irina Rimes x Roman Tolici – launch", LAUNCH, "IQads (sponsored)", "2025-06-10", "brand_post", "Launch 6 June, Romaero, 3,000+ guests, afterparty partners"),
        ("IQOS x Irina Rimes x Roman Tolici – Mamaia", MAMAIA, "IQads (sponsored)", "2025-08-20", "brand_post", "Mamaia 15–16 August, 3,000+, Vara asta, Day Song, Hypno, Emil Vergazov"),
        ("Cele mai importante momente – IQOS Curios", HOTNEWS, "HotNews (sponsored)", "2025-09-26", "brand_post", "All campaign moments; film by IRONIC"),
        ("IQOS Forever Curious Campaign", BEA, "BEA World Festival", "2025", "award_credit", "Client Philip Morris Trading; agency Godmother (27Names)"),
        ("Godmother – BEA World 2025 shortlist", GOD, "Godmother", "2025-11-19", "agency_portfolio", "Full team credits; deliverables"),
        ("IQOS la TIFF 2025", TIFF, "Cultura la Dubă (sponsored)", "2025-06-16", "brand_post", "TIFF dates, Comaroni brothers, Art Museum"),
        ("Roman Tolici – contact", TOLICI, "Roman Tolici", U, "brand_site", "Mobius Gallery"),
    ), start=1):
        drop(SR, lambda r: r.get("url") == url)
        SR.rows.append(row(SR, source_id=f"SRC-V{i:02d}", title=title, url=url, publisher=pub, publication_date=d,
                           evidence_type=et, evidence=ev, confidence="CONFIRMED", related_entity_ids=C, last_verified=TODAY))

    save_tables(data, T)
    print("postprocess:", {k: v for k, v in summary.items() if k != "shape_repairs"})
    print({n: len(t.rows) for n, t in sorted(T.items())})


if __name__ == "__main__":
    main()
