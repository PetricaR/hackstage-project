"""Curate MMB26-BRD-BEATAGORA: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-13).

    python data/campaigns/MMB26-BRD-BEATAGORA/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, prune_orphans, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "MMB26-BRD-BEATAGORA"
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


C, B, SE, Z = "campaign:beatagora", "brand:brd", "company:asociatia-star-education", "talent:zoli-toth"
HOME = "https://www.beatagora.ro/"
PROG = "https://www.beatagora.ro/program/"
ZOLI = "https://www.zolitoth.ro/beatagora/"
ZOLI23 = "https://www.zolitoth.ro/2023/10/15/beatagora-50-de-trupe-in-liceele-romanesti/"
CC = "https://contacteculturale.ro/2026/11/16/programul-beatagora-s-a-extins-in-6-noi-licee-din-romania-care-au-fost-dotate-cu-instrumente-muzicale/"
ORANGE = "https://fundatiaorange.ro/beatagora-asociatia-star-education/"
EURO = "https://www.euronews.ro/radio/articole/zoli-toth-la-euronews-feed-beatagora-programul-care-aduce-muzica-mai-aproape-de-t" + "inerii-din-romania"
GALA_RM = "https://rock-monsters.com/2026/06/08/event-recap-beatagora-2026-gala/"
GUITAR = "https://www.beatagora.ro/concursul-national-de-chitara-solo-beatagora-editia-a-ii-a-2026/"
GUITAR_JURY = "https://www.beatagora.ro/stiri/75-de-tineri-chitaristi-s-au-inscris-in-editia-a-doua-a-concursul-national-de-chitara-solo-beatagora/"
DRUMS = "https://www.beatagora.ro/concursul-national-de-tobe-beatagora/"
ALEXA = "https://alexisme.ro/2026/05/05/concurs-national-de-tobe-beatagora-pentru-elevi-si-liceeni-tobosarii-trupelor-byron-si-vita-de-vie-fac-parte-din-juriu-inscrieri-gratuite-pana-pe-17-mai-2026/"
GLITCH = "https://glitch-shop.com/project/beatagora/"
DECOR = "https://www.decoristic.ro/trofee-personalizate-din-beton-pentru-beatagora/"
ZENNYTH = "https://www.beatagora.ro/stiri/zennyth-debuteaza-cu-piesa-gary/"
FLAVIA = "https://www.romania-muzical.ro/stire/audio-interviu-cu-flavia-popa-secretar-general-brd-groupe-societe-generale/3954581/15/2"
ECO = "https://www.zolitoth.ro/eco/"
YT = "https://www.youtube.com/watch?v="
GALA_EV = "event:beatagora-gala-2026"

# The site's link is cut in the raw table; restore the full Euronews URL from the source list when present.
EURO = next((r["url"] for r in T["sources.csv"].rows if "euronews.ro" in (r.get("url") or "")), EURO)

# ── Removed ──
# Contest laureates are school pupils (drums: 7–11, 12–14, 15–19 age groups) – kept only as counts, never as talent nodes.
# "Suppressed" came from a Shazam page that belongs to another artist (Ella Langley).
forget("talent:radu-lestat", "talent:marin-dorian", "talent:pop-tobias", "talent:hints-botond", "song:zennyth-suppressed")
drop(T["accounts.csv"], lambda r: r["account_id"] == "account:apple_music:unknown")
drop(R, lambda r: r["relationship_type"] == "HAS_ACCOUNT" and r["target_id"] == "account:apple_music:unknown")

# ── Campaign, sponsors, organiser ──
upsert(E, "entity_id", C, description="National alternative music-education programme initiated by Zoli Toth, implemented by Asociația Star Education; "
       "BRD founding partner since the 2023–2024 pilot (5 schools), RetuRO main sponsor, Fundația Orange grant; 25 high schools, 23 localities, 50+ bands by late 2026. "
       "MMB 2026 Bronze, Music for Good", evidence_url=CC, evidence_type="news", confidence="CONFIRMED")
set_period(T, C, "2023-10", U)
set_rel(R, C, "FOR_BRAND", B, role="founding partner", campaign_id=C, valid_from="2023-10", evidence_url=ZOLI, evidence_type="talent_site", confidence="CONFIRMED",
        notes="'partenerul fondator este BRD Groupe Société Générale'; credited in the MMB line")
set_rel(R, C, "RUN_BY", SE, role="organizer / implementer", campaign_id=C, valid_from="2023-10", evidence_url=ZOLI23, evidence_type="talent_site", confidence="CONFIRMED",
        notes="'Asociația Star Education, ONG prin care desfășurăm BeatAgora'; credited in the MMB line")
set_rel(R, C, "FOR_BRAND", "brand:returo", role="main sponsor", campaign_id=C, valid_from=U, evidence_url=CC, evidence_type="news", confidence="CONFIRMED",
        notes="Main sponsor; 2026 '1 Minute Orchestra' contest (instruments from recyclable materials) in partnership with RetuRO")
set_rel(R, C, "FOR_BRAND", "brand:orange", role="grant (Fundația Orange)", campaign_id=C, valid_from=U, evidence_url=ORANGE, evidence_type="brand_site", confidence="CONFIRMED",
        notes="Fundația Orange project page, 8 Dec 2026; proposed by an Orange Romania employee")
set_rel(R, Z, "PARTICIPATED_IN", C, role="initiator / founder", properties="deliverables=concept;programme lead", campaign_id=C, valid_from="2023-10", valid_to=U,
        evidence_url=ZOLI, evidence_type="talent_site", confidence="CONFIRMED")
for a, role, src, et, vf, vt, note in (("agency:glitch", "visual identity", GLITCH, "agency_portfolio", "2024", U, "Visual identity, guide, social series, posters, merch (2024)"),
                                       ("company:decoristic", "trophies (supplier)", DECOR, "agency_portfolio", "2026-06", "2026-06", "Concrete trophies for the 2026 Laureates Gala")):
    set_rel(R, a, "CREDITED_ON", C, role=role, campaign_id=C, valid_from=vf, valid_to=vt, evidence_url=src, evidence_type=et, confidence="CONFIRMED", notes=note)

# ── Juries (professional musicians) ──
for t, band, src, vf, vt in (("talent:andrei-ilie", "byron", DRUMS, "2026-05-18", "2026-05-24"), ("talent:sorin-tanase", "Vița de Vie", DRUMS, "2026-05-18", "2026-05-24"),
                             ("talent:bubu-cernea", "Irina Rimes", DRUMS, "2026-05-18", "2026-05-24"), ("talent:marcel-moldovan", "Smiley", DRUMS, "2026-05-18", "2026-05-24"),
                             ("talent:claudiu-purcarin", "Nightlosers", DRUMS, "2026-05-18", "2026-05-24"),
                             ("talent:cezar-popescu", "Vița de Vie", GUITAR_JURY, "2026-02-09", "2026-02-15"), ("talent:cristian-comaroni", "Irina Rimes", GUITAR_JURY, "2026-02-09", "2026-02-15"),
                             ("talent:alex-zamfir", "Am Fost La Munte și Mi-a Plăcut", GUITAR_JURY, "2026-02-09", "2026-02-15"),
                             ("talent:marius-pop", "Smiley", GUITAR_JURY, "2026-02-09", "2026-02-15"), ("talent:mihai-tacoi", ":umbra", GUITAR_JURY, "2026-02-09", "2026-02-15")):
    contest = "drum contest 2026 (ed. I)" if src == DRUMS else "solo guitar contest 2026 (ed. II)"
    set_rel(R, t, "PARTICIPATED_IN", C, role="jury", properties=f"contest={contest};plays_with={band}", campaign_id=C, valid_from=vf, valid_to=vt,
            evidence_url=src, evidence_type="brand_site", confidence="CONFIRMED", notes=f"Jury member ({band}); judging window")
    upsert(TA, "talent_id", t, talent_type="musician", niche_topics=U, evidence_url=src, evidence_type="brand_site", confidence="CONFIRMED")
upsert(TA, "talent_id", "talent:sorin-tanase", stage_name="Sorin „Pupe” Tănase")
upsert(E, "entity_id", "talent:sorin-tanase", name="Sorin „Pupe” Tănase")

# ── Programme bands ──
for t, city, note in (("talent:zennyth", "Bucharest", "First BeatAgora band to release a professionally recorded single; students of Colegiul Național „Matei Basarab”"),
                      ("talent:flight", "Călărași", "BeatAgora band; played the 2026 Laureates Gala")):
    upsert(TA, "talent_id", t, talent_type="band", city=city, niche_topics=U)
set_rel(R, "talent:zennyth", "PARTICIPATED_IN", C, role="programme band", properties="deliverables=single 'Gary';gala performance", campaign_id=C,
        valid_from="2025-12-05", valid_to="2026-06-04", evidence_url=ZENNYTH, evidence_type="brand_site", confidence="CONFIRMED",
        notes="Single 'Gary' 5 Dec 2025, concert Club B52 6 Dec 2025; played the gala 4 Jun 2026")
set_rel(R, "talent:flight", "PARTICIPATED_IN", C, role="programme band", properties="deliverables=gala performance", campaign_id=C,
        valid_from="2026-06-04", valid_to="2026-06-04", evidence_url=GALA_RM, evidence_type="news", confidence="CONFIRMED")
for t in ("talent:zennyth", "talent:flight"):
    set_rel(R, t, "PERFORMED_AT", GALA_EV, role="performer", campaign_id=C, valid_from="2026-06-04", valid_to="2026-06-04", evidence_url=GALA_RM,
            evidence_type="news", confidence="CONFIRMED")
upsert(T["songs.csv"], "song_id", "song:zennyth-gary", release_date="2025-12-05", usage_in_campaign="programme output (first BeatAgora single)",
       evidence_url=ZENNYTH, evidence_type="brand_site", confidence="CONFIRMED")
set_rel(R, "talent:zennyth", "PERFORMS", "song:zennyth-gary", role="main", valid_from="2025-12-05", evidence_url=ZENNYTH, evidence_type="brand_site", confidence="CONFIRMED")

# ── Events ──
EV = T["events.csv"]
upsert(EV, "event_id", "event:concurs-tobe-2026", event_type="online_contest", start_date="2026-04-20", end_date="2026-05-26", organizer_id=SE, sponsor_ids=B,
       talent_ids="talent:andrei-ilie;talent:sorin-tanase;talent:bubu-cernea;talent:marcel-moldovan;talent:claudiu-purcarin",
       brand_integration="Free national drum contest, three age groups; registration 20 Apr–17 May, judging 18–24 May, results 26 May 2026", attendance="131 entrants",
       evidence_url=DRUMS, evidence_type="brand_site", confidence="CONFIRMED")
upsert(EV, "event_id", "event:concurs-chitara-2026", event_type="online_contest", start_date="2026-01-12", end_date="2026-02-17", organizer_id=SE, sponsor_ids=B,
       talent_ids="talent:cezar-popescu;talent:cristian-comaroni;talent:alex-zamfir;talent:marius-pop;talent:mihai-tacoi",
       brand_integration="Free national solo-guitar contest (2nd edition); judging 9–15 Feb, results 17 Feb 2026", attendance="72 entrants (75 announced at the jury reveal)",
       evidence_url=GUITAR, evidence_type="brand_site", confidence="CONFIRMED")
upsert(EV, "event_id", GALA_EV, name="BeatAgora 2026 Laureates Gala", event_type="gala", city="market:ro-bucharest", venue="ARCUB (Grand Hall)",
       start_date="2026-06-04", end_date="2026-06-04", organizer_id=SE, sponsor_ids=B, talent_ids="talent:zennyth;talent:flight",
       brand_integration="Trophies, diplomas and cash prizes for contest laureates; laureates played with a professional band", attendance=U, campaign_id=C,
       evidence_url=GALA_RM, evidence_type="news", confidence="CONFIRMED")
upsert(E, "entity_id", GALA_EV, name="BeatAgora 2026 Laureates Gala", entity_type="Event", evidence_url=GALA_RM, evidence_type="news", confidence="CONFIRMED")
upsert(E, "entity_id", "market:ro-bucharest", name="Bucharest", entity_type="Market")
set_rel(R, GALA_EV, "PART_OF_CAMPAIGN", C, campaign_id=C, valid_from="2026-06-04", valid_to="2026-06-04", evidence_url=GALA_RM, evidence_type="news", confidence="CONFIRMED")
for ev, vf, vt, src in (("event:concurs-tobe-2026", "2026-04-20", "2026-05-26", DRUMS), ("event:concurs-chitara-2026", "2026-01-12", "2026-02-17", GUITAR)):
    set_rel(R, ev, "PART_OF_CAMPAIGN", C, campaign_id=C, valid_from=vf, valid_to=vt, evidence_url=src, evidence_type="brand_site", confidence="CONFIRMED")

# ── People ──
P.rows = []
drop(R, lambda r: r["source_id"].startswith("person:"))
person("person:flavia-popa", "Flavia Popa", "Secretary General, BRD Groupe Société Générale", B, "BRD sponsor lead (pushed the programme's start)", ZOLI23, "talent_site")
for r in R.rows:
    if r["source_id"] == "person:flavia-popa" and r["relationship_type"] == "WORKS_AT":
        r.update(evidence_url=FLAVIA, evidence_type="news", valid_from=U)
person("person:roxana-pavel", "Roxana Pavel", "Consumer Senior Performance Trainer, Orange Romania", "brand:orange", "proposed the Fundația Orange grant", ORANGE, "brand_site")
person("person:dan-stanescu", "Dan Stănescu", "Creative Director, Glitch", "agency:glitch", "creative director (visual identity)", GLITCH, "agency_portfolio")
person("person:ana-maria-dudu", "Ana Maria Dudu", "Graphic Designer, Glitch", "agency:glitch", "graphic designer (visual identity)", GLITCH, "agency_portfolio")

# ── KPIs ──
T["kpis.csv"].rows = []
for name, v, unit, per, url, cls in (
        ("High schools in the programme", 25, "schools", "2026-11", HOME, "ACTUAL"), ("Students with access", "25000", "students (more than)", "2026-11", HOME, "ACTUAL"),
        ("Bands formed", 50, "bands (more than)", "2026-11", HOME, "ACTUAL"), ("Localities", 23, "localities", "2026-11", EURO, "ACTUAL"),
        ("Concerts", 60, "concerts (more than)", "2026-11", HOME, "ACTUAL"), ("High schools waiting to join", 200, "applications (schools, more than)", "2026-11", EURO, "ACTUAL"),
        ("Pilot schools 2023–2024", 5, "schools", "2023-2024 school year", PROG, "BASELINE"), ("Pilot bands 2023–2024", 12, "bands", "2023-2024 school year", PROG, "BASELINE"),
        ("Pilot music labs 2023–2024", 4, "labs", "2023-2024 school year", PROG, "BASELINE"), ("Pilot teachers 2023–2024", 10, "teachers", "2023-2024 school year", PROG, "BASELINE"),
        ("Bands formed (gala report)", 35, "bands", "2026-06", GALA_RM, "ACTUAL"), ("Cities (gala report)", 21, "cities", "2026-06", GALA_RM, "ACTUAL"),
        ("Drum contest entrants", 131, "entrants", "2026-04-20/2026-05-17", DRUMS, "ACTUAL"), ("Drum contest laureates", 21, "laureates", "2026-05-26", DRUMS, "ACTUAL"),
        ("Guitar contest entrants", 72, "entrants", "2026-01-12/2026-02-08", GUITAR, "ACTUAL"),
        ("High schools target", 50, "schools", "by 2029", CC, "TARGET")):
    kpi(name, v, unit, per, url, cls=cls)
for r in T["financials.csv"].rows:
    if r.get("confidence") == "ESTIMATED":
        r["notes"] = "Our estimate from the published prizes; not a reported figure"
for r in T["financials.csv"].rows:
    for h in T["financials.csv"].header:
        if "alexisme.ro" in (r.get(h) or ""):
            r[h] = DRUMS

# ── Content: third-party TV report ──
T["content.csv"].rows = []
set_youtube(T["content.csv"], C, TODAY, (("7j_NF249PY8", "2026-09-04", "144", U, U, B, "earned_media", U),))
for r in T["content.csv"].rows:
    r["evidence_type"] = "platform"
T["kpis.csv"].rows.append(new_row(T["kpis.csv"], kpi="YouTube views – 'BEATAGORA: Din băncile școlii pe scena rock' (Televiziunea Adolescenților)",
                                  value="144", unit="views", measurement_period=f"2026-09-04/{TODAY}", source_url=YT + "7j_NF249PY8",
                                  data_classification="ACTUAL", confidence="CONFIRMED"))

# ── Zoli Toth's brand history: Ecofrecvența is sponsored by Aqua Carpatica, not BRD ──
H.rows = [r for r in H.rows if r["talent_id"] != Z]
drop(R, lambda r: r["source_id"] == Z and r["relationship_type"] == "WORKED_WITH")
for bid, bname, cat, sub, ptype, cname, start, url, et, comp, ov in (
        (B, "BRD", "Finance", "bank", "programme partner", "BeatAgora (founding partner)", "2023-10", ZOLI23, "talent_site", "no", "yes"),
        ("brand:aqua-carpatica", "Aqua Carpatica", "Beverages", "mineral water", "sponsorship", "Ecofrecvența (RFI România radio show), sole sponsor", "2022", ECO, "talent_site", "no", "yes")):
    H.rows.append(new_row(H, talent_id=Z, brand_id=bid, brand_name=bname, brand_category=cat, brand_subcategory=sub, parent_group_id="group:societe-generale" if bid == B else U,
                          partnership_type=ptype, campaign_name=cname, start_date=start, end_date=U, is_competitor_of_campaign_brand=comp, overlaps_campaign_period=ov,
                          evidence_url=url, evidence_type=et, confidence="CONFIRMED"))
    set_rel(R, Z, "WORKED_WITH", bid, role=ptype, valid_from=start, evidence_url=url, evidence_type=et, confidence="CONFIRMED", notes=cname)
upsert(E, "entity_id", "brand:aqua-carpatica", name="Aqua Carpatica", entity_type="Brand", category="Beverages", evidence_url=ECO, evidence_type="talent_site", confidence="CONFIRMED")

# ── Competitors: other banks' music activations ──
for r in T["competitor_campaigns.csv"].rows:
    r["notes"] = f"Other bank, music-festival benefit (not education). {r.get('notes', '')}".strip()

# ── Awards ──
for aid, cat, res, lvl in (("award:mmb-2026-music-for-good-bronze", "Music for Good Award", "WIN", "Bronze"),
                           ("award:mmb-2026-emerging-talent-shortlist", "Best Support for Emerging Talent", "SHORTLIST", U)):
    upsert(T["awards.csv"], "award_id", aid, award_show="MMB Music x Brands Awards", category=cat, result=res, level=lvl, source_url=MMB)
    upsert(E, "entity_id", aid, name=f"MMB 2026 – {cat} ({lvl if res == 'WIN' else 'shortlist'})", entity_type="Award", evidence_url=MMB,
           evidence_type="award_credit", confidence="CONFIRMED")
    set_rel(R, C, "WON_AWARD", aid, properties=f"result={res.lower()}" + (f";level={lvl.lower()}" if lvl != U else ""), campaign_id=C,
            valid_from=GALA, valid_to=GALA, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")

# ── Timeline ──
set_timeline(T["timeline.csv"], (
    ("2023-10-15", "Programme launched", "Romania", f"{C};{B};{SE};{Z}", "Pilot in 5 schools (Râmnicu Vâlcea, Blaj, Toplița, Bucharest, Călărași); target 50 bands in 50 schools in 5 years", ZOLI23),
    ("2024", "Visual identity by Glitch", "Romania", f"agency:glitch;{C}", "Identity, guide, social series BeatStarters / BeatCommunity / BeatEdu", GLITCH),
    ("2025-12-05", "First programme single", "Bucharest", "talent:zennyth;song:zennyth-gary", "Zennyth releases 'Gary'; concert at Club B52 on 6 Dec", ZENNYTH),
    ("2026-01-12", "Solo guitar contest (ed. II) opens", "online", "event:concurs-chitara-2026", "72 entrants; results 17 Feb 2026", GUITAR),
    ("2026-04-20", "Drum contest (ed. I) opens", "online", "event:concurs-tobe-2026", "131 entrants, three age groups; results 26 May 2026", DRUMS),
    ("2026-06-04", "Laureates Gala", "ARCUB, Bucharest", f"{GALA_EV};talent:zennyth;talent:flight", "Prizes for contest laureates; Zennyth and Flight perform", GALA_RM),
    (GALA, "MMB Music x Brands Awards", "Bucharest", f"{C};award:mmb-2026-music-for-good-bronze;award:mmb-2026-emerging-talent-shortlist",
     "Bronze, Music for Good; shortlist, Best Support for Emerging Talent", MMB),
    ("2026-11-16", "Six new high schools equipped", "Romania", C, "Network reaches 25 high schools in 23 localities", CC),
))

# ── Gaps ──
T["gaps.csv"].rows = []
gap("BRD and RetuRO spend", C, "Q3", "No public budget; instruments are donated to schools after four years", "BRD / Asociația Star Education")
gap("Start of RetuRO and Orange support", C, "Q1", "Sources say 'main sponsor' and 'grant' without a start date", "beatagora.ro partners page")
gap("Ministry of Education role", C, "Q5", "Named as supporter / institutional partner; not modelled as an entity", "Ministerul Educației și Cercetării")

# ── Sources ──
T["sources.csv"].rows = []
set_sources(T["sources.csv"], C, TODAY, (
    ("MMB Winners 2026", MMB, "MMB", GALA, "award_credit", "Bronze, Music for Good; shortlist, Best Support for Emerging Talent; credit: BRD, Star Education Association", "CONFIRMED"),
    ("BeatAgora – 50 de trupe în 50 de licee", ZOLI23, "Zoli Toth", "2023-10-15", "talent_site", "Launch, pilot schools, Star Education as NGO, thanks to Flavia Popa (BRD)", "CONFIRMED"),
    ("BeatAgora (Zoli Toth)", ZOLI, "Zoli Toth", U, "talent_site", "Initiator Zoli Toth; founding partner BRD", "CONFIRMED"),
    ("BeatAgora home page", HOME, "Asociația Star Education", "2026", "brand_site", "25 schools, 25,000+ students, 50+ bands, 23 cities, 60+ concerts", "CONFIRMED"),
    ("BeatAgora programme page", PROG, "Asociația Star Education", U, "brand_site", "Pilot 2023–2024: 5 schools, 12 bands, 4 labs, 10 teachers", "CONFIRMED"),
    ("Programul BeatAgora s-a extins în 6 noi licee", CC, "Contacte Culturale", "2026-11-16", "news", "BRD founding partner, RetuRO main sponsor, Fundația Orange; target 50 schools by 2029", "CONFIRMED"),
    ("Zoli Toth la Euronews Feed", EURO, "Euronews România", "2026-11-16", "news", "25 schools in 23 localities; 200+ schools waiting", "CONFIRMED"),
    ("BeatAgora 2026 Gala recap", GALA_RM, "Rock Monsters Romania", "2026-06-08", "news", "Gala 4 Jun 2026 at ARCUB; Zennyth and Flight; 1 Minute Orchestra with RetuRO", "CONFIRMED"),
    ("Concursul Național de Tobe", DRUMS, "BeatAgora", "2026-05-26", "brand_site", "131 entrants, 21 laureates, jury", "CONFIRMED"),
    ("Concursul Național de Chitară Solo", GUITAR, "BeatAgora", "2026-03-18", "brand_site", "72 entrants, 5 laureates, jury, prizes", "CONFIRMED"),
    ("Fundația Orange – BeatAgora", ORANGE, "Fundația Orange", "2026-12-08", "brand_site", "Grant project proposed by Roxana Pavel (Orange Romania)", "CONFIRMED"),
    ("Glitch – BeatAgora", GLITCH, "Glitch", "2026-11-25", "agency_portfolio", "Visual identity 2024; credits Dan Stănescu, Ana Maria Dudu", "CONFIRMED"),
    ("Interviu cu Flavia Popa", FLAVIA, "Radio România Muzical", "2026-11-05", "news", "Flavia Popa, Secretary General BRD", "CONFIRMED"),
))
finish()
