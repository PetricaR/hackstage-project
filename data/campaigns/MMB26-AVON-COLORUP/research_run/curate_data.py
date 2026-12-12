"""Curate MMB26-AVON-COLORUP: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-12).

    python data/campaigns/MMB26-AVON-COLORUP/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "MMB26-AVON-COLORUP"
TODAY = "2026-12-12"
GALA = "2026-11-10"
MMB = "https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/"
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
    save_tables(CAMPAIGN_DIR / "data", T)
    print(KEY, {n[:-4]: len(t.rows) for n, t in sorted(T.items())})


C, IR, B = "campaign:color-up-your-summer-look", "talent:irina-rimes", "brand:avon"
IQ = "https://www.iqads.ro/articol/69246/oxygen-semneaza-campania-avon-color-up-your-summer-look"
OXY = "https://oxygencomms.ro/project/color-up-your-summer-look-with-avon-irina-rimes/"
MIXX, MIXX2 = "https://www.mixxawards.ro/campanie/1174", "https://www.mixxawards.ro/campanie/1145"
MAIN, SHUF, BRAND = "KjdKQbZ8O3A", "ZvTNv7JjRm8", "5acF37srDCc"
SONG, FEST, ACC = "song:irina-rimes-dulce-amara", "festival:beach-please", "account:youtube:irinarimesofficial"

# Credited on the 2025 song "Easy" ("Culorile prind viață atunci când suntem împreună"), not on this campaign.
forget("person:claudia-neagoe", "person:silvia-dumitru", "person:anisoara-mina")
set_period(T, C, "2024-07-05", "2024-08-31")
set_youtube(T["content.csv"], C, TODAY, (
    (MAIN, "2024-07-12", 872137, ACC, IR, B, "paid", SONG),
    (SHUF, "2024-07-09", 74068, ACC, IR, B, "paid", SONG),
    (BRAND, "2024-07-12", 561968, U, B, B, "brand_owned", SONG)))
upsert(T["songs.csv"], "song_id", SONG, artist_ids_with_roles=f"{IR}=main;{IR}=songwriter;talent:alex-cotoi=songwriter;talent:alex-cotoi=producer",
       release_date="2024-07-05", youtube_url=YT + MAIN, plays_or_views="872137", metrics_checked_at=TODAY, evidence_url=YT + MAIN)
K = T["kpis.csv"]
K.rows = []
kpi("Video views, first 5 days", 587000, "views (over)", "first 5 days", IQ)
kpi("Plays on music platforms", 800000, "plays (over)", "until 2024-09-02", IQ)
kpi("YouTube views – official video", 872137, "views", f"2024-07-12/{TODAY}", YT + MAIN)
kpi("YouTube views – shuffled video", 74068, "views", f"2024-07-09/{TODAY}", YT + SHUF)
kpi("YouTube views – Avon channel film", 561968, "views", f"2024-07-12/{TODAY}", YT + BRAND)
kpi("Video views target (2023 summer campaign level)", 23000000, "views (more than)", "summer 2024", MIXX, cls="TARGET")
kpi("Share of voice before the campaign (2023, make-up)", 3.1, "percent", "summer 2023", MIXX, cls="BASELINE")
kpi("Share of voice target among make-up brands", 1, "rank", "summer 2024", MIXX2, cls="TARGET")

# Loops produced the video; the crew is freelance (handled in post-processing). Client people are not agency roles.
for r in P.rows:
    if r["organization_id"] == "company:avon-romania":
        r["campaign_role"] = "client_marketing"
        set_rel(R, r["person_id"], "CREDITED_PERSON_ON", C, role="client_marketing", campaign_id=C, valid_from="2024-07-05", valid_to="2024-08-31",
                evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED")
drop(R, lambda r: r["source_id"] == "person:bogdan-paun" and r["relationship_type"] == "WORKS_AT")
upsert(P, "person_id", "person:bogdan-paun", organization_id=U)

# Beach, Please!: sources confirm a brand activation, not a performance by Irina Rimes.
drop(R, lambda r: (r["source_id"], r["relationship_type"]) == (IR, "PERFORMED_AT"))
upsert(T["events.csv"], "event_id", FEST, start_date="2024-07", end_date="2024-07", sponsor_ids=B, talent_ids=U)
set_rel(R, B, "SPONSORS", FEST, role="brand activation", campaign_id=C, valid_from="2024-07", valid_to="2024-07", evidence_url=MIXX, evidence_type="award_credit",
        confidence="CONFIRMED", notes="Game act at the festival")
set_rel(R, "brand:maybelline", "COMPETES_WITH", B, evidence_url="internal:graph/data/wbt/kg_bq/kg_graph.json", evidence_type="other", confidence="CORROBORATED", notes="Same category (make-up)")
drop(R, lambda r: (r["source_id"], r["relationship_type"]) == (B, "COMPETES_WITH"))
for r in T["competitor_campaigns.csv"].rows:
    r.update(campaign_name="Festivalul de makeup Maybelline New York (Bebe Tei Brașov)", start_date="2024-06-28", end_date="2024-06-30", talent_ids=U,
             notes="In-store make-up event with a 20 lei discount; not linked to Beach, Please! in the source")

forget("talent:letitia-iorga")

# Olivia Addams is now on the Roton roster.
ROTON = "https://www.roton.ro/pages/olivia-addams"
upsert(E, "entity_id", "company:roton-music", name="Roton Music", entity_type="Company", subtype="record_label", country="Romania", website="https://www.roton.ro",
       evidence_url=ROTON, evidence_type="agency_portfolio", confidence="CONFIRMED")
set_rel(R, "talent:olivia-addams", "SIGNED_TO", "company:roton-music", valid_from="2026", evidence_url=ROTON, evidence_type="agency_portfolio", confidence="CONFIRMED",
        notes="Current roster page; she was a Global Records artist in 2024")
upsert(TA, "talent_id", "talent:olivia-addams", label_id="company:roton-music")
upsert(T["accounts.csv"], "account_id", "account:youtube:irina-deaconescu", followers=U, followers_observed_at=U, metric_source=U)
for r in H.rows:
    if r["brand_id"] == B and r["talent_id"] == IR and r["start_date"].startswith("2023"):
        r.update(evidence_url="https://www.clubantreprenor.ro/2023/03/01/irina-rimes-devine-ambasador-avon-si-prezinta-hydramatic-primul-ruj-mat-din-lume-cu-nucleu-hidratant/")
for r in R.rows:
    if r["relationship_type"] == "WON_AWARD" and "mmb" in r["target_id"]:
        r.update(valid_from=GALA, valid_to=GALA, evidence_url=MMB, notes="Shortlist only" if "sound" in r["target_id"] else "Silver")
    elif r["relationship_type"] == "WON_AWARD":
        r.update(valid_from="2024", valid_to="2024", evidence_type="agency_portfolio", notes="As listed by the agency")
upsert(T["awards.csv"], "award_id", "award:mmb-2026-best-use-of-sound", source_url=MMB)
set_timeline(T["timeline.csv"], (
    ("2024-07-05", "Song release", "Romania", f"{SONG};{IR}", "'Dulce amară' audio (Global Records)", YT + "UyIZVloP2m8"),
    ("2024-07-09", "Shuffled video", "YouTube", f"{C};{IR};{B}", "Puzzle version; the right order unlocks a 15% code on avon.ro", YT + SHUF),
    ("2024-07-12", "Contest ends, official video", "YouTube", f"{C};{IR};{B}", "Official video and the Avon channel film", YT + MAIN),
    ("2024-09-02", "Campaign case published", "Romania", f"{C};agency:oxygen", "Credits and first results on IQads", IQ),
    (GALA, "MMB Music x Brands Awards", "Bucharest", f"{C};award:mmb-2026-best-brand-integration", "Silver, Best Brand Integration in Music Content; shortlist, Best Use of Sound", MMB)))
gap("Miruna Bogdan or Miruna Simina", "talent:miruna-bogdan", "Q1", "MIXX says Miruna Bogdan, the press release says Miruna Simina", "Oxygen")
gap("The other 13 content creators", C, "Q1", "MIXX mentions 13 more creators without names", "Oxygen / Avon")
set_sources(T["sources.csv"], C, TODAY, (
    ("MMB Winners 2026", MMB, "MMB", GALA, "award_credit", "Silver; shortlist for sound; credit: Irina Rimes, Avon, Oxygen, Global Records", "CONFIRMED"),
    ("Oxygen semnează campania Avon", IQ, "IQads", "2024-09-02", "trade_press", "Full credits, mechanic, results", "CONFIRMED"),
    ("Oxygen case page", OXY, "Oxygen", "2024-12-01", "agency_portfolio", "Internetics 2024 (1 Gold, 2 Silver), Romanian PR Award XXII", "CONFIRMED"),
    ("MIXX case", MIXX, "IAB Romania", U, "award_credit", "Influencer squad, objectives, Beach Please", "CONFIRMED"),
    ("Official video", YT + MAIN, "YouTube", "2024-07-12", "music_platform", "Views", "CONFIRMED")))
finish()
