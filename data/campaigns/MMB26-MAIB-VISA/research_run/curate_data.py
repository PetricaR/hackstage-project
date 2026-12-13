"""Curate MMB26-MAIB-VISA: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-13).

    python data/campaigns/MMB26-MAIB-VISA/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, prune_orphans, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "MMB26-MAIB-VISA"
TODAY = "2026-12-13"
GALA = "2026-11-10"
MMB = "https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/"
postprocess(CAMPAIGN_DIR, KEY)
T = load_tables(CAMPAIGN_DIR / "data")
E, R, P, TA, H = (T[f"{n}.csv"] for n in ("entities", "relationships", "people", "talents", "talent_brand_history"))


def gap(text, eid, q, why, src):
    T["gaps.csv"].rows.append(new_row(T["gaps.csv"], gap=text, entity_id=eid, graph_question=q, why_it_matters=why, suggested_source=src))


def kpi(name, value, unit, period, url, conf="CONFIRMED", cls="ACTUAL"):
    T["kpis.csv"].rows.append(new_row(T["kpis.csv"], kpi=name, value=str(value), unit=unit, measurement_period=period,
                                      source_url=url, data_classification=cls, confidence=conf))


def forget(*ids):
    """Remove entities everywhere: own rows, edges and ID lists."""
    for t in T.values():
        key = t.header[0]
        drop(t, lambda r: r.get(key) in ids or r.get("source_id") in ids or r.get("target_id") in ids)
        for r in t.rows:
            for h in t.header:
                if h.endswith(("_ids", "_ids_with_roles")) and any(i in (r[h] or "") for i in ids):
                    r[h] = ";".join(x for x in r[h].split(";") if x.split("=")[0].strip() not in ids) or U


def finish():
    prune_orphans(T, C)
    save_tables(CAMPAIGN_DIR / "data", T)
    print(KEY, {n[:-4]: len(t.rows) for n, t in sorted(T.items())})


C, M, V, NRG, BIS, EV = ("campaign:maib-visa-electric-spring", "brand:maib", "brand:visa", "agency:nrg-publicis-moldova", "company:bisconcert",
                         "event:electric-spring-2026")
PROMO = "https://www.maib.md/ro/promotii-maib/electric-spring-2026-incepe-alaturi-de-maib-si-visa"
REG = "https://www.maib.md/files/2026/regulamente/Extras-din-PROGRAMUL-Electric-Spring-2026.pdf"
MT = "https://mticket.md/ro/electric-spring-1810.html"
MT_EN = "https://mticket.md/en/electric-spring-1810.html"
IT = "https://iticket.md/event/electric-spring-2026-find-your-harmony-edition"
WIKI_AR = "https://en.wikipedia.org/wiki/Andrew_Rayel"
YT = "https://www.youtube.com/watch?v="
ACC = "account:youtube:maib"
LINE = "MMB credit line: maib, Visa, NRG Publicis Moldova"
START, END = "2025-12-16", "2026-03-07"

# ── Removed ──
# xI6DY-3VLhY is a 2025 Memory Loss DJ set (unrelated); dyDhAZUy7RE is a fan re-upload (WorldMixNation); Q_GYt6gqYCs is the 2025 edition.
# Brand histories from a 403 page (ppcassist) and label rows from 1001tracklists are dropped; maib board members and the ticketing firm's
# registered administrators are not campaign credits; Moldindconbank promotions stay as competitors only.
forget("content:youtube-xI6DY-3VLhY", "content:youtube-dyDhAZUy7RE", "content:youtube-Q_GYt6gqYCs", "brand:native-instruments", "brand:zagg",
       "company:astral-rec", "company:exx-muzik", "person:aliona-stratan", "person:macar-stoianov", "person:dmitrii-sergheev", "person:veaceslav-cretu",
       "market:ro-bucharest")
drop(R, lambda r: r["relationship_type"] == "COMPETES_WITH")
drop(R, lambda r: r["source_id"] == M and r["relationship_type"] == "CLIENT_OF")  # cited page is another maib campaign ("Știm cum e")
drop(R, lambda r: r["source_id"] == C and r["relationship_type"] == "IN_MARKET" and r["target_id"] != "market:md-chisinau")

# ── Campaign ──
upsert(E, "entity_id", C, description="maib × Visa as general partners of Electric Spring 2026 (Arena Chișinău, 7 Mar 2026) for the third year: "
       "raffle of 500 tickets for new maib red cards (26 Jan–1 Mar), 20% off with red / Visa Signature and 10% with other maib Visa cards, "
       "Andrew Rayel meet-up at maib park. MMB 2026 Bronze, Best Live Music × Brand Experience", evidence_url=PROMO, evidence_type="brand_site", confidence="CONFIRMED")
set_period(T, C, START, END)
for b in (M, V):
    set_rel(R, C, "FOR_BRAND", b, role="general partner", campaign_id=C, valid_from=START, valid_to=END, evidence_url=PROMO, evidence_type="brand_site",
            confidence="CONFIRMED", notes=f"Third consecutive year as general partners. {LINE}")
drop(R, lambda r: r["source_id"] == C and r["relationship_type"] == "RUN_BY")
set_rel(R, C, "RUN_BY", M, role="promotion organizer", campaign_id=C, valid_from="2026-01-26", valid_to="2026-03-01", evidence_url=REG, evidence_type="official_rules",
        confidence="CONFIRMED", notes="Promotion rules: organizer BC 'MAIB' SA with Visa International Service Association")
set_rel(R, NRG, "CREDITED_ON", C, role="agency", campaign_id=C, valid_from=START, valid_to=END, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED",
        notes=f"{LINE}; role not described publicly")
drop(R, lambda r: r["source_id"] == BIS and r["relationship_type"] == "CREDITED_ON")

# ── Event ──
upsert(T["events.csv"], "event_id", EV, name="Electric Spring 2026 – Find Your Harmony Edition", event_type="festival", city="market:md-chisinau", venue="Arena Chișinău",
       start_date=END, end_date=END, organizer_id=BIS, sponsor_ids=f"{M};{V}",
       talent_ids="talent:youna;talent:andrew-rayel;talent:morten;talent:taly-shum;talent:mavrin;talent:terra-blvck;talent:anil-aras;talent:magic-flowers;talent:od-slash;talent:moushie;talent:mishy;talent:skyweep;talent:flade;talent:cats",
       brand_integration="General partners maib & Visa; 4 stages; DJ contest, fashion contest, achievements with prizes; card discounts at ticketing",
       attendance=U, campaign_id=C, evidence_url=MT, evidence_type="ticketing", confidence="CONFIRMED")
drop(R, lambda r: r["source_id"] == EV and r["relationship_type"] == "ORGANIZED_BY")
set_rel(R, EV, "ORGANIZED_BY", BIS, role="organizer", campaign_id=C, valid_from=END, valid_to=END, evidence_url=MT_EN, evidence_type="ticketing", confidence="CONFIRMED",
        notes="Organizer named on the ticketing page (with NRG Moldova; not modelled as an entity: the graph merges it with NRG Publicis)")
for b in (M, V):
    set_rel(R, b, "SPONSORS", EV, role="general partner", campaign_id=C, valid_from=END, valid_to=END, evidence_url=PROMO, evidence_type="brand_site", confidence="CONFIRMED")
HEAD = ("talent:youna", "talent:andrew-rayel", "talent:morten")
for r in R.rows:
    if r["relationship_type"] in ("PARTICIPATED_IN", "PERFORMED_AT") and r["source_id"].startswith("talent:"):
        r.update(valid_from=END, valid_to=END, evidence_url=MT, evidence_type="ticketing", confidence="CONFIRMED",
                 role="headliner" if r["source_id"] in HEAD else "performer", properties="deliverables=festival set")
set_rel(R, "talent:andrew-rayel", "PARTICIPATED_IN", C, role="headliner; meet-up at maib park", properties="deliverables=festival set;meet-up with maib",
        campaign_id=C, valid_from="2026-03", valid_to=END, evidence_url=YT + "qMK8A243W2g", evidence_type="platform", confidence="CONFIRMED",
        notes="maib video (2 Mar 2026) of the meet-up at maib park")
for t in [r["talent_id"] for r in TA.rows]:
    if not any(r["source_id"] == t and r["relationship_type"] == "PERFORMED_AT" for r in R.rows):
        set_rel(R, t, "PERFORMED_AT", EV, role="headliner" if t in HEAD else "performer", campaign_id=C, valid_from=END, valid_to=END, evidence_url=MT,
                evidence_type="ticketing", confidence="CONFIRMED")
# countries guessed by the raw research are kept only where a source states them
for r in TA.rows:
    if r["talent_id"] == "talent:andrew-rayel":
        r.update(city="market:md-chisinau", country="market:md", evidence_url=WIKI_AR, evidence_type="news", confidence="CONFIRMED")
    elif r["talent_id"] == "talent:morten":
        r.update(city=U, country="market:dk", management_agency_id=U, evidence_url="https://via.ritzau.dk/pressemeddelelse/12140132/morten-og-wwf-lancerer-ny-tojkollektion?publisherId=11565599",
                 evidence_type="press_release", confidence="CONFIRMED")
    elif r["talent_id"] == "talent:youna":
        r.update(city=U, country="market:kr")
    elif r["talent_id"] in ("talent:skyweep",):
        r.update(country="market:md")
    else:
        r.update(country=U)
for r in R.rows:  # talent-agency row from a celebrity-contact tracker
    if r["source_id"] == "talent:morten" and r["relationship_type"] == "REPRESENTED_BY":
        r.update(confidence="UNVERIFIED", notes="Only a booking-contact tracker; not checked")
drop(R, lambda r: r["source_id"] == "talent:andrew-rayel" and r["relationship_type"] == "SIGNED_TO")
set_rel(R, "talent:andrew-rayel", "SIGNED_TO", "company:inharmony-music", role="own label", evidence_url=WIKI_AR, evidence_type="news", confidence="CONFIRMED",
        notes="Founder of inHarmony Music (Armada imprint)")

# ── People: only the agency head (sourced) – not a campaign credit ──
P.rows = [r for r in P.rows if r["person_id"] in ("person:eugen-boico", "person:ruxanda-capmari")]
drop(R, lambda r: r["relationship_type"] == "CREDITED_PERSON_ON")
for r in P.rows:
    r["campaign_role"] = U
for r in R.rows:
    if r["relationship_type"] == "WORKS_AT" and r["source_id"] in ("person:eugen-boico", "person:ruxanda-capmari"):
        r["valid_from"] = U
        if r["source_id"] == "person:eugen-boico":
            r.update(evidence_url="https://www.maib.md/ro/stim-cum-e", evidence_type="brand_site", properties="title=General Director")
        else:
            r.update(properties="title=Marketing Director")

# ── Content (maib channel) ──
T["content.csv"].rows = []
drop(R, lambda r: r["source_id"].startswith("content:") or r["target_id"].startswith("content:"))
set_youtube(T["content.csv"], C, TODAY, (
    ("32YzlGx7LVc", START, "287", ACC, M, M, "brand_owned", U),
    ("tMY4jPBbDwI", "2026-01-12", "463", ACC, M, M, "brand_owned", U),
    ("8pYfju7nPI4", "2026-01-21", "331", ACC, M, M, "brand_owned", U),
    ("qMK8A243W2g", "2026-03-02", "400", ACC, M, M, "brand_owned", U),
))
for r in T["content.csv"].rows:
    r["format"] = "youtube_short"
upsert(T["accounts.csv"], "account_id", ACC, owner_id=M, platform="youtube", handle="maib", url="https://www.youtube.com/channel/UCCWcd1e2IhNZlFtFJ64wfdw",
       platform_id="UCCWcd1e2IhNZlFtFJ64wfdw", metric_source="platform", evidence_url=YT + "32YzlGx7LVc")
set_rel(R, M, "HAS_ACCOUNT", ACC, evidence_url=YT + "32YzlGx7LVc", evidence_type="platform", confidence="CONFIRMED")

# ── KPIs / financials ──
T["kpis.csv"].rows = []
kpi("Tickets offered in the raffle for new maib red cards", 500, "tickets", "2026-01-26/2026-03-01", PROMO, cls="TARGET")
kpi("Tickets offered per draw", 250, "tickets", "two draws", PROMO, cls="TARGET")
kpi("Discount with maib red / Visa Signature", 20, "percent", "2026-01-26/2026-03-07", PROMO)
kpi("Discount with other maib Visa cards", 10, "percent", "2026-01-26/2026-03-07", PROMO)
kpi("Consecutive years as general partners", 3, "years", "2024–2026", PROMO)
for vid, title in (("32YzlGx7LVc", "Electric Spring revine în 2026 alături de maib și Visa"), ("tMY4jPBbDwI", "Ia-ți biletele la Electric Spring 2026 cu 20% reducere"),
                   ("8pYfju7nPI4", "Line-up exploziv la Electric Spring 2026"), ("qMK8A243W2g", "Ne revedem pe 7 martie – Andrew Rayel la maib park")):
    r = next(r for r in T["content.csv"].rows if vid in r["content_url"])
    kpi(f"YouTube views – {title}", r["views"], "views", f"{r['publication_date']}/{TODAY}", YT + vid)
F = T["financials.csv"]
F.rows = []
for item, v, src, note in (("Ticket price from 18 Feb 2026", "600", MT, "Price tier on mticket.md ('prices will rise')"),
                           ("Ticket price (iticket.md listing)", "700", IT, "Later tier; capture date unknown")):
    F.rows.append(new_row(F, item=item, value=v, currency="MDL", classification="CONFIRMED", applies_to_id=EV, assumptions=note, source_url=src))

# ── Brand histories ──
drop(H, lambda r: "ppcassist" in (r.get("evidence_url") or ""))
for r in H.rows:
    if r["talent_id"] == "talent:morten" and r["brand_id"] == "brand:wwf":
        r.update(partnership_type="product_collab", campaign_name="Clothing collection with WWF Verdensnaturfonden", evidence_type="press_release")
    if r["brand_id"] == "brand:culture-kings":
        r.update(partnership_type="event", campaign_name="Road to Ultra Australia (performer)", notes=U)
drop(R, lambda r: r["relationship_type"] == "WORKED_WITH" and r["target_id"] in ("brand:native-instruments", "brand:zagg"))

# ── Competitors ──
for r in T["competitor_campaigns.csv"].rows:
    r["notes"] = f"Moldindconbank × Mastercard concert discount (competitor bank and card scheme). {r.get('notes', '')}".strip()
    r["market"] = "market:md"
drop(T["competitor_campaigns.csv"], lambda r: "newsmaker.md" in (r.get("evidence_url") or ""))  # source 403

# ── Award ──
AW = "award:mmb-2026-bronze-live-music"
upsert(T["awards.csv"], "award_id", AW, category="Best Live Music × Brand Experience", result="WIN", level="Bronze", source_url=MMB,
       credited_entity_ids=f"{M};{V};{NRG}", credited_as_listed="maib, Visa, NRG Publicis Moldova")
upsert(E, "entity_id", AW, name="MMB 2026 – Best Live Music × Brand Experience (Bronze)", entity_type="Award", evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
set_rel(R, C, "WON_AWARD", AW, properties="result=win;level=bronze", campaign_id=C, valid_from=GALA, valid_to=GALA, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")

# ── Timeline ──
set_timeline(T["timeline.csv"], (
    (START, "Partnership announced", "Moldova", f"{C};{M};{V}", "maib and Visa return as general partners of Electric Spring 2026", YT + "32YzlGx7LVc"),
    ("2026-01-12", "Ticket discount video", "Moldova", f"{C};{M}", "20% off with the maib red card", YT + "tMY4jPBbDwI"),
    ("2026-01-21", "Line-up announced", "Moldova", f"{C};talent:youna;talent:andrew-rayel;talent:morten", "YOUNA, Andrew Rayel, Morten and others", YT + "8pYfju7nPI4"),
    ("2026-01-26", "Card promotion starts", "Moldova", f"{C};{M};{V}", "Raffle of 500 tickets for new maib red cards (two draws of 250); runs to 1 Mar", PROMO),
    ("2026-03-02", "Andrew Rayel at maib park", "Chișinău", f"{C};{M};talent:andrew-rayel", "Meet-up video published", YT + "qMK8A243W2g"),
    (END, "Electric Spring 2026", "Arena Chișinău", f"{EV};{M};{V}", "Festival, four stages", MT),
    (GALA, "MMB Music x Brands Awards", "Bucharest", f"{C};{AW}", "Bronze, Best Live Music × Brand Experience", MMB),
))
T["gaps.csv"].rows = []
gap("Results of the card promotion", C, "Q4", "No figures on new red cards, ticket sales or attendance", "maib")
gap("NRG Publicis Moldova's role", NRG, "Q5", "Credited by MMB; no description of its work on this campaign", "NRG Publicis Moldova")
gap("Festival videos", EV, "Q4", "Sets are only on fan / third-party channels (e.g. a Taly Shum set, K5Hvcart6PQ, not checked)", "YouTube")
gap("Combined ID in the graph", "company:bisconcert", "Q5", "Graph v3 has an entity 'company:bisconcert;agency:nrg-publicis-moldova' (two IDs in one)", "graph maintainers")

T["sources.csv"].rows = []
set_sources(T["sources.csv"], C, TODAY, (
    ("MMB Winners 2026", MMB, "MMB", GALA, "award_credit", "Bronze, Best Live Music × Brand Experience; credit: maib, Visa, NRG Publicis Moldova", "CONFIRMED"),
    ("Electric Spring 2026 începe alături de maib și Visa", PROMO, "maib", "2026-01-26", "brand_site", "Third year as general partners; raffle and discounts", "CONFIRMED"),
    ("Promotion rules (extract)", REG, "maib", "2026-01", "official_rules", "Organizer BC 'MAIB' SA with Visa International Service Association", "CONFIRMED"),
    ("Electric Spring 2026 tickets", MT, "mticket.md", "2026", "ticketing", "Line-up, four stages, price tier, card discounts", "CONFIRMED"),
    ("Electric Spring 2026 (iticket)", IT, "iticket.md", "2026", "ticketing", "Arena Chișinău, 700 lei", "CONFIRMED"),
    ("maib YouTube shorts", YT + "32YzlGx7LVc", "YouTube (maib)", START, "platform", "Four campaign shorts read on 2026-12-12", "CONFIRMED"),
    ("Andrew Rayel – Wikipedia", WIKI_AR, "Wikipedia", U, "news", "Born in Chișinău; founder of inHarmony Music", "CONFIRMED"),
))
for mid, name in (("market:dk", "Denmark"), ("market:kr", "South Korea")):
    upsert(E, "entity_id", mid, name=name, entity_type="Market")
finish()
