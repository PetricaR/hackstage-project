"""Curate MMB26-BCR-CHOSEN: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-12).

    python data/campaigns/MMB26-BCR-CHOSEN/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, prune_orphans, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "MMB26-BCR-CHOSEN"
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


C, B, TC = "campaign:chosen-to-be-believed", "brand:bcr", "talent:tudor-chirila"
PRESS = "https://www.bcr.ro/ro/presa/informatii-de-presa/2025/12/17/tudor-chirila-si-cojo-lanseaza-generatii-un-dialog-tata-fiu-despre-frici-incredere-si-incercarea-de-a-si-repara-relatia"
LINE = "MMB credit line"

# No public description of this entry exists. The raw research filled it with two other BCR projects:
# the song "Generații" (= MMB26-BCR-18ANI) and the ZBOR youth-hub programme. Only the MMB credit line is kept.
forget("talent:cojo", "song:tudor-chirila-cojo-generatii", "song:vama-veche-18-ani", "event:zbor-hubs", "company:multimedia-est", "agency:wavemaker-romania", "company:cult-market-research",
       "company:universal-music", "unclear:ironic-distors", "award:golden-drum-2026-zbor", "award:commawards-2026", "unclear:vama-veche", "campaign:bt-summer-moodboard", "brand:unicredit-bank", "group:unicredit",
       *[r["person_id"] for r in P.rows])
for n in ("content", "songs", "kpis", "events", "competitor_campaigns"):
    T[f"{n}.csv"].rows = []
P.rows = []
drop(R, lambda r: r["source_id"].startswith("person:"))
drop(T["accounts.csv"], lambda r: not (r["owner_id"] == TC and r["platform"] == "youtube"))
keep_acc = {r["account_id"] for r in T["accounts.csv"].rows}
drop(R, lambda r: r["relationship_type"] == "HAS_ACCOUNT" and r["target_id"] not in keep_acc)
drop(R, lambda r: r["relationship_type"] in ("CLIENT_OF", "RUN_BY"))
set_period(T, C, U, U)
set_rel(R, C, "FOR_BRAND", B, role="main_sponsor", campaign_id=C, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED", notes=LINE)
set_rel(R, TC, "PARTICIPATED_IN", C, role=U, campaign_id=C, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED", notes=f"{LINE}; role not described publicly")
for a, role in (("unclear:grf", "pr"), ("agency:cohn-and-jansen", "creative"), ("agency:digitas", "digital"), ("agency:agentia-de-vise", "talent")):
    set_rel(R, a, "CREDITED_ON", C, role=role, campaign_id=C, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED", notes=f"{LINE}; role inferred from the company profile")
set_rel(R, TC, "WORKED_WITH", B, role="campaign", valid_from="2025-12-15", evidence_url=PRESS, evidence_type="press_release", confidence="CONFIRMED", notes="'Generații', the only public BCR work found")
upsert(E, "entity_id", C, description="BCR × Tudor Chirilă; MMB 2026 Silver, Best Artist × Brand Collaboration. No public description; probably about the same partnership as 'Generații' (MMB26-BCR-18ANI)",
       country="Romania", evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
for r in R.rows:
    if r["source_id"] == TC and r["relationship_type"] == "REPRESENTED_BY":
        r.update(valid_from=U, notes="His own company")
upsert(TA, "talent_id", TC, label_id=U)
H.rows = [new_row(H, talent_id=TC, brand_id=B, brand_name="BCR", brand_category="Finance", brand_subcategory="bank", parent_group_id="group:erste-group", partnership_type="campaign", campaign_name="Generații (MMB26-BCR-18ANI)",
                  start_date="2025-12-15", end_date=U, is_competitor_of_campaign_brand="no", overlaps_campaign_period="unknown", evidence_url=PRESS, evidence_type="press_release", confidence="CONFIRMED")]
AW = "award:mmb-2026-chosen"
set_rel(R, C, "WON_AWARD", AW, properties="result=win;level=silver", campaign_id=C, valid_from=GALA, valid_to=GALA, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
set_timeline(T["timeline.csv"], ((GALA, "MMB Music x Brands Awards", "Bucharest", f"{C};{AW}", "Silver, Best Artist × Brand Collaboration", MMB),))
T["gaps.csv"].rows = []
gap("What the campaign was", C, "Q1", "No public source describes 'Chosen to Be Believed'; dates, assets and results are unknown", "BCR / GRF+ / Agenția de Vise")
gap("Relation to 'Generații'", C, "Q4", "Same bank and artist, separate MMB entry, Cojo not credited here", "BCR")
used = {i for r in R.rows for i in (r["source_id"], r["target_id"])}
drop(E, lambda r: r["entity_id"] not in used and not r["entity_id"].startswith(("market:", "group:")))
T["sources.csv"].rows = []
set_sources(T["sources.csv"], C, TODAY, (
    ("MMB Winners 2026", MMB, "MMB", GALA, "award_credit", "Silver; credit: Tudor Chirilă, BCR, GRF+, Agenția de Vise, Cohn & Jansen, Digitas", "CONFIRMED"),
    ("BCR press release on 'Generații'", PRESS, "BCR", "2025-12-17", "press_release", "The public BCR × Chirilă work; context only", "CONFIRMED")))
finish()
