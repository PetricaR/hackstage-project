"""Curate MMB26-RM-UNTOLD: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-12).

    python data/campaigns/MMB26-RM-UNTOLD/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "MMB26-RM-UNTOLD"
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


C, B = "campaign:how-are-you-feeling-untold-cum-te-simti-untold", "brand:regina-maria"
IR, MM, RM = "talent:irina-rimes", "talent:marius-moga", "company:centrul-medical-unirea"
HOT = "https://hotnews.ro/cum-te-simti-untold-regina-maria-te-invita-sa-te-reconectezi-cu-emotiile-tale-1766688"
SMART = "https://smartliving.ro/irina-rimes-pe-scena-untold-este-important-sa-spuneti-cum-va-simtiti-cu-adevarat-sa-nu-ramana-sentimentele-nespuse/"
BR23 = "https://business-review.eu/business/healthcare/untold-and-regina-maria-bring-the-first-emotional-first-aid-point-to-one-of-the-worlds-largest-music-festivals-249577"
EV, FEST, ACC = "event:untold-2024", "festival:untold", "account:youtube:reginamaria"
A, Z = "2024-08-08", "2024-08-11"

# Roxana Popa works at UNTOLD, not Regina Maria; Cristiana Vago is credited only on other 2026 campaigns.
forget("person:roxana-popa", "person:cristiana-vago")
# The two psychotherapists are people, not talents.
for old in ("talent:lidia-rusu", "talent:oana-nicolau"):
    forget(old)
person("person:lidia-rusu", "Lidia Rusu", "Psychotherapist", RM, "psychotherapist at the first-aid point", HOT, "news")
person("person:oana-nicolau", "Oana Nicolau", "Psychotherapist, co-founder of Oana Nicolau clinics (Regina Maria network)", RM, "interviewer", HOT, "news")
upsert(E, "entity_id", "company:aerwear", campaign_role="merchandise partner")
person("person:dana-paun", "Dana Păun", "Head of Design", "company:aerwear", "merchandise design", HOT, "news")
for t_ in (P, E):
    upsert(t_, t_.header[0], "person:greta-redeleanu", evidence_url=BR23, evidence_type="news")
set_rel(R, "person:greta-redeleanu", "CREDITED_PERSON_ON", C, role="client_marketing", campaign_id=C, evidence_url=BR23, evidence_type="news", confidence="UNVERIFIED",
        notes="Quoted as Marketing Director for the 2023 edition")

upsert(E, "entity_id", FEST, name="UNTOLD", entity_type="Festival", country="Romania", city="Cluj-Napoca", evidence_url=HOT, evidence_type="news", confidence="CONFIRMED")
NAME = "Punctul de Prim Ajutor Emoțional Regina Maria – UNTOLD 2024"
upsert(T["events.csv"], "event_id", EV, name=NAME, talent_ids=U, brand_integration="Free 20-minute sessions with psychotherapists, 17:00-21:00 daily; AerWear emotion patches")
upsert(E, "entity_id", EV, name=NAME)
drop(R, lambda r: r["target_id"] == EV and r["relationship_type"] in ("PERFORMED_AT", "SPONSORS"))
for t_, url in ((IR, SMART), (MM, HOT)):
    set_rel(R, t_, "PERFORMED_AT", FEST, role="performer", campaign_id=C, valid_from=A, valid_to=Z, evidence_url=url, evidence_type="news",
            confidence="CONFIRMED" if t_ == IR else "CORROBORATED", notes=U if t_ == IR else "Announced as performing; the set itself was not checked")
    set_rel(R, t_, "PARTICIPATED_IN", C, role="performer", properties="deliverables=video interviews;festival appearance", campaign_id=C, evidence_url=HOT, evidence_type="news",
            confidence="CONFIRMED", notes="Sources do not use the word ambassador")
for r in list(E.rows) + list(TA.rows):
    if (r.get("entity_id") or r.get("talent_id")) in (IR, MM) and "campaign_role" in r:
        r["campaign_role"] = "performer"
set_rel(R, B, "SPONSORS", FEST, properties="level=health partner", campaign_id=C, valid_from=A, valid_to=Z, evidence_url=HOT, evidence_type="news", confidence="CONFIRMED")
set_rel(R, C, "ACTIVATED_AT", FEST, campaign_id=C, valid_from=A, valid_to=Z, evidence_url=HOT, evidence_type="news", confidence="CONFIRMED")
set_rel(R, "agency:the-drop", "CREDITED_ON", C, role="partner", campaign_id=C, evidence_url=HOT, evidence_type="news", confidence="CONFIRMED", notes="'Partener 2024: The Drop' (Global Records special-projects division)")
upsert(E, "entity_id", "agency:punk", name="Punk", entity_type="Agency", subtype="creative", country="Romania", campaign_role="creative", evidence_url="https://lbbonline.com/news/regina-maria-is-pioneering-mental-health-movement-simply-asking-how-do-you-really-feel",
       evidence_type="trade_press", confidence="UNVERIFIED")
set_rel(R, "agency:punk", "CREDITED_ON", C, role="creative", campaign_id=C, evidence_url="https://lbbonline.com/news/regina-maria-is-pioneering-mental-health-movement-simply-asking-how-do-you-really-feel",
        evidence_type="trade_press", confidence="UNVERIFIED", notes="Seen only in search results (LBB blocks reading); may concern the wider 'Cum te simți, cu adevărat?' platform")
set_period(T, C, "2024-07-29", "2024-08-29")

# Regina Maria's real YouTube channel (the raw ID was invented from a video about Queen Marie).
drop(T["accounts.csv"], lambda r: r["account_id"] == ACC)
T["accounts.csv"].rows.append(new_row(T["accounts.csv"], account_id=ACC, owner_id=B, platform="youtube", handle="Reteaua Privata de Sanatate Regina Maria",
                                      url="https://www.youtube.com/channel/UC6MQFeH3tnZlmMBrBGwf-Jg", platform_id="UC6MQFeH3tnZlmMBrBGwf-Jg", metric_source="platform", evidence_url=YT + "PJjN1O8w9oA"))
set_rel(R, B, "HAS_ACCOUNT", ACC, evidence_url=YT + "PJjN1O8w9oA", evidence_type="brand_post", confidence="CONFIRMED")
VIDS = (("ef5EGR7Mb8Q", "2024-07-29", 202193, "Marius Moga"), ("tiee4k5axS8", "2024-08-01", 193, "Marius Moga, second cut"), ("PJjN1O8w9oA", "2024-08-02", 172801, "Irina Rimes"),
        ("Ooed41tQGBc", "2024-08-06", 48447, "Irina Rimes, long version"), ("PQff7BGk4cU", "2024-08-29", 294, "festival recap"))
set_youtube(T["content.csv"], C, TODAY, [(v, d, n, ACC, B, B, "brand_owned", U) for v, d, n, _ in VIDS])
for v, d, n, who in VIDS:
    if n > 1000:
        kpi(f"YouTube views – {who}", n, "views", f"{d}/{TODAY}", YT + v)

# "În palme" is only mentioned in the interview.
forget("song:irina-rimes-in-palme", "festival:summer-well")
for r in H.rows:
    if (r["talent_id"], r["brand_id"]) == (MM, "brand:rospin"):
        r.update(partnership_type="supporter", start_date="2024-06-21", notes="Public supporter of the 'Dacă Vrem Putem' fundraising")
    if (r["talent_id"], r["brand_id"]) == (MM, "brand:honor"):
        r["confidence"] = "UNVERIFIED"  # the cited page does not mention him
    if (r["talent_id"], r["brand_id"]) == (IR, "brand:avon"):
        r.update(start_date="2023-03", overlaps_campaign_period="yes", confidence="CONFIRMED", evidence_type="news",
                 evidence_url="https://www.clubantreprenor.ro/2023/03/01/irina-rimes-devine-ambasador-avon-si-prezinta-hydramatic-primul-ruj-mat-din-lume-cu-nucleu-hidratant/")
AW = "award:mmb-2026-bronze-music-for-good"
upsert(T["awards.csv"], "award_id", AW, category="Music for Good", source_url=MMB)
set_rel(R, C, "WON_AWARD", AW, properties="result=win;level=bronze", campaign_id=C, valid_from=GALA, valid_to=GALA, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
set_timeline(T["timeline.csv"], (
    ("2023-08", "First edition of the first-aid point", "Cluj-Napoca", f"{B};{FEST}", "Without the two artists; background for the 2024 campaign", BR23),
    ("2024-07-29", "Interview with Marius Moga", "YouTube", f"{C};{MM}", "First campaign video", YT + "ef5EGR7Mb8Q"),
    ("2024-08-02", "Interview with Irina Rimes", "YouTube", f"{C};{IR}", "Campaign video", YT + "PJjN1O8w9oA"),
    (A, "First-aid point opens at UNTOLD", "Cluj-Napoca", f"{C};{EV};{IR}", "Open 8-11 August; Irina Rimes mentions it from the stage", SMART),
    (GALA, "MMB Music x Brands Awards", "Bucharest", f"{C};{AW}", "Bronze, Music for Good", MMB)))
gap("Creative agency", "agency:punk", "Q5", "Punk appears only in LBB search results; The Drop is named as 2024 partner", "Punk / Regina Maria")
set_sources(T["sources.csv"], C, TODAY, (
    ("MMB Winners 2026", MMB, "MMB", GALA, "award_credit", "Bronze; credit: Irina Rimes, Marius Moga, Regina Maria, Global Records", "CONFIRMED"),
    ("Cum te simți, UNTOLD?", HOT, "HotNews (sponsored)", "2024-08", "news", "Concept, dates, artists, AerWear, The Drop", "CONFIRMED"),
    ("Irina Rimes, pe scena UNTOLD", SMART, "SmartLiving", "2024-08", "news", "Irina mentions the campaign on stage", "CONFIRMED"),
    ("2023 edition", BR23, "Business Review", "2023", "news", "First edition; Greta Redeleanu quote", "CONFIRMED")))
finish()
