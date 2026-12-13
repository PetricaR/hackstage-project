"""Curate MMB26-VISA-UNTOLD: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-13).

    python data/campaigns/MMB26-VISA-UNTOLD/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, prune_orphans, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "MMB26-VISA-UNTOLD"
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


def person(pid, name, title, org, role, url, et, employed=True):
    """Person row + entity + credit on the campaign (+ WORKS_AT for employees)."""
    upsert(P, "person_id", pid, name=name, title=title, organization_id=org, campaign_role=role, evidence_url=url, evidence_type=et, confidence="CONFIRMED")
    upsert(E, "entity_id", pid, name=name, entity_type="Person", description=title, campaign_role=role, evidence_url=url, evidence_type=et, confidence="CONFIRMED")
    set_rel(R, pid, "CREDITED_PERSON_ON", C, role=role, campaign_id=C, evidence_url=url, evidence_type=et, confidence="CONFIRMED")
    if employed and org != U:
        set_rel(R, pid, "WORKS_AT", org, properties=f"title={title}", evidence_url=url, evidence_type=et, confidence="CONFIRMED")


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


C, B, F, LA = "campaign:untold-creators-by-visa-from-first-step-to-mainstage", "brand:visa", "festival:untold", "agency:line-agency"
REGS = "https://www.untoldcreators.com/regulations"
ED26 = "https://www.untoldcreators.com/2026-edition"
IQ25 = "https://www.iqads.ro/articol/71928/untold-creators-by-visa-roxana-popa-avem-o-generatie-creativa-cu-un-potential"
BIZ25 = "https://www.revistabiz.ro/untold-creators-by-visa-programul-pentru-tinerii-care-vor-o-cariera-in-industria-muzicala/"
BR25 = "https://business-review.eu/business/media-marketing/over-6000-young-people-enrolled-in-the-2025-edition-of-untold-creators-by-visa-286723"
VISA_PAGE = "https://www.visa.ro/untold-creators-by-visa.html"
VISA_SPONS = "https://www.visa.ro/untoldsponsorship.html"
WIKIDATA = "https://www.wikidata.org/wiki/Q141790434"
MIXMAG = "https://mixmag.net/feature/untold-festival-2025-review"
RM = "https://hotnews.ro/cum-te-simti-untold-regina-maria-te-invita-sa-te-reconectezi-cu-emotiile-tale-1766688"
DEDEMAN = "https://www.iqads.ro/articol/75209/noul-spot-dedeman-il-include-pe-marko-glass-intr-un-statement-despre-influenta"
ROSPIN = "https://www.thewoman.ro/se-lanseaza-campania-daca-vrem-putem-150-000-de-euro-pentru-satelitul-care-va-observa-padurile-si-vegetati"
YT = "https://www.youtube.com/watch?v="
ACC = "account:youtube:untoldcreators"
BELLE_ACC = "account:youtube:belle_music"

# ── Removed: unsupported or unrelated rows ──
# "Dudadu Flip" is not in the cited video (GOLDCHER | UNTOLD Office Sessions); "Lorenzio" is not who the 2026 mix credits (AFTERMATH);
# UNTOLD S.R.L. as a legal entity is not in any source (UNTOLD is credited as the festival); HONOR × Moga not in the cited Golden Drum page;
# the BCR "18 ani" competitor row carried another campaign's agencies; UNTOLD 2024 has no sourced campaign detail.
forget("song:goldcher-irina-rimes-dudadu-flip", "talent:lorenzio", "company:untold-srl", "brand:honor", "group:honor", "event:untold-2024",
       "award:mmb-2026-silver-emerging", "company:studio-66-records")
drop(T["competitor_campaigns.csv"], lambda r: r.get("brand_id") == "brand:bcr")
for r in T["competitor_campaigns.csv"].rows:  # maib promo 26 Jan – 1 Mar 2026, event 7 Mar 2026 (see MMB26-MAIB-VISA)
    r.update(start_date="2026-01-26", end_date="2026-03-07", evidence_url="https://www.maib.md/ro/promotii-maib/electric-spring-2026-incepe-alaturi-de-maib-si-visa")
T["content.csv"].rows = []
drop(T["kpis.csv"], lambda r: r["kpi"].startswith("YouTube views"))

# ── Campaign, brand, organiser ──
upsert(E, "entity_id", C, description="Visa × UNTOLD mentorship programme for young DJs, producers, content creators and event planners; launched April 2024, "
       "80 participants a year (95 in 2026); the 2025 DJ winner (GOME) played the UNTOLD Mainstage. MMB 2026 Silver, Best Support for Emerging Talent",
       evidence_url=BR25, evidence_type="trade_press", confidence="CONFIRMED")
drop(R, lambda r: r["source_id"] == C and r["relationship_type"] == "RUN_BY")
set_rel(R, C, "FOR_BRAND", B, role="main_sponsor", campaign_id=C, evidence_url=VISA_PAGE, evidence_type="brand_site", confidence="CONFIRMED")
set_rel(R, C, "RUN_BY", LA, role="organizer", campaign_id=C, evidence_url=REGS, evidence_type="official_rules", confidence="CONFIRMED",
        notes="Organizer under the 2026 regulations; credited in the MMB line")
set_rel(R, F, "CREDITED_ON", C, role="co-creator / festival", campaign_id=C, evidence_url=BR25, evidence_type="trade_press", confidence="CONFIRMED",
        notes="'co-created by UNTOLD and Visa'; Wikidata lists UNTOLD Festival as organizer")
set_period(T, C, "2024-04", U)

# ── Mentors (2025 edition) and 2025 finalists ──
for t, src, note in (("talent:marius-moga", BIZ25, "Music production mentor 2025"), ("talent:goldcher", BIZ25, "DJ mentor 2025"),
                     ("talent:george-hora", BR25, "Mentor 2025"), ("talent:ag-swifty", BR25, "Music production mentor 2025")):
    set_rel(R, t, "PARTICIPATED_IN", C, role="mentor", campaign_id=C, valid_from="2025-05", valid_to="2025-07", evidence_url=src, evidence_type="trade_press",
            confidence="CONFIRMED", notes=note)
for t, name, props in (("talent:gome", "GOME", "winner=yes;deliverables=closing party set;UNTOLD 2025 Mainstage (15 min) and Time stage (1 h)"),
                       ("talent:belle", "BELLE", "finalist=yes;deliverables=closing party set"), ("talent:ashpot", "ASHPOT", "finalist=yes"),
                       ("talent:pavlo-vicci", "PAVLO VICCI", "finalist=yes"), ("talent:nomad", "NOMAD", "finalist=yes")):
    set_rel(R, t, "PARTICIPATED_IN", C, role="participant (DJ pillar, 2025)", properties=props, campaign_id=C, valid_from="2025-05", valid_to="2025-08",
            evidence_url=BR25, evidence_type="trade_press", confidence="CONFIRMED", notes="Finalist DJs, closing party 15 July 2025; GOME chosen by public vote")
    upsert(TA, "talent_id", t, stage_name=name, talent_type="dj", country="market:ro", status="active")
    upsert(E, "entity_id", t, name=name, entity_type="Talent")
# 2026 DJ candidates: mixes published by the programme channel ("Vote for him on www.untoldcreators.com")
upsert(TA, "talent_id", "talent:aftermath", stage_name="AFTERMATH", talent_type="dj", status="active", evidence_url=YT + "1IQ8mEx-Q0o",
       evidence_type="content", confidence="CONFIRMED")
upsert(E, "entity_id", "talent:aftermath", name="AFTERMATH", entity_type="Talent", evidence_url=YT + "1IQ8mEx-Q0o", evidence_type="content", confidence="CONFIRMED")
for t, vid, d in (("talent:sasac", "3AA_GL-Fwww", "2026-05-29"), ("talent:sima", "6Ovg18KnQYw", "2026-05-28"), ("talent:aftermath", "1IQ8mEx-Q0o", "2026-05-28")):
    set_rel(R, t, "PARTICIPATED_IN", C, role="participant (DJ pillar, 2026)", properties="deliverables=video mix", campaign_id=C, valid_from=d[:7], valid_to=U,
            evidence_url=YT + vid, evidence_type="content", confidence="CONFIRMED", notes="Mix on the UNTOLD Creators by Visa channel; nationality not stated (2026 went international)")
    upsert(TA, "talent_id", t, country=U, city=U, languages=U, niche_topics=U)
for t in ("talent:marius-moga", "talent:george-hora"):
    drop(R, lambda r: r["source_id"] == t and r["relationship_type"] == "SIGNED_TO")
set_rel(R, "talent:marius-moga", "SIGNED_TO", "company:demoga-music", role="own label", evidence_url="https://ro.wikipedia.org/wiki/Marius_Moga",
        evidence_type="news", confidence="CONFIRMED", notes="Wikipedia lists DeMoga Music among his labels (with Mof Records, Roton)")
upsert(TA, "talent_id", "talent:george-hora", management_agency_id=U, label_id=U)
upsert(TA, "talent_id", "talent:goldcher", evidence_url="https://goldchermusic.com/", evidence_type="talent_site", confidence="UNVERIFIED")  # cited bio page 403
upsert(T["accounts.csv"], "account_id", ACC, platform="youtube", platform_id="UCuy0bwRq-3J69i0fFmnnyfQ", evidence_url=YT + "Vzlj5J34AKQ")
upsert(T["accounts.csv"], "account_id", BELLE_ACC, platform_id="UCH9WZHelQG0huVjzZdnfO8g", evidence_url=YT + "9f9LQM0zbTo")

# ── People ──
P.rows = []
drop(R, lambda r: r["source_id"].startswith("person:"))
person("person:roxana-popa", "Roxana Popa", "Project Manager UNTOLD Creators", U, "project manager", IQ25, "trade_press", employed=False)
person("person:micsunescu-ruxandra", "Ruxandra Micșunescu", "Administrator, Line Agency S.R.L.", LA, "legal representative of the organizer", REGS, "official_rules")
person("person:aura-toma", "Aura Toma", "Head of Marketing Visa for Romania, Bulgaria, Croatia and Slovenia", B, "brand lead", BR25, "trade_press")
person("person:flavia-gherman", "Flavia Gherman", "Head of Partnership, UNTOLD Universe", U, "festival partnership lead", BR25, "trade_press", employed=False)
for pid, name, title, src in (("person:anamaria-hancu", "Anamaria Hancu", "Brand strategy and digital communication specialist", BIZ25),
                              ("person:lucian-popescu", "Lucian Popescu", "Photographer and digital storyteller", BIZ25),
                              ("person:ana-filip", "Ana Filip", "Mentor 2025", BR25), ("person:andrei-nebunoiu", "Andrei Nebunoiu", "Mentor 2025", BR25),
                              ("person:madalina-dorobantu", "Mădălina Dorobanțu", "Mentor 2025", BR25)):
    person(pid, name, title, U, "mentor 2025", src, "trade_press", employed=False)

# ── Visa × UNTOLD sponsorship and events ──
set_rel(R, B, "SPONSORS", "event:untold-2025", role="Official Payment Partner", valid_from="2025-08", valid_to="2025-08", evidence_url=VISA_SPONS,
        evidence_type="brand_site", confidence="CONFIRMED", notes="Visa and UNTOLD partners for 8 years (Visa page, undated)")
upsert(T["events.csv"], "event_id", "event:untold-2025", start_date="2025-08", end_date="2025-08", talent_ids="talent:gome",
       organizer_id=U, brand_integration="Official Payment Partner; GOME (programme winner) on the Mainstage and the Time stage", attendance=U,
       evidence_url=MIXMAG, evidence_type="news", confidence="CONFIRMED")
upsert(T["events.csv"], "event_id", "event:creators-closing-party-2025", event_type="closing_party", organizer_id=U, evidence_url=BR25, evidence_type="trade_press")
set_rel(R, "talent:gome", "PERFORMED_AT", "event:untold-2025", role="performer", properties="stage=Mainstage (15 min) and Time stage (1 h)", campaign_id=C,
        valid_from="2025-08", valid_to="2025-08", evidence_url=MIXMAG, evidence_type="news", confidence="CONFIRMED")

# ── KPIs ──
T["kpis.csv"].rows = [r for r in T["kpis.csv"].rows if r["kpi"] in ("Applicants 2025", "Applicants 2026", "Mentorship Hours 2025", "Selected Participants")]
for r in T["kpis.csv"].rows:
    if r["kpi"] == "Selected Participants":
        r.update(kpi="Selected participants per edition (20 per pillar)", measurement_period="2026 regulations")
kpi("Applicants 2024", 2500, "people", "2024", IQ25)
kpi("Selected participants 2024", 80, "people", "2024", IQ25)
kpi("Participants who joined the UNTOLD team 2024", 4, "people", "2024", IQ25)
kpi("Selected participants 2026", 95, "people", "2026", ED26)
kpi("Mentorship hours 2026", 100, "hours (more than)", "2026", ED26)
kpi("Industry mentors 2026", 30, "people (more than)", "2026", ED26)

# ── Content (read from the video pages) ──
set_youtube(T["content.csv"], C, TODAY, (
    ("Vzlj5J34AKQ", "2025-08-29", "819", ACC, "talent:gome", B, "brand_owned", U),
    ("3AA_GL-Fwww", "2026-05-29", "836", ACC, "talent:sasac", B, "brand_owned", U),
    ("6Ovg18KnQYw", "2026-05-28", "583", ACC, "talent:sima", B, "brand_owned", U),
    ("1IQ8mEx-Q0o", "2026-05-28", "402", ACC, "talent:aftermath", B, "brand_owned", U),
    ("KtPJKTh2mp4", "2025-08-18", "13291", BELLE_ACC, "talent:belle", B, "talent_post", U),
    ("9f9LQM0zbTo", "2025-10-03", "35194", BELLE_ACC, "talent:belle", B, "talent_post", U),
    ("7L9P5qqkQ2M", "2025-09-05", "1103", U, "talent:gome", U, "organic", U),
))
for vid, title in (("Vzlj5J34AKQ", "GOME @ Main Stage, UNTOLD Festival 2025"), ("3AA_GL-Fwww", "SASAC - UNTOLD CREATORS BY VISA MIX 2026"),
                   ("6Ovg18KnQYw", "SIMA - UNTOLD CREATORS BY VISA MIX 2026"), ("1IQ8mEx-Q0o", "AFTERMATH - UNTOLD CREATORS BY VISA MIX 2026"),
                   ("KtPJKTh2mp4", "BELLE - Aftermovie @ Untold Festival (BELLE channel)"), ("9f9LQM0zbTo", "BELLE - Live Dj Set @ Untold Festival (BELLE channel)"),
                   ("7L9P5qqkQ2M", "GOME @ UNTOLD FESTIVAL - MAINSTAGE 2025 (itsGome channel)")):
    r = next(r for r in T["content.csv"].rows if vid in r["content_url"])
    kpi(f"YouTube views – {title}", r["views"], "views", f"{r['publication_date']}/{TODAY}", YT + vid, cls="ACTUAL")

# ── Marius Moga's other brand work ──
H.rows = [r for r in H.rows if r["talent_id"] != "talent:marius-moga"]
for bid, bname, cat, sub, ptype, cname, start, end, url, et in (
        ("brand:regina-maria", "Regina Maria", "Healthcare", "hospitals", "campaign", "Cum te simți, UNTOLD? (MMB26-RM-UNTOLD)", "2024-07-29", "2024-08-29", RM, "news"),
        ("brand:dedeman", "Dedeman", "Retail", "DIY", "campaign", "Dedeman spot with Marko Glass (main character)", "2026-04-09", U, DEDEMAN, "trade_press"),
        ("brand:rospin", "ROSPIN", "Technology", "aerospace", "endorsement", "Dacă vrem, putem – satellite crowdfunding (supporter)", "2024-06-21", U, ROSPIN, "news")):
    H.rows.append(new_row(H, talent_id="talent:marius-moga", brand_id=bid, brand_name=bname, brand_category=cat, brand_subcategory=sub, partnership_type=ptype,
                          campaign_name=cname, start_date=start, end_date=end, is_competitor_of_campaign_brand="no", overlaps_campaign_period="unknown",
                          evidence_url=url, evidence_type=et, confidence="CONFIRMED"))
    set_rel(R, "talent:marius-moga", "WORKED_WITH", bid, role=ptype, valid_from=start, valid_to=end, evidence_url=url, evidence_type=et, confidence="CONFIRMED")

# ── Awards ──
for aid, cat, res, lvl in (("award:mmb-2026-silver", "Best Support for Emerging Talent", "WIN", "Silver"), ("award:mmb-2026-shortlist", "Music for Good Award", "SHORTLIST", U)):
    upsert(T["awards.csv"], "award_id", aid, category=cat, result=res, level=lvl, source_url=MMB)
    upsert(E, "entity_id", aid, name=f"MMB 2026 – {cat} ({lvl if res == 'WIN' else 'shortlist'})", entity_type="Award", evidence_url=MMB,
           evidence_type="award_credit", confidence="CONFIRMED")
    set_rel(R, C, "WON_AWARD", aid, properties=f"result={res.lower()}" + (f";level={lvl.lower()}" if lvl != U else ""), campaign_id=C,
            valid_from=GALA, valid_to=GALA, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")

# ── Timeline ──
set_timeline(T["timeline.csv"], (
    ("2024-04", "Programme launched", "Romania", f"{C};{B}", "First edition; 2,500 applicants, 80 selected", IQ25),
    ("2024-06-18", "First mentorship programme starts", "Romania", C, "IQads article cited by Wikidata", WIKIDATA),
    ("2025-05-09", "Second edition launched", "Romania", f"{C};{B};{F}", "Four pillars; registration until 11 May", BIZ25),
    ("2025-07-15", "Closing party 2025", "Romania", f"{C};talent:gome;talent:belle;talent:ashpot;talent:pavlo-vicci;talent:nomad",
     "Five finalist DJs; GOME chosen by public vote for the UNTOLD 2025 Mainstage", BR25),
    ("2025-08", "GOME plays UNTOLD 2025", "Cluj-Napoca", "talent:gome;event:untold-2025", "Mainstage and Time stage slots won in the programme", MIXMAG),
    ("2026-03-15", "2026 registration opens", "online", f"{C};{LA}", "Registration 15 March – 1 May 2026", REGS),
    ("2026-05-28", "2026 DJ candidate mixes published", "YouTube", f"{C};talent:sima;talent:aftermath;talent:sasac", "Public vote on untoldcreators.com", YT + "6Ovg18KnQYw"),
    (GALA, "MMB Music x Brands Awards", "Bucharest", f"{C};award:mmb-2026-silver;award:mmb-2026-shortlist",
     "Silver, Best Support for Emerging Talent; shortlist, Music for Good Award", MMB),
))

# ── Gaps ──
T["gaps.csv"].rows = []
gap("Which edition the MMB entry covers", C, "Q1", "The title fits the 2025 edition (GOME to the Mainstage) but the entry is not described publicly", "MMB / Line Agency")
gap("2026 winners", C, "Q2", "The 2026 page does not name the winners or who played the Mainstage", "untoldcreators.com / UNTOLD Creators channel")
gap("Budget and Visa's spend", C, "Q3", "No public figure", "Visa Romania")
gap("Stage names vs. people for 2026 mixes", "talent:aftermath", "Q2", "AFTERMATH, SIMA, SASAC are only names on the programme channel", "untoldcreators.com Creators Work page")

# ── Sources ──
T["sources.csv"].rows = []
set_sources(T["sources.csv"], C, TODAY, (
    ("MMB Winners 2026", MMB, "MMB", GALA, "award_credit", "Silver, Best Support for Emerging Talent; shortlist, Music for Good; credit: Visa, UNTOLD, Line Agency", "CONFIRMED"),
    ("Regulations of the Untold Creators programme", REGS, "UNTOLD Creators", "2026", "official_rules", "Organizer Line Agency S.R.L. (admin. Ruxandra Micșunescu); 18–35; free; 80 selected; registration 15 Mar–1 May 2026", "CONFIRMED"),
    ("2026 Edition", ED26, "UNTOLD Creators", "2026", "brand_site", "11,550 applicants, 95 selected, 100+ mentorship hours, 30+ experts; international", "CONFIRMED"),
    ("Roxana Popa interview", IQ25, "IQads", "2025-05-21", "trade_press", "Launched April 2024; 2,500 applicants, 80 selected, 4 joined UNTOLD", "CONFIRMED"),
    ("Second edition launch", BIZ25, "Revista Biz", "2025-05-09", "trade_press", "Mentors Goldcher, Marius Moga, Anamaria Hancu, Lucian Popescu; quotes Aura Toma, Flavia Gherman", "CONFIRMED"),
    ("Over 6,000 young people enrolled in 2025", BR25, "Business Review", "2025-07-22", "trade_press", "Mentors; finalists BELLE, GOME, ASHPOT, PAVLO VICCI, NOMAD; GOME to the Mainstage", "CONFIRMED"),
    ("UNTOLD 2025 review", MIXMAG, "Mixmag", "2025-08", "news", "GOME: 1 h on the Time stage and 15 min on the Mainstage after winning the programme", "CONFIRMED"),
    ("Visa – UNTOLD Creators", VISA_PAGE, "Visa Romania", U, "brand_site", "Programme page", "CONFIRMED"),
    ("Visa – UNTOLD sponsorship", VISA_SPONS, "Visa Romania", U, "brand_site", "8 years of partnership; Official Payment Partner; hydration point", "CONFIRMED"),
    ("Wikidata Q141790434", WIKIDATA, "Wikidata", "2026-10-20", "other", "Inception 2024; sponsor Visa; organizer UNTOLD Festival", "CONFIRMED"),
))
finish()
