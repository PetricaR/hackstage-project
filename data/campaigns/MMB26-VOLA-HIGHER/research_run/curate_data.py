"""Curate MMB26-VOLA-HIGHER: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-12).

    python data/campaigns/MMB26-VOLA-HIGHER/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, prune_orphans, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "MMB26-VOLA-HIGHER"
TODAY = "2026-12-12"
GALA = "2026-11-10"
MMB = "https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/"
KISS = "https://www.kissfm.ro/articol/50593/cele-mai-de-succes-colaborari-dintre-muzica-si-branduri-au-fost-premiate-in-cadrul-primei-gale-mmb-music-x-brands-awards"
YT = "https://www.youtube.com/watch?v="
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


C, B, DB = "campaign:higher-standards", "brand:vola-ro", "talent:dimitris-bats"
DEM, RXM = "https://www.demduo.com/work/vola", "https://rxmcreative.com/projects/vola-higher-standards"
IQ, COMMA = "https://www.iqads.ro/creatie/40467/vola-higher-standards", "https://commawards.ro/castigatori-2026/"
MMBR = "https://www.masteringthemusicbusiness.ro/speaker/radu-osaciuc/"
VIDS = (("yz1RvHnenNY", "2025-06-25", 654147), ("pX3ghLXVKcM", "2025-09-02", 449470), ("aLHB-xe24hE", "2025-09-02", 350495))
SONG = "song:dimitris-bats-kitchen-arrangement"

# Radu Osaciuc is the band's singer and half of Demduo: one person, not a second talent.
forget("talent:radu-osaciuc", "brand:birra-moretti")
H.rows = []  # Birra Moretti: the cited page is about a Facebook group campaign, not the band
upsert(T["songs.csv"], "song_id", SONG, title="Dimitri's Bats song rearranged for kitchen utensils (title not published)", artist_ids_with_roles=f"{DB}=main;person:radu-osaciuc=arranger", label_id=U)
set_rel(R, SONG, "USED_IN", C, role="campaign performance", evidence_url=DEM, evidence_type="agency_portfolio", confidence="CONFIRMED")
set_rel(R, DB, "PERFORMS", SONG, role="main", evidence_url=DEM, evidence_type="agency_portfolio", confidence="CONFIRMED")
set_period(T, C, "2025-06-25", U)
person("person:radu-osaciuc", "Radu Osaciuc", "Singer, songwriter and producer of Dimitri's Bats; co-founder of Demduo", U, "arranger; jingles", DEM, "agency_portfolio")
set_rel(R, "person:radu-osaciuc", "WORKS_AT", "agency:demduo-agency", properties="title=Co-founder", evidence_url=DEM, evidence_type="agency_portfolio", confidence="CONFIRMED")
set_rel(R, DB, "PARTICIPATED_IN", C, role="performer", properties="deliverables=concert on pots and pans;video", campaign_id=C, valid_from="2025", evidence_url=DEM, evidence_type="agency_portfolio",
        confidence="CONFIRMED", notes="Exact date not published")
for r in R.rows:
    if r["source_id"] == DB and r["relationship_type"] in ("REPRESENTED_BY", "SIGNED_TO"):
        r.update(valid_from=U, confidence="UNVERIFIED", notes="Cited pages do not mention Overground; Demduo says Overground 'made the collab happen'")
    if r["source_id"] == "agency:demduo-agency" and r["relationship_type"] == "CREDITED_ON":
        r["notes"] = "Filmed and edited the pots-and-pans concert"
    if r["source_id"] == "unclear:overground-music" and r["relationship_type"] == "CREDITED_ON":
        r.update(evidence_url=MMB, evidence_type="award_credit", notes="MMB credit line; brought the band and Vola together")

# Content: the band's own videos are not campaign assets; Vola's films are.
T["content.csv"].rows = []
set_youtube(T["content.csv"], C, TODAY, [(v, d, n, "account:youtube:vola-ro", B, B, "brand_owned", U) for v, d, n in VIDS])
AC = T["accounts.csv"]
drop(AC, lambda r: r["account_id"] in ("account:spotify:dimitrisbats", "account:linktree:dimitrisbats"))
drop(R, lambda r: r["target_id"] in ("account:spotify:dimitrisbats", "account:linktree:dimitrisbats"))
AC.rows.append(new_row(AC, account_id="account:youtube:vola-ro", owner_id=B, platform="youtube", handle="Vola.ro", url="https://www.youtube.com/channel/UC-9potcUahY3qDGUtz_i1aQ",
                       platform_id="UC-9potcUahY3qDGUtz_i1aQ", metric_source="platform", evidence_url=YT + VIDS[0][0]))
set_rel(R, B, "HAS_ACCOUNT", "account:youtube:vola-ro", evidence_url=YT + VIDS[0][0], evidence_type="brand_post", confidence="CONFIRMED")
T["kpis.csv"].rows = []
kpi("Social media views", 28000000, "views", "campaign", RXM)
kpi("App downloads", 65000, "downloads (over)", "campaign", RXM)
kpi("In-app family bookings", 50, "percent (over)", "campaign", RXM)
for (v, d, n), t in zip(VIDS, ("hospital film (Check-in Automat)", "restaurant film, cut 1", "restaurant film, cut 2")):
    kpi(f"YouTube views – {t}", n, "views", f"{d}/{TODAY}", YT + v)
T["financials.csv"].rows = []  # the 10-30 EUR seat fee is what airlines charge, not campaign money
T["competitor_campaigns.csv"].rows = []  # eSky page not readable; no campaign identified

# Awards
CA = "award:comma-2026-bronze-influencer"
upsert(T["awards.csv"], "award_id", CA, category="Best Creative Communication Campaign", source_url=COMMA, credited_as_listed="Vola.ro; RXM Creative; Better & 2029 Productions")
upsert(E, "entity_id", CA, name="COMMA 2026 – Best Creative Communication Campaign (Bronze)", evidence_url=COMMA)
set_rel(R, C, "WON_AWARD", CA, properties="result=win;level=bronze", campaign_id=C, valid_from="2026", valid_to="2026", evidence_url=COMMA, evidence_type="award_credit", confidence="CONFIRMED")
for a in ("award:mmb-2026-sound-music-gold", "award:mmb-2026-emerging-talent-gold"):
    set_rel(R, C, "WON_AWARD", a, properties="result=win;level=gold", campaign_id=C, valid_from=GALA, valid_to=GALA, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
set_timeline(T["timeline.csv"], (
    ("2025-06-25", "First film", "Romania", f"{C};{B}", "'Nu e ok la spital, nu e ok nici când zbori'", YT + VIDS[0][0]),
    ("2025-08", "Free Seats for Families", "Romania;Bulgaria;Poland", f"{C};{B}", "Free adjacent seats in the GoVola and FRU apps", RXM),
    ("2025-09-02", "Restaurant films on YouTube", "Romania", f"{C};{B}", "'Nu e ok la restaurant, nu e ok nici când zbori'", YT + VIDS[1][0]),
    (GALA, "MMB Music x Brands Awards", "Bucharest", f"{C};award:mmb-2026-sound-music-gold;award:mmb-2026-emerging-talent-gold", "Two Golds", MMB)))
gap("Date and public link of the pots-and-pans concert", DB, "Q8", "Only Demduo's case page describes it", "Demduo / Overground Music")
set_sources(T["sources.csv"], C, TODAY, (
    ("MMB Winners 2026", MMB, "MMB", GALA, "award_credit", "Two Golds; credit: Dimitri's Bats, Vola.ro, Overground Music, Demduo", "CONFIRMED"),
    ("Vola × Dimitri's Bats", DEM, "Demduo", U, "agency_portfolio", "Concept, roles", "CONFIRMED"),
    ("Vola – Higher Standards", RXM, "RXM Creative", U, "agency_portfolio", "Platform, results", "CONFIRMED"),
    ("Vola – Higher Standards (credits)", IQ, "IQads", "2025", "trade_press", "Full credits", "CONFIRMED"),
    ("COMMA winners 2026", COMMA, "COMMA", "2026", "award_credit", "Bronze, Best Creative Communication Campaign", "CONFIRMED")))
finish()
