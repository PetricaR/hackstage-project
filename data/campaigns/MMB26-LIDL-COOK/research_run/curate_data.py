"""Curate MMB26-LIDL-COOK: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-12).

    python data/campaigns/MMB26-LIDL-COOK/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, prune_orphans, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "MMB26-LIDL-COOK"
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


C, B, DJ = "campaign:let-us-cook", "brand:lidl", "talent:dj-ma-ta"
GOLIN = "https://golin.com/emea/golin-ketchum-romania-semneaza-pentru-lidl-romania-primul-serial-digital-care-aduce-un-dj-in-mijlocul-bucatariei/"
WEB = "https://webstockawards.ro/castigatori/"
ACC = "account:yt:lidlromania"
EP1, EP2, EP3 = "Ld6tyGOyW5Y", "-W_dutDaprk", "0LfvbMiWo30"

T["content.csv"].rows = []
set_youtube(T["content.csv"], C, TODAY, (
    (EP1, "2026-06-08", 223702, ACC, B, B, "brand_owned", U), (EP2, "2026-06-22", 211543, ACC, B, B, "brand_owned", U), (EP3, "2026-07-04", 594200, ACC, B, B, "brand_owned", U),
    ("dEGbE08kUrI", "2026-06-08", 1279091, ACC, B, B, "brand_owned", U), ("c64mPG7VsQg", "2026-06-19", 1201264, ACC, B, B, "brand_owned", U)))
upsert(T["accounts.csv"], "account_id", ACC, platform_id="UCoNpFhO4p_DItRi4CdjNZ9A", url="https://www.youtube.com/channel/UCoNpFhO4p_DItRi4CdjNZ9A")
T["kpis.csv"].rows = []
for t, v, d, n in (("Episode 1 (carbonara)", EP1, "2026-06-08", 223702), ("Episode 2 (steak)", EP2, "2026-06-22", 211543), ("Episode 3 (avocado mousse)", EP3, "2026-07-04", 594200),
                   ("teaser for episode 1 (Short)", "dEGbE08kUrI", "2026-06-08", 1279091), ("teaser for episode 2 (Short)", "c64mPG7VsQg", "2026-06-19", 1201264)):
    kpi(f"YouTube views – {t}", n, "views", f"{d}/{TODAY}", YT + v)
kpi("Creators and partners at the launch watch party", 100, "people (over)", "2026-06", GOLIN)

set_period(T, C, "2026-06-08", "2026-07-04")
for tid, role, v, d, note in ((DJ, "performer", EP1, "2026-06-08", "Resident DJ in all three episodes"), ("talent:dragos-neacsa", "content_creator", EP1, "2026-06-08", "Episode 1"),
                              ("talent:balkandreea", "guest", EP1, "2026-06-08", "Episode 1"), ("talent:amy-claire", "content_creator", EP2, "2026-06-22", "Episode 2"),
                              ("talent:maria-zvinca", "content_creator", EP2, "2026-06-22", "Episode 2"), ("talent:bianca-adam", "content_creator", EP3, "2026-07-04", "Episode 3"),
                              ("talent:beatheice", "guest", EP3, "2026-07-04", "Episode 3")):
    set_rel(R, tid, "PARTICIPATED_IN", C, role=role, campaign_id=C, valid_from=d, valid_to="2026-07-04" if tid == DJ else d, evidence_url=YT + v, evidence_type="brand_post", confidence="CONFIRMED", notes=note)

# Representation: only what a source states.
for r in R.rows:
    if r["relationship_type"] == "REPRESENTED_BY":
        if r["source_id"] == "talent:balkandreea":
            r.update(confidence="CORROBORATED", notes="Names 'Stefan' as her manager; Upset is credited on this campaign")
        elif r["source_id"] == DJ:
            r.update(confidence="CORROBORATED", notes="Management contact stefan@upset.agency in a third-party listing; Upset is credited on this campaign")
        else:
            r.update(confidence="UNVERIFIED", notes="The cited page does not name this talent")
for r in TA.rows:
    if r["talent_id"] in ("talent:amy-claire", "talent:maria-zvinca", "talent:bianca-adam"):
        r["management_agency_id"] = U
    if r["talent_id"] == "talent:bianca-adam":
        r.update(evidence_url=YT + EP3, evidence_type="brand_post", confidence="CONFIRMED")
    if r["talent_id"] == "talent:amy-claire":
        r.update(evidence_url=YT + EP2, evidence_type="brand_post", confidence="CONFIRMED")

# Maria Zvinca's Pepsi and Samsung credits are from her agency job; Hermès is not in the cited article.
drop(H, lambda r: r["talent_id"] == "talent:maria-zvinca" or r["brand_id"] == "brand:hermes")
for r in H.rows:
    if r["brand_id"] == "brand:banca-transilvania":
        r.update(campaign_name="Întreabă-mă de toți banii (BT Pay)", start_date="2025-08-19", end_date="2025-08-19", evidence_type="brand_post")

# People: the head of marketing is "Ioana Radu" in two credit lists and "Oana Radu" in one quote.
for r in P.rows:
    if r["person_id"] == "person:oana-radu":
        r["name"] = "Ioana (Oana) Radu"
for r in R.rows:
    if r["source_id"] == "person:mihai-feflea" and r["relationship_type"] == "WORKS_AT":
        r.update(confidence="UNVERIFIED", notes="Credited as director; not in the StudioSet team list")
for pid, name, title in (("george-grama", "George Grama", "UPM"), ("simona-macarie", "Simona Macarie", "Post-production Coordinator"), ("ana-lazarescu", "Ana Lăzărescu", "Video Editor"),
                         ("andrei-nechifor", "Andrei Nechifor", "Sound Editor"), ("aurel-parocescu", "Aurel Parocescu", "Graphics")):
    person(f"person:{pid}", name, title, "company:studioset", "production", GOLIN, "agency_portfolio")

for aid, url in (("award:webstock-2026-bronze", WEB), ("award:webstock-2026-nom-content", None), ("award:webstock-2026-nom-social", None)):
    if url:
        upsert(T["awards.csv"], "award_id", aid, source_url=url, credited_as_listed="Lidl Romania; Golin Ketchum; UpSet Agency")
        for r in R.rows:
            if r["target_id"] == aid:
                r["evidence_url"] = url
EV = "event:let-us-cook-launch"
upsert(T["events.csv"], "event_id", EV, start_date="2026-06", end_date="2026-06", city=U, venue="Filming set")
set_timeline(T["timeline.csv"], (
    ("2026-06", "Launch watch party", U, f"{C};{B};{EV}", "First episode shown on the filming set to over 100 creators and partners", GOLIN),
    ("2026-06-08", "Episode 1", "YouTube", f"{C};{DJ};talent:dragos-neacsa;talent:balkandreea", "Carbonara", YT + EP1),
    ("2026-06-22", "Episode 2", "YouTube", f"{C};{DJ};talent:amy-claire;talent:maria-zvinca", "Steak with asparagus", YT + EP2),
    ("2026-07-04", "Episode 3", "YouTube", f"{C};{DJ};talent:bianca-adam;talent:beatheice", "Avocado mousse", YT + EP3),
    (GALA, "MMB Music x Brands Awards", "Bucharest", f"{C};award:mmb-2026-silver;award:mmb-2026-bronze", "Silver (sound and music) and Bronze (brand integration)", MMB)))
gap("Management of Amy Claire, Maria Zvinca and Bianca Adam", C, "Q9", "The cited roster pages do not list them", "WBT / HITalent")
set_sources(T["sources.csv"], C, TODAY, (
    ("MMB Winners 2026", MMB, "MMB", GALA, "award_credit", "Silver and Bronze; credit line", "CONFIRMED"),
    ("Golin Ketchum case", GOLIN, "Golin", "2026-07-16", "agency_portfolio", "Concept, cast, full credits", "CONFIRMED"),
    ("Webstock winners 2026", WEB, "Webstock", "2026", "award_credit", "Bronze, Best Video Creativity Campaign", "CONFIRMED"),
    ("Episode 1", YT + EP1, "YouTube (Lidl Romania)", "2026-06-08", "brand_post", "Cast, crew, views", "CONFIRMED"),
    ("Episode 2", YT + EP2, "YouTube (Lidl Romania)", "2026-06-22", "brand_post", "Cast, crew, views", "CONFIRMED"),
    ("Episode 3", YT + EP3, "YouTube (Lidl Romania)", "2026-07-04", "brand_post", "Cast, crew, views", "CONFIRMED")))
finish()
