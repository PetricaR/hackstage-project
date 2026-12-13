"""Curate MMB26-BCR-LATENT: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-13).

    python data/campaigns/MMB26-BCR-LATENT/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, prune_orphans, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "MMB26-BCR-LATENT"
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


C, B, CO, ID, Z = "campaign:latent-giving-a-generation-its-own-voice", "brand:bcr", "talent:cojo", "unclear:ironic-distors", "unclear:zbor"
IQ = "https://www.iqads.ro/articol/73845/cojo-lanseaza-melodia-latent-un-manifest-muzical-pentru-tinerii-care-viseaza-cu-ochii-deschisi-o-colaborare-cu-producatorul-si-regizorul-ironic-distors-si-alaturi-de-comunitatea-zbor-romania"
IQ = next((r["url"] for r in T["sources.csv"].rows if "iqads.ro/articol/73845" in (r.get("url") or "")), IQ)
YT = "https://www.youtube.com/watch?v="
VIDEO, AUDIO = YT + "Om0YrEof8iA", YT + "6_30XMjJ_Yc"
LINE = "MMB credit line"
START = "2025-11-10"

# ── Removed ──
# The Golden Drum credits and the 8M EUR / 14 hubs / 212k figures belong to the ZBOR platform campaign, not to the song "Latent".
# George / Kaufland "ERUPT launch" came from a crazyradio author archive page with no such content; the "Instrumental" (audiomack,
# 2026-10-15) could not be confirmed; competitor rows were generic bank promotions; the Expirat concert is the album, not this campaign.
golden = [r["person_id"] for r in P.rows if "goldendrum" in (r.get("evidence_url") or "")]
forget(*golden, "song:cojo-latent-instrumental", "brand:george", "brand:kaufland-romania", "group:schwarz-group", "agency:wavemaker", "campaign:generatii")
T["kpis.csv"].rows = []
T["financials.csv"].rows = []
T["competitor_campaigns.csv"].rows = []
drop(R, lambda r: r["relationship_type"] == "COMPETES_WITH")
drop(R, lambda r: r["relationship_type"] == "RUN_BY")
drop(H, lambda r: r["brand_id"] != B)

# ── Campaign and credits (MMB line: Cojo, BCR, GRF+, Universal Music, iRonic Distors, ZBOR, DIGITAS, COHN & JANSEN) ──
upsert(E, "entity_id", C, description="Cojo × iRonic Distors song and video 'Latent' (10 Nov 2025), released with Universal Music Romania as a companion to "
       "BCR's ZBOR youth platform, for which Cojo is ambassador; preceded by Cojo meetings with ZBOR communities in nine cities. MMB 2026 Silver, Music for Good",
       evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED")
set_period(T, C, START, U)
set_rel(R, C, "FOR_BRAND", B, role="main_sponsor", campaign_id=C, valid_from=START, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED",
        notes=f"{LINE}; ZBOR is 'supported by BCR' (IQads)")
set_rel(R, Z, "CREDITED_ON", C, role="brand platform (ZBOR by BCR)", campaign_id=C, valid_from=START, evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED", notes=LINE)
for a, role in (("unclear:grf", "pr"), ("agency:cohn-and-jansen", "creative"), ("agency:digitas", "digital"), ("company:universal-music", "label / release")):
    set_rel(R, a, "CREDITED_ON", C, role=role, campaign_id=C, valid_from=START, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED",
            notes=LINE + ("" if a == "company:universal-music" else "; role inferred from the company profile"))
set_rel(R, CO, "PARTICIPATED_IN", C, role="artist; lyricist; ZBOR ambassador", properties="deliverables=song;music video;ZBOR community meetings in 9 cities",
        campaign_id=C, valid_from="2025", valid_to=U, evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED", notes=LINE)
set_rel(R, ID, "PARTICIPATED_IN", C, role="producer; composer; video director", properties="deliverables=music;video direction", campaign_id=C,
        valid_from=START, valid_to=U, evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED", notes=LINE)
set_rel(R, CO, "WORKED_WITH", B, role="ambassador (ZBOR)", campaign_id=C, valid_from="2025", valid_to=U, evidence_url=IQ, evidence_type="trade_press",
        confidence="CONFIRMED", notes="Ambassador of ZBOR România; start date not published")
H.rows = [new_row(H, talent_id=CO, brand_id=B, brand_name="BCR", brand_category="Finance", brand_subcategory="bank", parent_group_id="group:erste-group",
                  partnership_type="ambassador", campaign_name="ZBOR România (ambassador); 'Latent'", start_date="2025", end_date=U,
                  is_competitor_of_campaign_brand="no", overlaps_campaign_period="yes", evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED")]

# ── Song and video ──
upsert(T["songs.csv"], "song_id", "song:cojo-latent", artist_ids_with_roles=f"{CO}=main;{ID}=producer", label_id="company:universal-music",
       release_date="2025-11-09", youtube_url=VIDEO, usage_in_campaign="campaign song", evidence_url=VIDEO, evidence_type="platform", confidence="CONFIRMED")
for s, typ, o, role, note in ((CO, "PERFORMS", "song:cojo-latent", "main; lyricist", "Lyrics by Cojo"),
                              (ID, "PERFORMS", "song:cojo-latent", "producer; composer", "Music and video direction"),
                              ("song:cojo-latent", "RELEASED_BY", "company:universal-music", U, "℗ Universal Music Romania & Raspaparakis Studios"),
                              ("song:cojo-latent", "RELEASED_BY", "company:raspaparakis-studios", U, "Label founded by Cojo and iRonic Distors"),
                              ("song:cojo-latent", "USED_IN", C, "campaign song", U)):
    set_rel(R, s, typ, o, role=role, valid_from="2025-11-09", evidence_url=IQ if typ == "PERFORMS" else VIDEO, evidence_type="trade_press" if typ == "PERFORMS" else "platform",
            confidence="CONFIRMED", notes=note)
drop(R, lambda r: r["source_id"].startswith("content:") or r["target_id"].startswith("content:"))
T["content.csv"].rows = []
set_youtube(T["content.csv"], C, TODAY, (
    ("Om0YrEof8iA", START, "257199", "account:youtube:cojo10kyu", CO, B, "talent_post", "song:cojo-latent"),
    ("6_30XMjJ_Yc", "2025-11-09", "53552", "account:youtube:cojo10kyu", CO, B, "talent_post", "song:cojo-latent"),
))
for vid, title, d in (("Om0YrEof8iA", "COJO, IRONIC DISTORS - LATENT (OFFICIAL VIDEO)", START), ("6_30XMjJ_Yc", "Latent (audio)", "2025-11-09")):
    r = next(r for r in T["content.csv"].rows if vid in r["content_url"])
    T["kpis.csv"].rows.append(new_row(T["kpis.csv"], kpi=f"YouTube views – {title}", value=r["views"], unit="views", measurement_period=f"{d}/{TODAY}",
                                      source_url=YT + vid, data_classification="ACTUAL", confidence="CONFIRMED"))

# ── ZBOR meetings before the release (9 cities, dates not published) ──
CITIES = ("brasov", "iasi", "vaslui", "constanta", "timisoara", "targu-jiu", "cluj-napoca", "baia-mare", "ploiesti")
upsert(T["events.csv"], "event_id", "event:cojo-zbor-tour", name="Cojo × ZBOR community meetings", event_type="community_meetings", city=";".join(f"market:ro-{c}" for c in CITIES),
       venue="ZBOR hubs", start_date=U, end_date="2025-11", organizer_id=Z, sponsor_ids=B, talent_ids=CO,
       brand_integration="Meetings with ZBOR communities in Brașov, Iași, Vaslui, Constanța, Timișoara, Târgu Jiu, Cluj, Baia Mare and Ploiești before the release",
       attendance=U, campaign_id=C, evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED")
set_rel(R, CO, "PERFORMED_AT", "event:cojo-zbor-tour", role="ambassador / speaker", campaign_id=C, valid_from=U, valid_to="2025-11", evidence_url=IQ,
        evidence_type="trade_press", confidence="CONFIRMED", notes="Dates not published; before the 10 Nov 2025 release")

upsert(E, "entity_id", "event:cojo-zbor-tour", name="Cojo × ZBOR community meetings", evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED")
for r in R.rows:  # the cited umusic page is 403; the release line on the video page confirms Universal Music Romania, not a 2020 start
    if (r["source_id"], r["relationship_type"], r["target_id"]) == (CO, "SIGNED_TO", "company:universal-music"):
        r.update(valid_from=U, evidence_url=VIDEO, evidence_type="platform", notes="℗ Universal Music Romania & Raspaparakis Studios on 'Latent'; contract dates unknown")

# ── People: song and video credits ──
P.rows = []
drop(R, lambda r: r["source_id"].startswith("person:"))
person("person:mihnea-parauan", "Mihnea Părăuan", "Mix & master engineer", U, "mix & master", IQ, "trade_press", employed=False)
for pid, name, title in (("person:alex-burlac", "Alex Burlac", "Executive producer"), ("person:marius-besu", "Marius Beșu", "Director of photography"),
                         ("person:alexandra-putineanu", "Alexandra Putineanu", "Production designer"), ("person:alina-anghel", "Alina Anghel", "Costume designer")):
    person(pid, name, title, U, title.lower(), VIDEO, "platform", employed=False)

# ── Awards ──
AW = "award:mmb-2026-music-for-good-silver"
upsert(T["awards.csv"], "award_id", AW, category="Music for Good Award", result="WIN", level="Silver", source_url=MMB,
       credited_as_listed="Cojo, BCR, GRF+, Universal Music, iRonic Distors, ZBOR, DIGITAS, COHN & JANSEN")
upsert(E, "entity_id", AW, name="MMB 2026 – Music for Good Award (Silver)", entity_type="Award", evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
set_rel(R, C, "WON_AWARD", AW, properties="result=win;level=silver", campaign_id=C, valid_from=GALA, valid_to=GALA, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")

# ── Timeline ──
set_timeline(T["timeline.csv"], (
    ("2025-11-09", "Audio released on YouTube", "online", f"{CO};{ID};song:cojo-latent", "'Latent' audio on the Cojo10KYU channel", AUDIO),
    (START, "Official video released", "online", f"{C};{CO};{ID};{B}", "COJO, IRONIC DISTORS - LATENT (OFFICIAL VIDEO); filmed over three days in Bucharest, crew of 50", VIDEO),
    ("2025-11-12", "Press release", "Romania", f"{C};{Z}", "IQads: song as a companion to ZBOR România; Cojo is ZBOR ambassador", IQ),
    (GALA, "MMB Music x Brands Awards", "Bucharest", f"{C};{AW}", "Silver, Music for Good", MMB),
))

# ── Gaps ──
T["gaps.csv"].rows = []
gap("Dates of the ZBOR city meetings", "event:cojo-zbor-tour", "Q1", "Nine cities named, no dates", "ZBOR app / BCR")
gap("Agency roles", C, "Q5", "GRF+, Digitas and Cohn & Jansen are in the MMB credit line without roles", "BCR / agencies")
gap("Start of Cojo's ZBOR ambassadorship", CO, "Q2", "Only 'ambassador' in Nov 2025; no start date or contract length", "BCR press office")

# ── Sources ──
T["sources.csv"].rows = []
set_sources(T["sources.csv"], C, TODAY, (
    ("MMB Winners 2026", MMB, "MMB", GALA, "award_credit", "Silver, Music for Good; credit: Cojo, BCR, GRF+, Universal Music, iRonic Distors, ZBOR, DIGITAS, COHN & JANSEN", "CONFIRMED"),
    ("COJO lansează melodia 'Latent'", IQ, "IQads", "2025-11-12", "trade_press", "ZBOR ambassador; 9 city meetings; lyrics Cojo, music and direction iRonic Distors, mix Mihnea Părăuan", "CONFIRMED"),
    ("COJO, IRONIC DISTORS - LATENT (OFFICIAL VIDEO)", VIDEO, "YouTube (Cojo10KYU)", START, "platform", "Video page: date, views, ℗ Universal Music Romania & Raspaparakis Studios, crew", "CONFIRMED"),
    ("Latent (audio)", AUDIO, "YouTube (Cojo10KYU)", "2025-11-09", "platform", "Audio upload", "CONFIRMED"),
))
finish()
