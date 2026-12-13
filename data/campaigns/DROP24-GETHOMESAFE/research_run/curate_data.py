"""Curate DROP24-GETHOMESAFE: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-13).

    python data/campaigns/DROP24-GETHOMESAFE/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, prune_orphans, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "DROP24-GETHOMESAFE"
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


C, B, SSG, EI, GR = "campaign:gethomesafe-ro", "brand:ssg-security", "company:ssg-security-solutions", "talent:erika-isac", "company:global-records"
IQ = "https://www.iqads.ro/creatie/39804/erika-isac-x-ssg-security-gethomesafe"
RULES = "https://gethomesafe.ro/regulament-ssg/"
DAILY = "https://dailymagazine.ro/2024/05/23/erika-isac-prezinta-gethomesafe-un-serviciu-dedicat-sigurantei-femeilor"
DAILY = next((r["url"] for r in T["sources.csv"].rows if "dailymagazine.ro/2024/05/23" in (r.get("url") or "")), DAILY)
DROP = "https://www.iqads.ro/articol/68266/global-records-lanseaza-the-drop-divizia-de-proiecte-speciale-pentru-artisti-si"
DROP = next((r["url"] for r in T["sources.csv"].rows if "iqads.ro/articol/68266" in (r.get("url") or "")), DROP)
STUDY = "https://dataintelligence.ro/erika-isacs-song-macarena-perception-of-romanians-in-numbers/"
SONG = "https://www.youtube.com/watch?v=if8o_25wWA4"
RISCO = "https://www.risco.ro/verifica-firma/s-s-g-security-solutions-cui-32455493"
START = "2024-05-23"

# ── Media agency: the credit says "UM" (graph: agency:um-romania), not McCann ──
rename("agency:mccann", "agency:um-romania")
upsert(E, "entity_id", "agency:um-romania", name="UM Romania", aliases="UM; Universal McCann", entity_type="Agency", evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED")

# ── Removed: videos that are not campaign assets (fan lyric video, Kiss FM live session of the song in Feb 2024, a 2023 Coca-Cola short),
# a collaboration sourced only from a channel page, a competitor row whose source is 403, and a GTU executive not credited here ──
T["content.csv"].rows = []
drop(R, lambda r: r["source_id"].startswith("content:") or r["target_id"].startswith("content:"))
forget("talent:mgl", "talent:andia", "person:claudiu-ilioiu")
drop(T["competitor_campaigns.csv"], lambda r: "infomusic.ro" in (r.get("evidence_url") or ""))
drop(T["kpis.csv"], lambda r: r["kpi"].startswith("YouTube views"))

# ── Campaign ──
upsert(E, "entity_id", C, description="#GETHOMESAFE: free WhatsApp service by SSG Security with Erika Isac – users share their live location and send "
       "'Macarena' (from the line in her song) to alert the nearest SSG team; Bucharest and Ilfov. A The Drop (Global Records) project, media UM, amplified by KISS FM",
       evidence_url=IQ, evidence_type="trade_press", confidence="CONFIRMED")
set_period(T, C, START, U)
set_rel(R, C, "FOR_BRAND", B, role="main_sponsor", campaign_id=C, valid_from=START, evidence_url=RULES, evidence_type="official_rules", confidence="CONFIRMED",
        notes="Service free of charge, provided by SSG Security under a user contract")
set_rel(R, C, "RUN_BY", SSG, role="service operator", campaign_id=C, valid_from="2024-05-18", evidence_url=RULES, evidence_type="official_rules", confidence="CONFIRMED",
        notes="Rules: project created by SSG SECURITY in partnership with Erika Isac and Global Records; CUI 32455493")
for a, role, src, note in (("agency:the-drop", "creative / concept", DAILY, "'#GETHOMESAFE este un proiect The Drop'"),
                           ("agency:um-romania", "media", IQ, "Credited as UM"),
                           (GR, "label / partner", RULES, "Partner in the rules; marketing, PR and artist team credited"),
                           ("company:kiss-fm", "media partner (radio amplification)", IQ, "'Campanie amplificată de KISS FM'")):
    drop(R, lambda r: r["source_id"] == a and r["relationship_type"] == "CREDITED_ON")
    set_rel(R, a, "CREDITED_ON", C, role=role, campaign_id=C, valid_from=START, evidence_url=src, evidence_type="official_rules" if src == RULES else "trade_press",
            confidence="CONFIRMED", notes=note)
set_rel(R, EI, "PARTICIPATED_IN", C, role="initiator; face of campaign", properties="deliverables=song 'Macarena' (trigger word);launch communication",
        campaign_id=C, valid_from=START, evidence_url=DAILY, evidence_type="news", confidence="CONFIRMED", notes="'cel mai important proiect al meu de până acum'")
set_rel(R, EI, "WORKED_WITH", B, role="campaign", valid_from=START, evidence_url=RULES, evidence_type="official_rules", confidence="CONFIRMED", notes="#GETHOMESAFE")

# ── Song ──
upsert(T["songs.csv"], "song_id", "song:erika-isac-macarena", release_date="2024-02-14", usage_in_campaign="trigger word and concept (lyric 'hai că-ți dau locație LIVE')",
       evidence_url=SONG, evidence_type="music_platform", confidence="CONFIRMED")
for r in R.rows:
    if r["source_id"] == "song:erika-isac-macarena" and r["relationship_type"] == "USED_IN":
        r.update(role="concept / trigger word", valid_from=START, evidence_url=IQ, evidence_type="trade_press")
    if r["source_id"] == "song:erika-isac-macarena" and r["relationship_type"] == "RELEASED_BY":
        r.update(evidence_url=SONG, notes="℗ Global Records; producer Scuze!; composers Erika Isac, George Ariton, Scuze!")

# ── People: the IQads credit list (client, The Drop, Global Records, UM) ──
for r in R.rows:
    if r["relationship_type"] == "WORKS_AT" and r["source_id"].startswith("person:"):
        r["valid_from"] = U
for r in P.rows:
    if not any(x["source_id"] == r["person_id"] and x["relationship_type"] == "CREDITED_PERSON_ON" for x in R.rows):
        set_rel(R, r["person_id"], "CREDITED_PERSON_ON", C, role=r.get("campaign_role") or U, campaign_id=C, evidence_url=IQ, evidence_type="trade_press",
                confidence="CONFIRMED", notes="IQads campaign credits")
for r in P.rows:
    r.update(evidence_url=IQ, evidence_type="trade_press")

# ── KPIs: the Publicis study is about the song (March 2024), before the campaign ──
for r in T["kpis.csv"].rows:
    r.update(data_classification="BASELINE", kpi=f"{r['kpi']} – song study, before the campaign")
drop(T["kpis.csv"], lambda r: r["kpi"].startswith("Women acknowledging"))  # wording not in the study page
T["kpis.csv"].rows.append(new_row(T["kpis.csv"], kpi="Coverage area", value="Bucharest and Ilfov", unit="region", measurement_period="2024-05",
                                  source_url=IQ, data_classification="ACTUAL", confidence="CONFIRMED"))

# ── Collaborations and brand history ──
drop(H, lambda r: r["brand_id"] == "brand:coca-cola" and "revistabiz" in (r.get("evidence_url") or ""))
H.rows.append(new_row(H, talent_id=EI, brand_id="brand:coca-cola", brand_name="Coca-Cola", brand_category="Food & drink", brand_subcategory="soft drinks",
                      parent_group_id="group:the-coca-cola-company", partnership_type="campaign", campaign_name="Coca-Cola on Tour (MMB26-COKE-TOUR)",
                      start_date="2026-05-04", end_date="2026-07-15", is_competitor_of_campaign_brand="no", overlaps_campaign_period="unknown",
                      evidence_url="https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/", evidence_type="award_credit", confidence="CONFIRMED"))
for r in H.rows:
    if r["brand_id"] == "brand:coca-cola" and "DNTHEzgk3FI" in (r.get("evidence_url") or ""):
        r.update(partnership_type="sponsored_post", campaign_name="Coke Studio at Neversea (#AD short)", end_date="2023-07-08")
    if r["brand_id"] == B:
        r.update(start_date=START)

for r in R.rows:  # the cited The Drop article does not name her; the WBT roster does (graph)
    if (r["source_id"], r["relationship_type"], r["target_id"]) == (EI, "REPRESENTED_BY", "agency:wbt"):
        r.update(evidence_url="https://www.wbt.ro/portofolio", evidence_type="agency_portfolio", notes="WBT roster")

# ── Timeline ──
set_timeline(T["timeline.csv"], (
    ("2024-02-14", "'Macarena' released", "online", f"{EI};song:erika-isac-macarena;{GR}", "The lyric about sharing live location inspired the service", SONG),
    ("2024-03-01", "Song perception study", "Romania", f"{EI};song:erika-isac-macarena", "Leo Burnett / Publicis Data Intelligence: 46% appreciate the song, 62% of Gen Z resonate", STUDY),
    ("2024-05-18", "Service rules published", "online", f"{C};{SSG}", "Rules and procedure on gethomesafe.ro; emergency number 021/9921", RULES),
    (START, "Campaign launch", "Bucharest", f"{C};{EI};{B}", "Press launch; digital, social, DOOH, print and radio", DAILY),
    ("2024-05-30", "The Drop presented", "Romania", f"agency:the-drop;{GR};{C}", "IQads names #GETHOMESAFE among The Drop's first projects", DROP),
))
T["gaps.csv"].rows = [r for r in T["gaps.csv"].rows if not r["entity_id"].startswith("content:")]
gap("Campaign posts", C, "Q4", "No Instagram / TikTok post of the campaign was collected", "Erika Isac and SSG accounts")
T["sources.csv"].rows = []
set_sources(T["sources.csv"], C, TODAY, (
    ("Erika Isac x SSG Security – #GETHOMESAFE", IQ, "IQads", "2024", "trade_press", "Mechanic, coverage, channels, full credit list", "CONFIRMED"),
    ("Regulament SSG – #GETHOMESAFE", RULES, "SSG Security", "2024-05-18", "official_rules", "Project by SSG Security with Erika Isac and Global Records; free; 021/9921", "CONFIRMED"),
    ("Erika Isac prezintă #GETHOMESAFE", DAILY, "Daily Magazine", START, "news", "A The Drop project with SSG Security, supported by UM and Global Records, amplified by KISS FM", "CONFIRMED"),
    ("Global Records lansează The Drop", DROP, "IQads", "2024-05-30", "trade_press", "The Drop led by Flavia Ionescu", "CONFIRMED"),
    ("Macarena (YouTube, Topic)", SONG, "YouTube", "2024-02-14", "music_platform", "℗ Global Records; credits", "CONFIRMED"),
    ("Macarena – perception of Romanians in numbers", STUDY, "Publicis Data Intelligence", "2024-03-01", "other", "Song study, before the campaign", "CONFIRMED"),
    ("S.S.G. Security Solutions", RISCO, "risco.ro", U, "company_register", "CUI 32455493", "CONFIRMED"),
))
finish()
