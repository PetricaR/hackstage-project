"""Curate MMB26-BCR-18ANI: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-12).

    python data/campaigns/MMB26-BCR-18ANI/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, prune_orphans, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "MMB26-BCR-18ANI"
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


C, B, TC, CO = "campaign:18-ani-the-parents-anthem-sung-for-their-kids", "brand:bcr", "talent:tudor-chirila", "talent:cojo"
PRESS = "https://www.bcr.ro/ro/presa/informatii-de-presa/2025/12/17/tudor-chirila-si-cojo-lanseaza-generatii-un-dialog-tata-fiu-despre-frici-incredere-si-incercarea-de-a-si-repara-relatia"
SONG, MAIN, BCRV = "song:tudor-chirila-cojo-generatii", "wcLidRxvpvM", "umfb6jygav0"

# "18 ani: The Parents' Anthem" is the song "Generații", built on Vama Veche's "18 ani".
set_period(T, C, "2025-12-15", U)
AC = T["accounts.csv"]
for aid, owner, handle, cid in (("account:youtube:tudorchirilaonline", TC, "TudorChirilaOnline", "UCLojp5dpLMdf_SASmqlOuGg"), ("account:youtube:cojo10kyu", CO, "Cojo10KYU", "UC-0Ys8qP-lNPoLNbwswkeKg"),
                                ("account:youtube:bcr", B, "BCR", "UCdzZr7QHtsZxc9JBS-JXsDg")):
    upsert(AC, "account_id", aid, owner_id=owner, platform="youtube", handle=handle, platform_id=cid, url=f"https://www.youtube.com/channel/{cid}", evidence_url=YT + MAIN)
    set_rel(R, owner, "HAS_ACCOUNT", aid, evidence_url=YT + MAIN, evidence_type="music_platform", confidence="CONFIRMED")
set_youtube(T["content.csv"], C, TODAY, (
    (MAIN, "2025-12-15", 381023, "account:youtube:tudorchirilaonline", TC, B, "unknown", SONG),
    (BCRV, "2025-12-17", 49857, "account:youtube:bcr", B, B, "brand_owned", SONG)))
drop(T["content.csv"], lambda r: "y07d2kdVc0I" in r["content_url"])  # TV segment about the song
upsert(T["songs.csv"], "song_id", SONG, youtube_url=YT + MAIN, release_date="2025-12-15", plays_or_views="381023", evidence_url=YT + BCRV, evidence_type="brand_post", label_id=U,
       artist_ids_with_roles=f"{TC}=main;{CO}=main;{TC}=songwriter;{CO}=songwriter;unclear:vama-veche=composer;unclear:dan-opris=producer;person:gelu-ionescu=mix and master")
set_rel(R, SONG, "USED_IN", C, role="campaign song", campaign_id=C, valid_from="2025-12-15", evidence_url=PRESS, evidence_type="press_release", confidence="CONFIRMED")
for t_ in (TC, CO):
    set_rel(R, t_, "PERFORMS", SONG, role="main", valid_from="2025-12-15", evidence_url=YT + MAIN, evidence_type="music_platform", confidence="CONFIRMED")
    set_rel(R, t_, "PARTICIPATED_IN", C, role="performer; songwriter", properties="deliverables=song;music video", campaign_id=C, valid_from="2025-12-15", evidence_url=PRESS, evidence_type="press_release",
            confidence="CONFIRMED", notes="Sources do not use the word ambassador")
person("unclear:dan-opris", "Dan Opriș", "Music producer", U, "producer", YT + BCRV, "brand_post")
person("person:gelu-ionescu", "Gelu Ionescu", "Mix and master engineer", U, "mix and master", YT + BCRV, "brand_post")
set_rel(R, "person:nicoleta-deliu-pasol", "CREDITED_PERSON_ON", C, role="client_lead", campaign_id=C, valid_from="2025-12-15", evidence_url=PRESS, evidence_type="press_release", confidence="CONFIRMED")
upsert(E, "entity_id", "unclear:vama-veche", entity_type="Talent", subtype="band")
for r in R.rows:
    if r["relationship_type"] == "CREDITED_ON":
        r["notes"] = "MMB credit line"
    if r["source_id"] == CO and r["relationship_type"] == "SIGNED_TO":
        r.update(confidence="UNVERIFIED", notes="Source page not readable at re-check (403)")
set_rel(R, "unclear:ironic-distors", "CREDITED_PERSON_ON", C, role="music", campaign_id=C, valid_from="2025-12-15", evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED", notes="MMB credit line; role not specified")
upsert(E, "entity_id", "unclear:ironic-distors", name="iRonic Distors (Alin Sterian)", entity_type="Person", description="Music producer", evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
H.rows = [new_row(H, talent_id=t_, brand_id=B, brand_name="BCR", brand_category="Finance", brand_subcategory="bank", parent_group_id="group:erste-group", partnership_type="campaign", campaign_name="Generații",
                  start_date="2025-12-15", end_date=U, is_competitor_of_campaign_brand="no", overlaps_campaign_period="yes", evidence_url=PRESS, evidence_type="press_release", confidence="CONFIRMED") for t_ in (TC, CO)]

# ZBOR numbers describe BCR's youth-hub programme, not this song.
T["events.csv"].rows = []
forget("event:zbor-hubs")
T["kpis.csv"].rows = []
kpi("YouTube views – 'Generații' (Tudor Chirilă's channel)", 381023, "views", f"2025-12-15/{TODAY}", YT + MAIN)
kpi("YouTube views – 'Generații' (BCR channel)", 49857, "views", f"2025-12-17/{TODAY}", YT + BCRV)
AW = "award:mmb-2026-silver-sound-music"
set_rel(R, C, "WON_AWARD", AW, properties="result=win;level=silver", campaign_id=C, valid_from=GALA, valid_to=GALA, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
set_timeline(T["timeline.csv"], (
    ("2025-12-15", "Song and video", "Romania", f"{C};{SONG};{TC};{CO}", "'Generații' on Tudor Chirilă's channel", YT + MAIN),
    ("2025-12-17", "BCR announcement", "Romania", f"{C};{B}", "Press release and BCR video", PRESS),
    (GALA, "MMB Music x Brands Awards", "Bucharest", f"{C};{AW}", "Silver, Best Use of Sound & Music in a Brand Campaign", MMB)))
gap("Record label of 'Generații'", SONG, "Q8", "Universal Music is in the MMB credit line, but the videos name no label", "Universal Music România")
set_sources(T["sources.csv"], C, TODAY, (
    ("MMB Winners 2026", MMB, "MMB", GALA, "award_credit", "Silver; full credit line", "CONFIRMED"),
    ("BCR press release", PRESS, "BCR", "2025-12-17", "press_release", "Concept, link to '18 ani', ZBOR context", "CONFIRMED"),
    ("Generații – official video", YT + MAIN, "YouTube", "2025-12-15", "music_platform", "Credits, views", "CONFIRMED"),
    ("Generații – BCR video", YT + BCRV, "YouTube (BCR)", "2025-12-17", "brand_post", "Credits, views", "CONFIRMED")))
finish()
