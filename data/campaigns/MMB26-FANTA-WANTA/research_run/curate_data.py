"""Curate MMB26-FANTA-WANTA: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-12).

    python data/campaigns/MMB26-FANTA-WANTA/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, prune_orphans, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "MMB26-FANTA-WANTA"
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


C, MIRA, B = "campaign:wanta-fanta", "talent:mira", "brand:fanta"
VID, SONG = "OMS7RHOkiSA", "song:wanta-fanta-mira"
RULES = "https://www.coca-cola.com/content/dam/onexp/ro/ro/regulamente-25/fanta_local_artists.pdf"
A, Z = "2025-07-08", "2025-07-27"

# WANTA's "Wanta Fanta" is a Universal Music Spain release for the international platform, not the Romanian song.
forget("song:wanta-fanta-wanta", "song:omule-esti-muritor", "talent:wanta", "talent:vescan", "brand:mirinda")
drop(T["content.csv"], lambda r: VID not in r["content_url"])  # WANTA's track, an unrelated MIRA video and fan lyric TikToks
drop(T["kpis.csv"], lambda r: "yFo-yYGyJcA" in r["source_url"])
drop(R, lambda r: r["source_id"] == "brand:pepsi")
upsert(T["songs.csv"], "song_id", SONG, artist_ids_with_roles=f"{MIRA}=main", label_id=U, usage_in_campaign="campaign song")  # (C) & (P) MIRA
set_rel(R, SONG, "USED_IN", C, role="campaign song", evidence_url=YT + VID, evidence_type="talent_post", confidence="CONFIRMED")
set_period(T, C, A, Z)
set_rel(R, MIRA, "PARTICIPATED_IN", C, role="ambassador; performer", properties="deliverables=song;music video;limited-edition cans;Instagram giveaway", campaign_id=C,
        valid_from=A, valid_to=Z, evidence_url=YT + VID, evidence_type="talent_post", confidence="CONFIRMED", notes="'Sunt noul ambasador Fanta'")
for r in R.rows:
    if r["relationship_type"] == "CREDITED_ON" and r["source_id"] in ("agency:vml-romania", "agency:wpp-media", "agency:strategic-events-and-communication", "company:global-records"):
        r["notes"] = "MMB credit line" + ("; the contest rules name Geometry Global Romania, the former name of the local company" if "vml" in r["source_id"] else "")
    if r["relationship_type"] == "CREDITED_ON" and r["source_id"] == "agency:mediaposte-hit-mail":
        r.update(role="contest logistics", valid_from="2025-07-22", valid_to=Z)
    if r["relationship_type"] == "RUN_BY":
        r.update(valid_from="2025-07-22", notes="Organiser of the giveaway, per the official rules")
set_rel(R, MIRA, "REPRESENTED_BY", "agency:forward-agency", role="booking", properties="exclusive=unknown", valid_from="2023", evidence_url=YT + VID, evidence_type="talent_post",
        confidence="CONFIRMED", notes="Concert booking (booking@forward.ro); manager: Monica Munteanu per Wikipedia")
upsert(T["financials.csv"], "item", "Total Prize Fund (MIRA Giveaway)", classification="CONFIRMED", assumptions="25 Fanta kits × 354.9 RON, VAT included; stated in the rules")
T["competitor_campaigns.csv"].rows = [r for r in T["competitor_campaigns.csv"].rows if r["campaign_name"] == "Drumul Micilor"]
for r in H.rows:
    if r["brand_id"] == "brand:teilor":
        r["overlaps_campaign_period"] = "unknown"  # announced in 2023, no end date
AW = "award:mmb-2026-best-use-of-sound"
set_rel(R, C, "WON_AWARD", AW, properties="result=shortlist", campaign_id=C, valid_from=GALA, valid_to=GALA, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED", notes="Shortlist only")
set_timeline(T["timeline.csv"], (
    (A, "Song and video", "Romania", f"{C};{MIRA};{B};{SONG}", "MIRA announces she is the new Fanta ambassador", YT + VID),
    ("2025-07-22", "Giveaway starts", "Instagram", f"{C};{MIRA}", "On MIRA's Instagram page", RULES),
    (Z, "Giveaway ends", "Instagram", f"{C};{MIRA}", "25 Fanta kits", RULES),
    (GALA, "MMB Music x Brands Awards", "Bucharest", f"{C};{AW}", "Shortlist, Best Use of Sound & Music in a Brand Campaign", MMB)))
gap("End of MIRA's ambassadorship", MIRA, "Q2", "Only the announcement (July 2025) is public", "Coca-Cola / Global Records")
gap("2026 gaming promotion under the same name", C, "Q4", "A 'Wanta Fanta' gaming contest ran April-June 2026; no source links it to MIRA, so it is left out", "Coca-Cola România")
set_sources(T["sources.csv"], C, TODAY, (
    ("MMB Winners 2026", MMB, "MMB", GALA, "award_credit", "Shortlist; credit line", "CONFIRMED"),
    ("MIRA - Wanta Fanta", YT + VID, "YouTube", A, "talent_post", "Ambassador role, cans, rights, booking", "CONFIRMED"),
    ("Giveaway rules", RULES, "Coca-Cola", "2025-07", "official_rules", "Dates, organiser, agencies, prizes", "CONFIRMED")))
finish()
