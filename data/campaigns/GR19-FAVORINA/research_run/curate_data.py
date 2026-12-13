"""Curate GR19-FAVORINA: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-13).

    python data/campaigns/GR19-FAVORINA/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, prune_orphans, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "GR19-FAVORINA"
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


C, B, LIDL, D, O, AC = ("campaign:de-azi-paaaana-de-craciun-favorina-christmas", "brand:favorina", "company:lidl-discount-srl", "talent:delia", "talent:oana-matache",
                        "talent:alex-cotoi")
IQ = "https://www.iqads.ro/articol/48690/global-records-si-lidl-campanie-de-craciun-pentru-brandul-de-dulciuri-favorina"
SMARK = next((r["url"] for r in T["sources.csv"].rows if "smark.ro/articol/48656" in (r.get("url") or "")), U)
VIDEO = "https://www.youtube.com/watch?v=ov3Y6lA5AWw"
SONG = "song:delia-de-azi-paaaana-de-craciun"
START = "2019-10-21"

# ── Removed: the consumer promotion and agency credits read from an unreadable Scribd copy, a 2023 Carrefour video, booking
# marketplaces listed as Delia's management, an unopened annual-report PDF (Teilor), and a like count not on the checked page ──
forget("company:mediapost-hit-mail", "agency:gasca-production", "agency:bnmusic")
drop(R, lambda r: r["source_id"] == "agency:mullen" and r["relationship_type"] == "CREDITED_ON")
drop(T["competitor_campaigns.csv"], lambda r: r.get("brand_id") == "brand:carrefour")
drop(R, lambda r: r["relationship_type"] == "COMPETES_WITH" and r["target_id"] == "brand:carrefour")
drop(H, lambda r: r["brand_id"] == "brand:teilor")
drop(R, lambda r: r["relationship_type"] == "WORKED_WITH" and r["target_id"] == "brand:teilor")
drop(T["kpis.csv"], lambda r: r["kpi"] == "Likes")
upsert(TA, "talent_id", D, management_agency_id=U, booking_contact=U)
for r in R.rows:
    if r["relationship_type"] == "CLIENT_OF" and r["source_id"] == LIDL:
        r.update(valid_from=U, valid_to=U, notes="General client relationship, not a credit on this campaign")

# ── Campaign ──
upsert(E, "entity_id", C, description="Lidl's Christmas campaign for its seasonal sweets brand Favorina, made with Global Records: the original carol "
       "'De azi pâââână de Crăciun' sung by Delia and her sister Oana; Favorina room at Casa Lidl, Sibiu Christmas Fair (15 Nov – 15 Dec 2019)",
       evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED")
set_period(T, C, START, "2019-12")
set_rel(R, C, "FOR_BRAND", B, role="main_sponsor", campaign_id=C, valid_from=START, valid_to="2019-12", evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED",
        notes="Favorina is sold only until Christmas")
set_rel(R, C, "RUN_BY", LIDL, role="advertiser", campaign_id=C, valid_from=START, valid_to="2019-12", evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED")
set_rel(R, "company:global-records", "CREDITED_ON", C, role="music / artists", campaign_id=C, valid_from=START, valid_to="2019-12", evidence_url=IQ,
        evidence_type="trade_press", confidence="CONFIRMED", notes="'realizată în colaborare cu Global Records'")
drop(R, lambda r: r["source_id"] == "agency:golin-ketchum" and r["relationship_type"] == "CREDITED_ON")
set_rel(R, "agency:golin-ketchum", "CREDITED_ON", C, role="pr (Casa Lidl)", campaign_id=C, valid_from="2019-11-15", valid_to="2019-12-15", evidence_url=SMARK,
        evidence_type="trade_press", confidence="CONFIRMED", notes="Issued the Casa Lidl Sibiu press release (SMARK Update, 15 Nov 2019)")
for t, role, props in ((D, "face of campaign; singer; composer; lyricist", "deliverables=carol;music video"),
                       (O, "singer", "deliverables=carol;music video"),
                       (AC, "composer; lyricist; producer", "deliverables=music")):
    set_rel(R, t, "PARTICIPATED_IN", C, role=role, properties=props, campaign_id=C, valid_from=START, valid_to="2019-12", evidence_url=IQ, evidence_type="trade_press",
            confidence="CONFIRMED")
upsert(T["songs.csv"], "song_id", SONG, artist_ids_with_roles=f"{D}=main;{O}=main;{AC}=composer;person:radu-tiberiu-nantu=lyricist", release_date=START, youtube_url=VIDEO,
       usage_in_campaign="campaign carol", evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED")
for r in R.rows:
    if r["target_id"] == SONG and r["relationship_type"] == "PERFORMS":
        r["role"] = {D: "main; composer; lyricist", O: "main", AC: "composer; lyricist"}.get(r["source_id"], r["role"])
set_rel(R, "person:radu-tiberiu-nantu", "CREDITED_PERSON_ON", C, role="lyricist", campaign_id=C, evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED",
        notes="Lyrics by Delia, Radu Tiberiu Nantu and Alex Cotoi")
upsert(P, "person_id", "person:radu-tiberiu-nantu", title="Lyricist", campaign_role="lyricist", evidence_url=IQ, evidence_type="trade_press")
for r in P.rows:
    if r["person_id"] == "person:cristina-hanganu":
        r["campaign_role"] = U  # Lidl communication director at the time; not credited on the campaign
for r in R.rows:
    if r["source_id"] == "person:cristina-hanganu" and r["relationship_type"] == "WORKS_AT":
        r["notes"] = "Joined Lidl in Sept 2016 (Business Review); not credited on this campaign"

# ── Event ──
upsert(T["events.csv"], "event_id", "event:casa-lidl-sibiu-2019", organizer_id=LIDL, start_date="2019-11-15", end_date="2019-12-15", venue="Casa Lidl, Piața Mică 10",
       brand_integration="Favorina room: puppet theatre and improv shows, creative workshops, tastings (weekends)", evidence_url=SMARK, evidence_type="trade_press")

# ── Competitors ──
for r in T["competitor_campaigns.csv"].rows:
    if r.get("brand_id") == "brand:milka":
        r.update(start_date="2018-11", end_date="2018-12", notes="Milka Christmas 2018 (article of 10 Dec 2018), the season before")

# ── Timeline ──
set_timeline(T["timeline.csv"], (
    (START, "Carol and video released", "YouTube", f"{C};{LIDL};{D};{O};{SONG}", "'Favorina • De azi paaaaana de Craciun' on the Lidl Romania channel", VIDEO),
    ("2019-11-15", "Casa Lidl Sibiu opens as Favorina", "Sibiu", f"event:casa-lidl-sibiu-2019;{B}", "Weekends until 15 Dec, Sibiu Christmas Fair", SMARK),
    ("2019-12-15", "Casa Lidl Sibiu closes", "Sibiu", "event:casa-lidl-sibiu-2019", "End of the Favorina space", SMARK),
))
T["gaps.csv"].rows = [r for r in T["gaps.csv"].rows if "scribd" not in (r.get("suggested_source") or "")]
gap("Consumer promotion", C, "Q4", "A 'Câștigă premii surprinzătoare' promotion was only seen in an unreadable Scribd copy", "Lidl rules archive")
gap("Creative agency", C, "Q5", "No readable source names the creative agency of the video", "Lidl / Global Records")
T["sources.csv"].rows = []
set_sources(T["sources.csv"], C, TODAY, (
    ("Global Records și Lidl – campanie de Crăciun pentru Favorina", IQ, "IQads", "2019-10", "trade_press", "Delia and Oana; music Delia & Alex Cotoi; lyrics Delia, Radu Tiberiu Nantu, Alex Cotoi", "CONFIRMED"),
    ("Favorina • De azi paaaaana de Craciun", VIDEO, "YouTube (Lidl Romania)", START, "platform", "Official video", "CONFIRMED"),
    ("Casa Lidl Sibiu – Favorina", SMARK, "SMARK", "2019-11", "trade_press", "15 Nov – 15 Dec, Piața Mică 10", "CONFIRMED"),
))
finish()
