"""Curate MMB26-POLIZU: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-12).

    python data/campaigns/MMB26-POLIZU/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "MMB26-POLIZU"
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
    save_tables(CAMPAIGN_DIR / "data", T)
    print(KEY, {n[:-4]: len(t.rows) for n, t in sorted(T.items())})


C, B, SONG = "campaign:cantec-de-leagan-pentru-polizu", "brand:salvati-copiii-romania", "song:sa-fim-supereroi"
IQ = "https://www.iqads.ro/creatie/39984/salvati-copiii-cantec-de-leagan-pentru-polizu"
GSC = "https://www.galasocietatiicivile.ro/participants_project.php?id=195&section_id=20&year=2025"
KISS24 = "https://www.kissfm.ro/articol/32343/artistii-tai-preferati-dau-voce-campaniei-salvati-copiii-cantec-de-leagan-pentru-polizu-cu-piesa-sa-fim-supereroi"
PROTV = next((r["source_url"] for r in T["timeline.csv"].rows if "stirileprotv.ro" in r["source_url"]), "https://stirileprotv.ro")
CLIP, SPOT, CLIP2, SHORT = "DjpPMvwcv3U", "9MQP8ZhLtm4", "iUNonklJpqY", "WnJPFIzHyyc"
GRA, SCA = "account:youtube:globalrecords", "account:youtube:salvaticopiii"

set_period(T, C, "2024-07", "2025-04")
for acc, owner, cid in ((GRA, "company:global-records", "UCXH2R1015c-YCZ2PO-0kanQ"), (SCA, B, "UCAKhGMIPxSoCag93izGn4Mw")):
    upsert(T["accounts.csv"], "account_id", acc, owner_id=owner, platform_id=cid, url=f"https://www.youtube.com/channel/{cid}")
set_youtube(T["content.csv"], C, TODAY, (
    (CLIP, "2024-08-30", 144875, GRA, "company:global-records", B, "brand_owned", SONG),
    (SPOT, "2024-08-28", 32878, SCA, B, B, "brand_owned", SONG),
    (CLIP2, "2024-10-04", 6420, SCA, B, B, "brand_owned", SONG),
    (SHORT, "2024-08-31", 9083, GRA, "company:global-records", B, "brand_owned", SONG)))
upsert(T["songs.csv"], "song_id", SONG, youtube_url=YT + CLIP, label_id="company:global-records", release_date="2024-08-30", plays_or_views="144875", metrics_checked_at=TODAY,
       evidence_url=YT + CLIP, confidence="CONFIRMED")

# Money: the Lidl gift of 3.2M lei went to 15 neonatal wards, not to this campaign.
F = T["financials.csv"]
drop(F, lambda r: "lidl" in r["item"].lower())
F.rows.append(new_row(F, item="Total investment in the Polizu works", value="3600000", currency="EUR", classification="CONFIRMED", applies_to_id=C,
                      assumptions="'Over 3.6M euro'; includes sources beyond the fundraising", source_url=PROTV))
T["kpis.csv"].rows = []
kpi("Funds raised (target reached)", 3000000, "EUR", "2024-07/2025", GSC)
kpi("Individual SMS donors", 2468, "people", "2024-07/2025", GSC)
kpi("Online and digital OOH impressions", 1600000, "impressions (over)", "push period", GSC)
kpi("People reached online and digital OOH", 1000000, "people (over)", "push period", GSC)
kpi("Organic social reach", 300000, "people (over)", "push period", GSC)
kpi("TV channels airing the spot", 24, "channels", "2024-08/2024-10", GSC)
kpi("YouTube views – song video", 144875, "views", f"2024-08-30/{TODAY}", YT + CLIP)
kpi("YouTube views – campaign spot", 32878, "views", f"2024-08-28/{TODAY}", YT + SPOT)
for cid in ("company:lidl-romania", "company:omv-petrom"):
    upsert(E, "entity_id", cid, campaign_role="corporate_donor", evidence_url=PROTV, evidence_type="news", confidence="CONFIRMED")
    set_rel(R, cid, "SPONSORS", C, role="corporate_donor", campaign_id=C, valid_from="2024-07", valid_to="2025-04", evidence_url=PROTV, evidence_type="news", confidence="CONFIRMED",
            notes="Thanked by Salvați Copiii among the project partners; amount not public")

# Credits (IQads list and YouTube description)
set_rel(R, "company:loops-production", "CREDITED_ON", C, role="production", campaign_id=C, valid_from="2024-07", evidence_url=YT + SPOT, evidence_type="brand_post", confidence="CONFIRMED",
        notes="'Produsă de Diud și Loops Production'")
upsert(E, "entity_id", "company:loops-production", name="Loops Production", entity_type="Company", subtype="production", country="Romania", campaign_role="production",
       evidence_url=YT + SPOT, evidence_type="brand_post", confidence="CONFIRMED")
set_rel(R, "agency:the-drop", "IN_GROUP", "company:global-records", role="division", evidence_url=KISS24, evidence_type="news", confidence="CONFIRMED", notes="Special-projects division of Global Records")
for pid, name, title in (("alex-cotofana", "Alex Cotofana", "Marketing and Promotion Manager"), ("andreea-ionescu", "Andreea Ionescu", "Product Marketing Executive"),
                         ("alina-balan", "Alina Balan", "PR Manager"), ("andra-vasile", "Andra Vasile", "Sync Manager and A&R Administrator"),
                         ("ana-gabriela-sachelarie", "Ana Gabriela Sachelarie", "Licensing Manager & Senior Legal Advisor"),
                         ("denisa-boulescu", "Denisa Boulescu", "Head of Project Management"), ("iustina-duta", "Iustina Duta", "Project Manager")):
    person(f"person:{pid}", name, title, "company:global-records", "music", IQ, "trade_press")
for r in list(P.rows):
    if not any(x["source_id"] == r["person_id"] and x["relationship_type"] == "CREDITED_PERSON_ON" for x in R.rows):
        set_rel(R, r["person_id"], "CREDITED_PERSON_ON", C, role=r["campaign_role"], campaign_id=C, valid_from="2024-07", evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED")
set_rel(R, "talent:omid-ghannadi", "PARTICIPATED_IN", C, role="client_team", campaign_id=C, valid_from="2024-07", evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED",
        notes="Listed in the client team; 'ambassador' is not stated")
for r in E.rows:
    if r["entity_id"] == "talent:omid-ghannadi":
        r["campaign_role"] = "client_team"

# Talents
for r in R.rows:
    if (r["source_id"], r["relationship_type"]) == ("talent:dayana", "SIGNED_TO"):
        r["valid_from"] = U
ROTON = "https://www.roton.ro/pages/olivia-addams"
upsert(E, "entity_id", "company:roton-music", name="Roton Music", entity_type="Company", subtype="record_label", country="Romania", evidence_url=ROTON, evidence_type="agency_portfolio", confidence="CONFIRMED")
set_rel(R, "talent:olivia-addams", "SIGNED_TO", "company:roton-music", valid_from="2026", evidence_url=ROTON, evidence_type="agency_portfolio", confidence="CONFIRMED",
        notes="Current roster page; Global Records artist at the time of the campaign")
upsert(TA, "talent_id", "talent:olivia-addams", label_id="company:roton-music")
for tid, b, start, conf in (("talent:alina-eremia", "brand:pepsi", "2024", "CONFIRMED"), ("talent:theo-rose", "brand:honor", "2026-06-12", "CONFIRMED"),
                            ("talent:theo-rose", "brand:trendyol", "2025-10-29", "CONFIRMED"), ("talent:florian-rus", "brand:hope-and-homes", "2024-04-01", "UNVERIFIED")):
    for r in H.rows:
        if (r["talent_id"], r["brand_id"]) == (tid, b):
            r.update(start_date=start, confidence=conf)
    for r in R.rows:
        if (r["source_id"], r["relationship_type"], r["target_id"]) == (tid, "WORKED_WITH", b):
            r.update(valid_from=start, confidence=conf)
set_period(T, C, "2024-07", "2025-04")

# Awards: the civil-society gala page proves an entry, not a shortlist.
GA = "award:gala-societatii-civile-2025"
upsert(T["awards.csv"], "award_id", GA, result="ENTRY", level=U)
set_rel(R, C, "WON_AWARD", GA, properties="result=entry", campaign_id=C, valid_from="2025", valid_to="2025", evidence_url=GSC, evidence_type="award_credit", confidence="UNVERIFIED",
        notes="Listed among participants; no result found")
MA = "award:mmb-2026-music-for-good"
set_rel(R, C, "WON_AWARD", MA, properties="result=win;level=silver", campaign_id=C, valid_from=GALA, valid_to=GALA, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
set_timeline(T["timeline.csv"], (
    ("2024-07", "Campaign starts", "Romania", f"{C};{B};company:maternitatea-polizu", "Fundraising for the Polizu maternity hospital", GSC),
    ("2024-08-28", "Campaign spot", "Romania", f"{C};{B};agency:the-drop", "TV spot, aired August–October on 24 channels", YT + SPOT),
    ("2024-08-30", "Song release", "Romania", f"{SONG};company:global-records", "'Să fim supereroi', 18 artists", YT + CLIP),
    (GALA, "MMB Music x Brands Awards", "Bucharest", f"{C};{MA}", "Silver, Music for Good", MMB)))
gap("Result at Gala Societății Civile 2025", C, "Q8", "Page only shows the entry", "galasocietatiicivile.ro")
gap("Donation amounts per company", C, "Q3", "Partners are named without amounts", "Salvați Copiii")
set_sources(T["sources.csv"], C, TODAY, (
    ("MMB Winners 2026", MMB, "MMB", GALA, "award_credit", "Silver; credit: Salvați Copiii România, Global Records", "CONFIRMED"),
    ("Campaign credits", IQ, "IQads", "2024", "trade_press", "The Drop, UM, Diud, Global Records and client teams", "CONFIRMED"),
    ("Project entry", GSC, "Gala Societății Civile", "2025", "award_credit", "Target reached, donors, reach", "CONFIRMED"),
    ("Song video", YT + CLIP, "YouTube", "2024-08-30", "music_platform", "Artists, writers, producer, views", "CONFIRMED"),
    ("Works completed", PROTV, "Știrile ProTV", U, "news", "Investment over 3.6M euro, partner list", "CONFIRMED"),
    ("Campaign page", "https://www.salvaticopiii.ro/cantec-pentru-polizu", "Salvați Copiii", U, "brand_site", "Not readable at re-check (403)", "UNVERIFIED")))
finish()
