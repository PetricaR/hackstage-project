"""Curate GR20-LIDL-3INIMI: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-13).

    python data/campaigns/GR20-LIDL-3INIMI/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, prune_orphans, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "GR20-LIDL-3INIMI"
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


def person(pid, name, title, org, role, url, et, employed=True):
    """Person row + entity + credit on the campaign (+ WORKS_AT for employees)."""
    upsert(P, "person_id", pid, name=name, title=title, organization_id=org, campaign_role=role, evidence_url=url, evidence_type=et, confidence="CONFIRMED")
    upsert(E, "entity_id", pid, name=name, entity_type="Person", description=title, campaign_role=role, evidence_url=url, evidence_type=et, confidence="CONFIRMED")
    set_rel(R, pid, "CREDITED_PERSON_ON", C, role=role, campaign_id=C, evidence_url=url, evidence_type=et, confidence="CONFIRMED")
    if employed and org != U:
        set_rel(R, pid, "WORKS_AT", org, properties=f"title={title}", evidence_url=url, evidence_type=et, confidence="CONFIRMED")


def rename(old, new):
    """Replace an entity ID everywhere: whole cells and items of ;-separated ID lists (with or without '=role')."""
    for t in T.values():
        for r in t.rows:
            for h in t.header:
                v = r.get(h) or ""
                if v == old:
                    r[h] = new
                elif old in v and ";" in v or v.startswith(old + "="):
                    parts = []
                    for x in v.split(";"):
                        k, eq, rest = x.partition("=")
                        parts.append((new if k.strip() == old else k) + (eq + rest if eq else ""))
                    r[h] = ";".join(parts)


def finish():
    prune_orphans(T, C)
    save_tables(CAMPAIGN_DIR / "data", T)
    print(KEY, {n[:-4]: len(t.rows) for n, t in sorted(T.items())})


C, B, IR, CD, GR = "campaign:in-familie-facem-mereu-loc-lidl-song-3-inimi", "brand:lidl", "talent:irina-rimes", "talent:carlas-dreams", "company:global-records"
IQ = next((r["url"] for r in T["sources.csv"].rows if "iqads.ro/articol/51030" in (r.get("url") or "")),
          "https://www.iqads.ro/articol/51030/dubla-premiera-in-noua-campanie-de-imagine-lidl-duetul-intre-carla-s-dreams")
CREDITS = "https://www.iqads.ro/creatie/37459/lidl-in-familie-facem-mereu-loc"
BIZ = "https://www.revistabiz.ro/lidl-foloseste-in-premiera-tehnologia-3d-pentru-o-campanie-de-brand/"
GRPR = "https://www.iqads.ro/articol/50075/global-records-anunta-prima-colaborare-dintre-irina-rimes-si-carla-s-dreams"
GRPR = next((r["url"] for r in T["sources.csv"].rows if "iqads.ro/articol/50075" in (r.get("url") or "")), GRPR)
TOP = "https://www.iqads.ro/articol/53936/cele-mai-populare-reclame-pe-youtube-in-romania-in-2020"
INT = "https://www.iqads.ro/articol/52429/internetics-2020-winners-and-nominees"
SPOT = "https://www.youtube.com/watch?v=E9Aosu9H4vc"
TOPIC = "https://www.youtube.com/watch?v=zEv6bx9S4bQ"
SONG = "song:irina-rimes-carlas-dreams-3-inimi"
START = "2020-06-19"

# ── Removed: the 2021 Dino Parc contest (Pufarici reused a year later), a PR credit with no source, a play count from a search page,
# a Superbet row whose page did not load ──
forget("event:clubul-lui-pufarici-rasnov")
drop(R, lambda r: r["source_id"] == "agency:golin-ketchum" and r["relationship_type"] == "CREDITED_ON")
drop(T["kpis.csv"], lambda r: "music.youtube.com/search" in (r.get("source_url") or ""))
drop(H, lambda r: r["brand_id"] == "brand:superbet")
drop(R, lambda r: r["relationship_type"] == "WORKED_WITH" and r["target_id"] == "brand:superbet")

# ── Campaign and credits ──
upsert(E, "entity_id", C, description="Lidl Romania image campaign 'În familie, facem mereu loc' (19 Jun 2020) by Mullen: manifesto spot with '3 inimi', written by "
       "Irina Rimes and Carla's Dreams for it (their first duet), and Lidl's first 3D character, Pufarici, also in the music video and in Instagram AR filters",
       evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED")
set_period(T, C, START, "2020-07-19")
set_rel(R, C, "FOR_BRAND", B, role="main_sponsor", campaign_id=C, valid_from=START, evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED")
for a, role, src, vf, note in (("agency:mullen", "creative", CREDITS, START, "MullenLowe Romania; full credit list on IQads"),
                               ("agency:wavemaker", "media", TOP, START, "Media agency in the YouTube Ads Leaderboard 2020"),
                               ("agency:one-night-gallery", "AR filters", BIZ, "2020-06-29", "Instagram filters with Pufarici"),
                               (GR, "music / artists", GRPR, "2020-04-03", "Song and music video"),
                               ("agency:ngm-creative", "music video production", GRPR, "2020-04-03", "'filmat de NGM Production'; the video also features Pufarici"),
                               ("company:loops-production", "music video production", GRPR, "2020-04-03", "With NGM Production")):
    drop(R, lambda r: r["source_id"] == a and r["relationship_type"] == "CREDITED_ON")
    set_rel(R, a, "CREDITED_ON", C, role=role, campaign_id=C, valid_from=vf, evidence_url=src, evidence_type="trade_press", confidence="CONFIRMED", notes=note)
for t in (IR, CD):
    set_rel(R, t, "PARTICIPATED_IN", C, role="soundtrack artist; songwriter", properties="deliverables=song '3 inimi';music video", campaign_id=C,
            valid_from="2020-04-03", evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED", notes="Song written for the spot")
for r in R.rows:
    if r["source_id"] == CD and r["relationship_type"] == "SIGNED_TO":
        r.update(evidence_url=TOPIC, evidence_type="platform", confidence="CONFIRMED", notes="℗ Global Records on '3 Inimi'")
upsert(T["songs.csv"], "song_id", SONG, release_date="2020-04-04", usage_in_campaign="soundtrack of the manifesto spot (written for it)", evidence_url=GRPR,
       evidence_type="trade_press", confidence="CONFIRMED")
# people: Lidl and Mullen from the IQads credit list; the video crew and producers from the Global Records release
for r in R.rows:
    if r["relationship_type"] == "CREDITED_PERSON_ON" and r["source_id"] in ("person:bogdan-paun", "person:alex-muresan"):
        r.update(role="music video " + ("director" if r["source_id"] == "person:bogdan-paun" else "DOP"), evidence_url=GRPR, evidence_type="trade_press")
    elif r["relationship_type"] == "CREDITED_PERSON_ON" and r["source_id"] in ("person:marcel-botezan", "person:sebastian-barac"):
        r.update(role="music producer", evidence_url=TOPIC, evidence_type="platform")
    elif r["relationship_type"] == "CREDITED_PERSON_ON":
        r.update(evidence_url=CREDITS, evidence_type="trade_press")
for r in P.rows:
    if r["person_id"] == "person:bogdan-paun":
        r["organization_id"] = "agency:ngm-creative"
    if r["person_id"] in ("person:marcel-botezan", "person:sebastian-barac"):
        r["organization_id"] = U  # credited as producers; employment at the label is not stated

# ── Content ──
for r in T["content.csv"].rows:
    if "zEv6bx9S4bQ" in r["content_url"]:
        r.update(account_id=U, promotion_type="organic", format="youtube_audio")  # auto-generated 'Topic' upload, not the official video
for r in T["kpis.csv"].rows:
    if r["kpi"] == "YouTube views – 3 Inimi":
        r["kpi"] = "YouTube views – 3 Inimi (Topic audio upload)"
    if r["kpi"].startswith("Song Views"):
        r.update(kpi="Views of the official '3 inimi' video (Sept 2020)", measurement_period="2020-04/2020-09", confidence="CORROBORATED")
    if r["kpi"].startswith("YouTube Ads Leaderboard"):
        r.update(kpi="YouTube Ads Leaderboard Romania 2020 – rank", source_url=TOP)

# ── Award ──
AW = "award:internetics-2020-youtube-peoples-choice"
upsert(T["awards.csv"], "award_id", AW, result="WIN", level="Special prize", source_url=INT)
set_rel(R, C, "WON_AWARD", AW, properties="result=win;level=special prize", campaign_id=C, valid_from="2020-11", valid_to="2020-11", evidence_url=INT,
        evidence_type="award_credit", confidence="CONFIRMED", notes="YouTube Ads Leaderboard People's Choice – Lidl România / MullenLowe")

# ── Timeline ──
set_timeline(T["timeline.csv"], (
    ("2020-04-03", "'3 inimi' released", "online", f"{SONG};{IR};{CD};{GR}", "Video by NGM Production (Bogdan Păun) and Loops Production", GRPR),
    (START, "Campaign launch", "Romania", f"{C};{B};agency:mullen", "Manifesto spot with Pufarici, the first 3D character in a Lidl brand campaign", IQ),
    ("2020-06-29", "Pufarici AR filters", "Instagram", f"{C};agency:one-night-gallery", "Photos with the filter until 19 July", BIZ),
    ("2020-07-19", "AR filter period ends", "Instagram", C, "End of the photo period with the filter", BIZ),
    ("2020-11", "Internetics 2020", "online", f"{C};{AW}", "YouTube Ads Leaderboard People's Choice", INT),
))
T["sources.csv"].rows = []
set_sources(T["sources.csv"], C, TODAY, (
    ("Dublă premieră în noua campanie de imagine Lidl", IQ, "IQads", START, "trade_press", "Mullen; '3 inimi' written for the spot; Pufarici 3D", "CONFIRMED"),
    ("Lidl – În familie, facem mereu loc (credits)", CREDITS, "IQads", "2020", "trade_press", "Lidl and MullenLowe teams", "CONFIRMED"),
    ("Lidl folosește, în premieră, tehnologia 3D", BIZ, "Revista Biz", START, "trade_press", "AR filters by One Night Gallery, 29 Jun – 19 Jul", "CONFIRMED"),
    ("Global Records anunță prima colaborare Irina Rimes – Carla's Dreams", GRPR, "IQads", "2020-04-03", "trade_press", "Video by NGM Production and Loops Production", "CONFIRMED"),
    ("Cele mai populare reclame pe YouTube în România în 2020", TOP, "IQads", "2021", "trade_press", "No. 6; creative Mullen, media Wavemaker", "CONFIRMED"),
    ("Internetics 2020 winners", INT, "IQads", "2020-11", "award_credit", "YouTube Ads Leaderboard People's Choice", "CONFIRMED"),
    ("In familie facem mereu loc • Meriti sa fii surprins", SPOT, "YouTube (Lidl Romania)", "2020-06-18", "platform", "Spot", "CONFIRMED"),
))
finish()
