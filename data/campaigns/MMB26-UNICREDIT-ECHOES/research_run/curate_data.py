"""Curate MMB26-UNICREDIT-ECHOES: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-13).

    python data/campaigns/MMB26-UNICREDIT-ECHOES/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, prune_orphans, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "MMB26-UNICREDIT-ECHOES"
TODAY = "2026-12-13"
GALA = "2026-11-10"
MMB = "https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/"
postprocess(CAMPAIGN_DIR, KEY)
T = load_tables(CAMPAIGN_DIR / "data")
E, R, P, TA, H = (T[f"{n}.csv"] for n in ("entities", "relationships", "people", "talents", "talent_brand_history"))


def gap(text, eid, q, why, src):
    T["gaps.csv"].rows.append(new_row(T["gaps.csv"], gap=text, entity_id=eid, graph_question=q, why_it_matters=why, suggested_source=src))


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


C, B, QL, QLR, HR = ("campaign:echoes-a-drum-and-bass-writing-camp", "brand:unicredit-bank", "talent:quite-lucky", "company:quite-lucky-records",
                     "company:hospital-records")
YT = "https://www.youtube.com/watch?v="
QLE = "https://www.quitelucky.com/echoes"
BEATPORTAL = "https://www.beatportal.com/articles/1130812-hospital-records-and-quite-lucky-unite-for-echoes"
UKF_LABEL = "https://ukf.com/read/label-spotlight-quite-lucky/"
UKF_III = "https://ukf.com/read/applications-open-for-echoes-iii/"
DNBUK_III = "https://drumandbassuk.com/news/article/quite-lucky-echoes-iii-fully-funded-writing-camp"
APPLE_EP = "https://music.apple.com/us/album/hospital-x-quite-lucky-echoes-ep/1837158821"
LAUNCH = "https://datatransmission.co/news/quite-lucky-records-launch/"
DOC1, DOC2 = YT + "AMgVHA-aYWs", YT + "Fqk7JUJs9Gw"
LINE = "MMB credit line: Quite Lucky, Hospital Records, UniCredit Bank"
EV1, EV2, EV3 = "event:echoes-i-viscri", "event:echoes-ii-cobor", "event:echoes-iii-breb"

# ── Removed: BCR / George Circles and Electric Castle rows (another bank, not this campaign), a 2023 North Quarter documentary,
# an empty account row, and a UniCredit executive with no link to Echoes ──
forget("campaign:george-circles", "brand:bcr", "group:erste-group", "festival:electric-castle", "person:anca-ungureanu")
T["competitor_campaigns.csv"].rows = []
drop(T["accounts.csv"], lambda r: r["account_id"] in (U, ""))
drop(H, lambda r: True)
drop(R, lambda r: r["relationship_type"] == "WORKED_WITH" and r["target_id"] == B)

# ── Campaign, sponsor, organisers ──
upsert(E, "entity_id", C, description="Quite Lucky drum & bass writing camps in rural Romania, funded by UniCredit Bank ('Amplified by UniCredit Bank'): "
       "I Viscri (Oct 2024, Hospital Records guests, 6-track EP Oct 2025), II Cobor (documentary Jun 2026), III Breb (11–18 Sep 2026). MMB 2026 Bronze, Best Support for Emerging Talent",
       evidence_url=QLE, evidence_type="brand_site", confidence="CONFIRMED")
set_period(T, C, "2024-10", U)
set_rel(R, C, "FOR_BRAND", B, role="main_sponsor", campaign_id=C, valid_from="2024-10", evidence_url=BEATPORTAL, evidence_type="trade_press", confidence="CONFIRMED",
        notes=f"'[Sponsored by UniCredit Bank]'; documentary title card 'Amplified by UniCredit Bank'. {LINE}")
drop(R, lambda r: r["source_id"] == C and r["relationship_type"] == "RUN_BY")
set_rel(R, C, "RUN_BY", QL, role="organizer", campaign_id=C, valid_from="2024-10", evidence_url=QLE, evidence_type="brand_site", confidence="CONFIRMED",
        notes=f"Quite Lucky = drum & bass events brand of Overskin (Cluj, 2022); the graph ID is a talent node. {LINE}")
set_rel(R, HR, "CREDITED_ON", C, role="label (Chapter I EP, documentary)", campaign_id=C, valid_from="2024-10", valid_to="2025-10", evidence_url=BEATPORTAL,
        evidence_type="trade_press", confidence="CONFIRMED", notes=LINE)
set_rel(R, QLR, "CREDITED_ON", C, role="label (Chapters II–III)", campaign_id=C, valid_from="2026-06", evidence_url=QLE, evidence_type="brand_site", confidence="CONFIRMED",
        notes="Quite Lucky Records launched 19 Jun 2026 with the Chapter II documentary")
set_rel(R, "agency:overskin", "CREDITED_ON", C, role="creative agency (Chapter II documentary)", campaign_id=C, valid_from=U, valid_to="2026-06", evidence_url=DOC2,
        evidence_type="platform", confidence="CONFIRMED", notes="Credited in the Cobor documentary")
set_rel(R, "agency:creative-collaborations", "CREDITED_ON", C, role="cultural association (Chapter III)", campaign_id=C, valid_from="2026-09-11", valid_to="2026-09-18",
        evidence_url=QLE, evidence_type="brand_site", confidence="CONFIRMED", notes="'A project by the cultural association Creative Collaborations'")
for co, ev, vf, vt in (("company:alter-acoustic-studios", EV1, "2024-10", "2024-10"), ("company:casa-din-vale", EV3, "2026-09-11", "2026-09-18")):
    set_rel(R, co, "CREDITED_ON", C, role="venue", campaign_id=C, valid_from=vf, valid_to=vt, evidence_url=QLE, evidence_type="brand_site", confidence="CONFIRMED")

# ── Events ──
EVT = T["events.csv"]
for ev, name, city, venue, s, e, tal, src, note in (
        (EV1, "Echoes I: Viscri", "market:ro-viscri", "Alter Acoustic Studios", "2024-10", "2024-10",
         "talent:unglued;talent:flava-d;talent:degs;talent:hugh-hardie;talent:charlotte-x;talent:blocksberg;talent:sub-liminal;talent:azotix;talent:souldrip",
         BEATPORTAL, "One week; Romanian artists and Hospital Records guests; 6-track EP and documentary"),
        (EV2, "Echoes II: Cobor", "market:ro-cobor", "Gospodăria Cobor", U, U,
         "talent:azotix;talent:blocksberg;talent:bogdvn;talent:gabriella-bongo;talent:hoax;talent:hugh-hardie;talent:makoto;talent:mihaiul;talent:nelu;talent:pvc;talent:serbanesccu;talent:solah;talent:tian",
         DOC2, "Camp dates not published; documentary 11 Jun 2026"),
        (EV3, "Echoes III: Breb", "market:ro-breb", "Casa din Vale", "2026-09-11", "2026-09-18",
         "talent:hugh-hardie;talent:javeon;talent:t-man;talent:satl;talent:tian;talent:blocksberg;talent:azotix;talent:nelu;talent:bogdvn;talent:cosmo;talent:moxu;talent:mihaiul",
         DNBUK_III, "Eight days; one fully funded open-call place (accommodation, meals, transport) via Quite Lucky Records and UniCredit Bank")):
    upsert(EVT, "event_id", ev, name=name, event_type="writing_camp", city=city, venue=venue, start_date=s, end_date=e, organizer_id=QL, sponsor_ids=B, talent_ids=tal,
           brand_integration=note, attendance=U, campaign_id=C, evidence_url=src, evidence_type="trade_press" if src != DOC2 else "platform", confidence="CONFIRMED")
    upsert(E, "entity_id", ev, name=name, entity_type="Event", evidence_url=src, confidence="CONFIRMED")
    set_rel(R, B, "SPONSORS", ev, role="funding partner", campaign_id=C, valid_from=s, valid_to=e, evidence_url=src, evidence_type="trade_press", confidence="CONFIRMED")
    set_rel(R, ev, "PART_OF_CAMPAIGN", C, campaign_id=C, valid_from=s, valid_to=e, evidence_url=src, evidence_type="trade_press", confidence="CONFIRMED")
    for t in tal.split(";"):
        set_rel(R, t, "PARTICIPATED_IN", C, role=f"camp artist ({name.split(':')[0]})", properties="deliverables=writing camp", campaign_id=C, valid_from=s, valid_to=e,
                evidence_url=src if ev != EV3 else QLE, evidence_type="trade_press", confidence="CONFIRMED")
upsert(E, "entity_id", "market:ro-cobor", name="Cobor", entity_type="Market")
# One PARTICIPATED_IN per artist: keep the earliest chapter's row and list all chapters in properties
chapters = {}
for r in R.rows:
    if r["relationship_type"] == "PARTICIPATED_IN" and r["target_id"] == C and r["role"].startswith("camp artist"):
        chapters.setdefault(r["source_id"], []).append(r)
for t, rows in chapters.items():
    names = [x["role"][len("camp artist ("):-1] for x in rows]
    first = rows[0]
    first.update(role="camp artist", properties=f"chapters={';'.join(names)}", valid_to=rows[-1]["valid_to"])
    for x in rows[1:]:
        R.rows.remove(x)
for t, name in (("talent:gabriella-bongo", "Gabriella Bongo"), ("talent:hoax", "Hoax"), ("talent:makoto", "Makoto"), ("talent:pvc", "PVC"),
                ("talent:serbanesccu", "serbanesccu"), ("talent:solah", "SOLAH")):
    upsert(TA, "talent_id", t, stage_name=name, talent_type="artist", niche_topics="drum and bass", status="active", evidence_url=DOC2, evidence_type="platform", confidence="CONFIRMED")
    upsert(E, "entity_id", t, name=name, entity_type="Talent", evidence_url=DOC2, evidence_type="platform", confidence="CONFIRMED")
for t in ("talent:tian",):
    upsert(TA, "talent_id", t, country="market:sk")
# Countries in the raw table were guessed from the language; keep only those sourced (Hospital roster = UK).
for r in TA.rows:
    if r["talent_id"] in ("talent:javeon", "talent:t-man", "talent:satl", "talent:nelu", "talent:cosmo", "talent:moxu", "talent:mihaiul"):
        r.update(country=U, languages=U)

# ── Music: Chapter I EP (Hospital Records, 10 Oct 2025) and the Quite Lucky Records launch single ──
for s in ("song:no-more-excuses", "song:make-it-right", "song:cling", "song:night-drive", "song:second-guess", "song:the-fire-water"):
    upsert(T["songs.csv"], "song_id", s, usage_in_campaign="Echoes I EP track")
upsert(T["songs.csv"], "song_id", "song:hospital-x-quite-lucky-echoes-ep", usage_in_campaign="Echoes I EP (6 tracks)", release_date="2025-10-10",
       evidence_url=APPLE_EP, evidence_type="music_platform", confidence="CONFIRMED")
upsert(T["songs.csv"], "song_id", "song:feeling-quite-lucky", usage_in_campaign="Quite Lucky Records launch single, released with the Chapter II documentary",
       release_date="2026-06-19", evidence_url=LAUNCH, evidence_type="news", confidence="CONFIRMED")
for r in R.rows:
    if r["relationship_type"] == "RELEASED_BY" and r["source_id"] == "song:hospital-x-quite-lucky-echoes-ep":
        r.update(evidence_url=APPLE_EP, notes="℗ Hospital Records Limited")

# ── Content (read from the video pages) ──
T["content.csv"].rows = []
set_youtube(T["content.csv"], C, TODAY, (
    ("AMgVHA-aYWs", "2025-09-01", "5456", "account:youtube:hospital-records", HR, B, "sponsored", U),
    ("qQR8XqXOqew", "2025-10-06", "11118", "account:youtube:hospital-records", HR, B, "sponsored", "song:no-more-excuses"),
    ("ug_DvuLod00", "2025-10-08", "10562", "account:youtube:hospital-records", HR, B, "sponsored", "song:make-it-right"),
    ("Fqk7JUJs9Gw", "2026-06-11", "18996", "account:youtube:quite-lucky", QL, B, "sponsored", U),
    ("qC40TxEn6o4", "2026-08-28", "912", "account:youtube:quite-lucky", QL, U, "organic", "song:feeling-quite-lucky"),
))
for acc, owner, handle, pid in (("account:youtube:hospital-records", HR, "Hospital Records", "UCw49uOTAJjGUdoAeUcp7tOg"),
                                ("account:youtube:quite-lucky", QL, "Quite Lucky", "UCpH-uo_0vOXnA4A0wr-qd1A")):
    upsert(T["accounts.csv"], "account_id", acc, owner_id=owner, platform="youtube", handle=handle, url=f"https://www.youtube.com/channel/{pid}", platform_id=pid,
           metric_source="platform", evidence_url=DOC1 if owner == HR else DOC2)
    set_rel(R, owner, "HAS_ACCOUNT", acc, evidence_url=DOC1 if owner == HR else DOC2, evidence_type="platform", confidence="CONFIRMED")
T["kpis.csv"].rows = [r for r in T["kpis.csv"].rows if r["kpi"] == "Tracks Produced"]
for r in T["kpis.csv"].rows:
    r.update(kpi="Tracks on the Chapter I EP", measurement_period="2025-10-10", source_url=APPLE_EP)
for vid, title in (("AMgVHA-aYWs", "ECHOES documentary, Chapter I (Hospital Records)"), ("qQR8XqXOqew", "No More Excuses"), ("ug_DvuLod00", "Make It Right"),
                   ("Fqk7JUJs9Gw", "ECHOES by Quite Lucky, Chapter II"), ("qC40TxEn6o4", "Feeling Quite Lucky (Official Video)")):
    r = next(r for r in T["content.csv"].rows if vid in r["content_url"])
    T["kpis.csv"].rows.append(new_row(T["kpis.csv"], kpi=f"YouTube views – {title}", value=r["views"], unit="views", measurement_period=f"{r['publication_date']}/{TODAY}",
                                      source_url=YT + vid, data_classification="ACTUAL", confidence="CONFIRMED"))

# ── People (video credits) ──
P.rows = []
drop(R, lambda r: r["source_id"].startswith("person:"))
person("person:andrei-lupsa", "Andrei Lupșa", "Founder, Quite Lucky / Overskin; Echoes project lead", "agency:overskin", "project lead", DOC1, "platform")
set_rel(R, "person:andrei-lupsa", "WORKS_AT", "agency:overskin", properties="title=Founder", valid_from=U, evidence_url=UKF_LABEL, evidence_type="news", confidence="CONFIRMED")
for pid, name, title, src, emp, org in (
        ("person:dorin-marcu", "Dorin Marcu", "Director and editor (Chapter I documentary)", DOC1, False, U),
        ("person:dorel-gnatiuc", "Dorel Gnatiuc", "Camera (Chapter I documentary)", DOC1, False, U),
        ("person:gabriel-chelcea", "Gabriel Chelcea", "Camera (Chapter I documentary)", DOC1, False, U),
        ("person:doru-boanca", "Doru Boanca", "Art director", DOC1, False, U),
        ("person:andy-daniluc", "Andy Daniluc", "Creative director", DOC1, False, U),
        ("person:calin-florea", "Călin Florea", "Music & production", DOC1, False, U),
        ("person:sabina-state", "Sabina State", "Partnerships", DOC1, False, U),
        ("person:tilo-hall", "Tilo Hall", "Head of Publishing, Hospital Records", DOC1, True, HR),
        ("person:tj-campbell", "TJ Campbell", "A&R, Hospital Records", DOC1, True, HR),
        ("person:dan-silvan", "Dan Silvan", "Director (Chapter II documentary)", DOC2, False, U)):
    person(pid, name, title, org, title.split(" (")[0].split(",")[0].lower(), src, "platform", employed=emp)

# ── Award ──
AW = "award:mmb-2026-bronze-emerging-talent"
upsert(T["awards.csv"], "award_id", AW, category="Best Support for Emerging Talent", result="WIN", level="Bronze", source_url=MMB,
       credited_entity_ids=f"{QL};{HR};{B}", credited_as_listed="Quite Lucky, Hospital Records, Uniredit Bank (sic)")
upsert(E, "entity_id", AW, name="MMB 2026 – Best Support for Emerging Talent (Bronze)", entity_type="Award", evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
set_rel(R, C, "WON_AWARD", AW, properties="result=win;level=bronze", campaign_id=C, valid_from=GALA, valid_to=GALA, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
for r in E.rows:  # the MMB list misspells the bank; never keep the typo as an alias
    if r["entity_id"] == B and "Uniredit" in (r.get("aliases") or ""):
        r["aliases"] = ";".join(a for a in r["aliases"].split(";") if "Uniredit" not in a) or U

# ── Timeline ──
set_timeline(T["timeline.csv"], (
    ("2024-10", "Echoes I: Viscri", "Viscri", f"{C};{EV1};company:alter-acoustic-studios", "One-week camp with Hospital Records guests", QLE),
    ("2025-09-01", "Chapter I documentary", "YouTube", f"{C};{HR}", "Published on the Hospital Records channel", DOC1),
    ("2025-10-10", "Echoes EP", "online", f"song:hospital-x-quite-lucky-echoes-ep;{HR}", "Six tracks; singles 6 and 8 Oct", APPLE_EP),
    ("2026-06-11", "Chapter II documentary (Cobor)", "YouTube", f"{C};{EV2};{QL}", "Published on the Quite Lucky channel", DOC2),
    ("2026-06-19", "Quite Lucky Records launched", "Cluj-Napoca", f"{QLR};song:feeling-quite-lucky", "Debut single by Blocksberg & Azotix", LAUNCH),
    ("2026-08-26", "Echoes III open call", "online", f"{C};{EV3}", "One fully funded place; applications until 31 Aug", UKF_III),
    ("2026-09-11", "Echoes III: Breb", "Breb", f"{C};{EV3};company:casa-din-vale", "11–18 Sep 2026", DNBUK_III),
    (GALA, "MMB Music x Brands Awards", "Bucharest", f"{C};{AW}", "Bronze, Best Support for Emerging Talent", MMB),
))
T["gaps.csv"].rows = []
gap("Dates of Echoes II (Cobor)", EV2, "Q1", "Only the documentary date (11 Jun 2026) is public", "Quite Lucky")
gap("UniCredit's spend", C, "Q3", "No public figure", "UniCredit Bank Romania")
gap("Quite Lucky as an entity", QL, "Q5", "The graph keeps Quite Lucky as a talent node; it is an events brand / label of Overskin", "graph maintainers")

T["sources.csv"].rows = []
set_sources(T["sources.csv"], C, TODAY, (
    ("MMB Winners 2026", MMB, "MMB", GALA, "award_credit", "Bronze, Best Support for Emerging Talent; credit: Quite Lucky, Hospital Records, UniCredit Bank", "CONFIRMED"),
    ("Echoes (Quite Lucky)", QLE, "Quite Lucky", "2026", "brand_site", "Chapters I Viscri, II Cobor, III Breb; artists per chapter", "CONFIRMED"),
    ("Hospital Records and Quite Lucky unite for Echoes", BEATPORTAL, "Beatportal", "2025-10", "trade_press", "Sponsored by UniCredit Bank; EP artists", "CONFIRMED"),
    ("ECHOES documentary, Chapter I", DOC1, "YouTube (Hospital Records)", "2025-09-01", "platform", "Crew credits; 'Amplified by UniCredit Bank'", "CONFIRMED"),
    ("ECHOES by Quite Lucky, Chapter II", DOC2, "YouTube (Quite Lucky)", "2026-06-11", "platform", "Cobor participants; Overskin; director Dan Silvan; thanks UniCredit", "CONFIRMED"),
    ("Hospital x Quite Lucky: Echoes – EP", APPLE_EP, "Apple Music", "2025-10-10", "music_platform", "Six tracks, ℗ Hospital Records", "CONFIRMED"),
    ("Quite Lucky Echoes III fully funded writing camp", DNBUK_III, "drumandbassuk", "2026-08-28", "trade_press", "Breb, 11–18 Sep 2026; funded by Quite Lucky Records and UniCredit Bank", "CONFIRMED"),
    ("Applications open for Echoes III", UKF_III, "UKF", "2026-08-26", "trade_press", "Echoes III dates", "CONFIRMED"),
    ("Label spotlight: Quite Lucky", UKF_LABEL, "UKF", U, "trade_press", "Quite Lucky = drum & bass wing of Overskin, founded by Andrei Lupșa, 2022", "CONFIRMED"),
    ("Quite Lucky Records launch", LAUNCH, "Data Transmission", "2026-06", "news", "Label launch 19 Jun 2026", "CONFIRMED"),
))
upsert(E, "entity_id", "market:sk", name="Slovakia", entity_type="Market")
finish()
