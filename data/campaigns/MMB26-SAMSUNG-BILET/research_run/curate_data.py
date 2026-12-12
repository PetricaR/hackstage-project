"""Curate MMB26-SAMSUNG-BILET: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-12).

    python data/campaigns/MMB26-SAMSUNG-BILET/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "MMB26-SAMSUNG-BILET"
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


C, INNA, B = "campaign:bilet-doar-dus-a-christmas-song-for-everyone-far-from-home", "talent:inna", "brand:samsung"
SONG, OLD = "song:inna-bilet-doar-dus", "song:inna-bilet-doar-dus-christmas-version"
VIDEO, AUDIO = "WDLGIoisBsQ", "1nP1gDjXg_o"
TT = "https://www.tiktok.com/@inna/video/7447968140723522838"
ELLE = "https://www.elle.ro/advertorial/inna-noul-ambasador-samsung-863673"

# The campaign song is INNA's original (29 Nov 2024). The "Christmas Version" (Dec 2025) is a third-party upload by "DJ Santa".
forget(OLD, "person:dj-santa", "person:ioana-marzac-sigarteu", "agency:publicis-romania")
drop(T["content.csv"], lambda r: True)
set_youtube(T["content.csv"], C, TODAY, (
    (VIDEO, "2024-12-11", 3538490, "account:youtube:inna", INNA, B, "unknown", SONG),
    (AUDIO, "2024-11-28", 497496, U, INNA, B, "unknown", SONG)))
CT = T["content.csv"]
CT.rows.append(new_row(CT, content_id="content:tiktok:7447968140723522838", platform="tiktok", account_id="account:tiktok:inna", creator_id=INNA, content_url=TT,
                       publication_date="2024-12-13", format="tiktok_video", brand_id=B, campaign_id=C, promotion_type="paid", paid_label_visible="yes", song_id=SONG,
                       views="551900", likes="23800", comments="540", shares="1545", metrics_checked_at=TODAY, evidence_type="talent_post"))
T["songs.csv"].rows = [new_row(T["songs.csv"], song_id=SONG, title="Bilet doar dus", artist_ids_with_roles=f"{INNA}=main;{INNA}=songwriter;person:tudor-bastien=songwriter;person:razvan-dragan=songwriter;person:mario-dorian=producer",
                               label_id="company:global-records", release_date="2024-11-29", youtube_url=YT + VIDEO, spotify_url="https://open.spotify.com/track/0eT9x6eqtQzMqzBUYr3FDu",
                               usage_in_campaign="campaign song", plays_or_views="3538490", metrics_checked_at=TODAY, evidence_url=YT + AUDIO, evidence_type="music_platform", confidence="CONFIRMED")]
upsert(E, "entity_id", SONG, name="Bilet doar dus", entity_type="Song", description="INNA's Romanian-language song about being far from home", evidence_url=YT + AUDIO,
       evidence_type="music_platform", confidence="CONFIRMED")
set_rel(R, INNA, "PERFORMS", SONG, role="main", valid_from="2024-11-29", evidence_url=YT + AUDIO, evidence_type="music_platform", confidence="CONFIRMED")
set_rel(R, SONG, "USED_IN", C, role="campaign song", campaign_id=C, evidence_url=TT, evidence_type="talent_post", confidence="CONFIRMED", notes="INNA's post about the song: #ad @Samsung Romania")
set_rel(R, SONG, "RELEASED_BY", "company:global-records", valid_from="2024-11-29", evidence_url=YT + AUDIO, evidence_type="music_platform", confidence="CONFIRMED")
set_rel(R, INNA, "PARTICIPATED_IN", C, role="ambassador; performer; songwriter", properties="deliverables=song;music video;TikTok #ad", campaign_id=C, evidence_url=TT,
        evidence_type="talent_post", confidence="CONFIRMED")
set_rel(R, C, "FOR_BRAND", B, role="main_sponsor", campaign_id=C, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
set_period(T, C, "2024-11-29", "2024-12-31")
T["kpis.csv"].rows = []
kpi("YouTube views – official video", 3538490, "views", f"2024-12-11/{TODAY}", YT + VIDEO)
kpi("YouTube views – audio", 497496, "views", f"2024-11-28/{TODAY}", YT + AUDIO)
kpi("TikTok plays – INNA's #ad post", 551900, "plays", f"2024-12-13/{TODAY}", TT)
kpi("TikTok likes – INNA's #ad post", 23800, "likes", f"2024-12-13/{TODAY}", TT)

upsert(P, "person_id", "person:simona-panait", title="Director de Marketing, Samsung România & Bulgaria (2022)", campaign_role="client (ambassador programme)")
for r in R.rows:
    if r["source_id"] == "person:simona-panait":
        r.update(valid_from="2022", notes="Title from the 2022 ambassador announcement; role in this campaign not documented")
    if (r["source_id"], r["target_id"]) == (B, "agency:cheil-centrade"):
        r["notes"] = "General Samsung client relationship; not credited on this campaign"
drop(H, lambda r: r["brand_id"] == B)
for pt, name, a, b, url, et in (("ambassador", "Team Galaxy", "2022", U, ELLE, "trade_press"),
                                ("campaign", "Bilet doar dus", "2024-11-29", "2024-12-31", TT, "talent_post")):
    H.rows.append(new_row(H, talent_id=INNA, brand_id=B, brand_name="Samsung", brand_category="Consumer electronics", brand_subcategory="Mobile", partnership_type=pt,
                          campaign_name=name, start_date=a, end_date=b, is_competitor_of_campaign_brand="no", overlaps_campaign_period="yes", evidence_url=url, evidence_type=et, confidence="CONFIRMED"))
for r in H.rows:
    if r["brand_id"] == "brand:coca-cola":
        r.update(start_date=U, end_date=U, overlaps_campaign_period="unknown")  # the Effie page gives no year
    if r["brand_id"] == "brand:lidl":
        r.update(campaign_name="Plusul care contează (Lidl Plus 5 years)", start_date="2025-10-02", overlaps_campaign_period="no", confidence="CONFIRMED",
                 evidence_url="https://www.revistabiz.ro/chef-dumitrescu-inna-si-horia-tecau-sunt-in-cea-mai-recenta-campanie-lidl/")
for r in T["competitor_campaigns.csv"].rows:
    r["notes"] = "Runs two years after this campaign; price and perks, no music"
AW = "award:mmb-2026-bronze"
set_rel(R, C, "WON_AWARD", AW, properties="result=win;level=bronze", campaign_id=C, valid_from=GALA, valid_to=GALA, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
set_timeline(T["timeline.csv"], (
    ("2022", "INNA becomes a Samsung ambassador", "Romania", f"{INNA};{B}", "Team Galaxy announcement in Elle (Galaxy Z Flip4 generation)", ELLE),
    ("2024-11-29", "Song release", "Romania", f"{SONG};{INNA}", "'Bilet doar dus' (Global Records)", YT + AUDIO),
    ("2024-12-11", "Official video", "YouTube", f"{SONG};{INNA}", "Video on INNA's channel", YT + VIDEO),
    ("2024-12-13", "Paid post for Samsung", "TikTok", f"{C};{INNA};{B}", "#GalaxyAI #WithGalaxy #ad @Samsung Romania", TT),
    (GALA, "MMB Music x Brands Awards", "Bucharest", f"{C};{AW}", "Bronze, Best Brand Integration in Music Content", MMB)))
gap("Agency and Samsung team on this campaign", C, "Q5", "Only INNA, Samsung and Global Records are credited", "Samsung România / Global Records")
gap("Current status of the Samsung ambassadorship", INNA, "Q2", "Announced in 2022, active in Dec 2024; no end date found", "WBT")
set_sources(T["sources.csv"], C, TODAY, (
    ("MMB Winners 2026", MMB, "MMB", GALA, "award_credit", "Bronze; credit: INNA, Samsung, Global Records", "CONFIRMED"),
    ("INNA TikTok #ad @Samsung Romania", TT, "TikTok", "2024-12-13", "talent_post", "Links the song to Samsung", "CONFIRMED"),
    ("INNA - Bilet doar dus", YT + VIDEO, "YouTube", "2024-12-11", "music_platform", "Official video, views", "CONFIRMED"),
    ("Bilet doar dus (audio)", YT + AUDIO, "YouTube", "2024-11-28", "music_platform", "Label, writers, producer", "CONFIRMED"),
    ("INNA, noul ambasador Samsung", ELLE, "Elle", "2022", "trade_press", "Ambassador announcement", "CONFIRMED")))
drop(T["sources.csv"], lambda r: "G2ddGPgeABc" in r["url"])
finish()
