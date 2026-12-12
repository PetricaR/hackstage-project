"""Curate MMB26-TUBORG-TONE: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-12).

    python data/campaigns/MMB26-TUBORG-TONE/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "MMB26-TUBORG-TONE"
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


C, IR, B = "campaign:setting-the-tone-season-after-season", "talent:irina-rimes", "brand:tuborg"
FORBES = "https://www.forbes.ro/o-noua-campanie-tuborg-da-tonul-experientelor-memorabile-403745"
SMARK = "https://www.smark.ro/articol/69021/tuborg-da-tonul-experientelor-memorabile-cu-o-noua-campanie"
IESIM = "https://www.iesim.ro/evenimente-bucuresti/event/concert-irina-rimes-tuborg-christmas-brew-party-300363?zile=2026-09-23"
BRASOV = "https://iubimbrasovul.tv/caravana-tuborg-christmas-brew-soseste-in-brasov-o-sarbatoare-a-traditiilor-moderne/"
IQ = "https://www.iqads.ro/creatie/39249/tuborg-impreuna-schimbam-perspectiva"
DAU, XMAS = "SRRjDwOpUmA", "FKU_anV-sKA"
PARTY, CARAVAN = "event:tuborg-christmas-brew-party-2026", "event:caravana-tuborg-christmas-brew-2026"
URBB = "company:united-romanian-breweries-bereprod"

# The Hard Rock Cafe concert and the "Christmas Brew Party" are one event (5 Dec 2026).
forget("event:hard-rock-cafe-bucharest-2026")
NAME = "Concert Irina Rimes – Tuborg Christmas Brew Party"
upsert(T["events.csv"], "event_id", PARTY, name=NAME, event_type="concert", city="Bucharest", venue="Hard Rock Cafe Bucharest",
       start_date="2026-12-05", end_date="2026-12-05", talent_ids=f"{IR};talent:andrei-niculae", evidence_url=IESIM, confidence="CONFIRMED")
upsert(E, "entity_id", PARTY, name=NAME, subtype="concert", city="Bucharest", evidence_url=IESIM, confidence="CONFIRMED")
upsert(T["events.csv"], "event_id", CARAVAN, city="Bucharest; Brașov; Craiova", start_date="2026-12-05", end_date=U, evidence_url=BRASOV)
set_rel(R, B, "SPONSORS", CARAVAN, campaign_id=C, valid_from="2026-12-05", valid_to=U, evidence_url=BRASOV, evidence_type="news", confidence="CONFIRMED")
for t_, role in ((IR, "headliner"), ("talent:andrei-niculae", "dj")):
    set_rel(R, t_, "PERFORMED_AT", PARTY, role=role, campaign_id=C, valid_from="2026-12-05", valid_to="2026-12-05", evidence_url=IESIM,
            evidence_type="news", confidence="CONFIRMED")

set_period(T, C, "2023-11-29", "2026-12-31")
for t_, role, url, a, b, note in (
    (IR, "ambassador", FORBES, "2023-11-29", "2026-12-31", "Local press (Dec 2026) speaks of a four-year partnership; the first dated asset found is from 29 Nov 2023"),
    ("talent:graure", "content_creator", FORBES, "2024-08-08", U, "'Dau tonul' video"),
    ("talent:ana-gum", "content_creator", FORBES, "2024-08-08", U, "'Dau tonul' video"),
    ("talent:andrei-niculae", "dj", IESIM, "2026-12-05", "2026-12-05", "DJ set at the Christmas Brew party only")):
    set_rel(R, t_, "PARTICIPATED_IN", C, role=role, campaign_id=C, valid_from=a, valid_to=b, evidence_url=url, evidence_type="news", confidence="CONFIRMED", notes=note)
for t_ in (TA, E):
    upsert(t_, t_.header[0], "talent:andrei-niculae", evidence_url=IESIM, evidence_type="news", confidence="CONFIRMED")
for r in R.rows:
    if r["relationship_type"] == "RUN_BY":
        r.update(confidence="UNVERIFIED", notes="Press names 'Tuborg România'; the company register page was not readable")
set_rel(R, "agency:wefflermark", "CREDITED_ON", C, role="creative", campaign_id=C, valid_from="2023", valid_to=U, evidence_url=IQ, evidence_type="trade_press",
        confidence="CORROBORATED", notes="Credited on the 2023 local ad 'Împreună schimbăm perspectiva'; not in the MMB credit line")

# Songs and videos, read from the YouTube pages. The lyric video used by the raw research is a fan upload.
set_youtube(T["content.csv"], C, TODAY, (
    (DAU, "2024-07-17", 1176390, "account:youtube:irinarimesofficial", IR, B, "brand_owned", "song:dau-tonul"),
    (XMAS, "2023-11-29", 242592, U, B, B, "brand_owned", "song:tuborg-christmas-brew")))
drop(T["content.csv"], lambda r: "2AD6yaA-KmM" in r["content_url"])
S = T["songs.csv"]
upsert(S, "song_id", "song:dau-tonul", artist_ids_with_roles=f"{IR}=main;{IR}=songwriter;talent:alex-cotoi=songwriter;talent:alex-cotoi=producer",
       label_id="company:global-records", release_date="2024-07-17", plays_or_views="1176390", metrics_checked_at=TODAY)
upsert(S, "song_id", "song:tuborg-christmas-brew", release_date="2023-11-29", youtube_url=YT + XMAS, evidence_url=YT + XMAS, plays_or_views="242592", metrics_checked_at=TODAY)
upsert(E, "entity_id", "song:tuborg-christmas-brew", evidence_url=YT + XMAS)
for s, v, d in (("song:dau-tonul", DAU, "2024-07-17"), ("song:tuborg-christmas-brew", XMAS, "2023-11-29")):
    set_rel(R, IR, "PERFORMS", s, role="main", valid_from=d, evidence_url=YT + v, evidence_type="music_platform", confidence="CONFIRMED")
    set_rel(R, s, "USED_IN", C, role="anthem", campaign_id=C, valid_from=d, evidence_url=YT + v, evidence_type="music_platform", confidence="CONFIRMED")
kpi("YouTube views – 'Dau tonul'", 1176390, "views", f"2024-07-17/{TODAY}", YT + DAU)
kpi("YouTube views – 'Tuborg Christmas Brew' (brand channel)", 242592, "views", f"2023-11-29/{TODAY}", YT + XMAS)
upsert(E, "entity_id", "company:film-factor", name="Film Factor", entity_type="Company", subtype="production", country="Romania", campaign_role="production",
       evidence_url=YT + DAU, evidence_type="music_platform", confidence="CONFIRMED")
set_rel(R, "company:film-factor", "CREDITED_ON", C, role="production", campaign_id=C, valid_from="2024-07-17", evidence_url=YT + DAU,
        evidence_type="music_platform", confidence="CONFIRMED", notes="'Dau tonul' video")
person("person:andi-singer", "Andi Singer", "Director", U, "director", YT + DAU, "music_platform")
person("person:radu-fulga", "Radu Fulga", "Director of Photography", U, "director of photography", YT + DAU, "music_platform")

# People
drop(R, lambda r: r["relationship_type"] == "WORKS_AT" and r["target_id"] in (B, "company:global-records"))
person("person:simona-potecu", "Simona Potecu", "Vicepreședinte Marketing, Tuborg România (2024)", URBB, "client_marketing", SMARK, "trade_press")
person("person:sorin-buzea", "Sorin Buzea", "Marketing Manager, Tuborg România (2026; Senior Brand Manager in 2024)", URBB, "client_marketing", BRASOV, "news")
upsert(P, "person_id", "person:cristiana-nistor", title="Talent Agent (Graure)", organization_id="agency:wbt")
set_rel(R, "person:cristiana-nistor", "WORKS_AT", "agency:wbt", properties="title=Talent Agent", evidence_url="https://globaltalentunited.com/talents/graure/",
        evidence_type="agency_portfolio", confidence="CONFIRMED", notes="Listed as Graure's agent on the GTU (now WBT) site")

# Brand history
for r in H.rows:
    if r["brand_id"] in ("brand:zalando", "brand:moldtelecom", "brand:pepsi"):
        r["confidence"] = "UNVERIFIED"
    if r["brand_id"] == "brand:avon":
        r.update(start_date="2023-03", overlaps_campaign_period="yes", is_competitor_of_campaign_brand="no")
T["competitor_campaigns.csv"].rows = []  # Pepsi Space was Irina's own soft-drink work, not a competing beer campaign

AW = "award:mmb-2026-bronze-collab"
upsert(T["awards.csv"], "award_id", AW, source_url=MMB)
set_rel(R, C, "WON_AWARD", AW, properties="result=win;level=bronze", campaign_id=C, valid_from=GALA, valid_to=GALA, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
set_timeline(T["timeline.csv"], (
    ("2023-11-29", "'Tuborg Christmas Brew' video", "Romania", f"{B};{IR};song:tuborg-christmas-brew", "Published on the Tuborg Romania channel", YT + XMAS),
    ("2024-07-17", "'Dau tonul' released", "Romania", f"{IR};song:dau-tonul;talent:alex-cotoi", "Song and video on Irina Rimes's channel", YT + DAU),
    ("2024-08-08", "Local 'Împreună schimbăm perspectiva' campaign announced", "Romania", f"{B};{C};{IR};talent:graure;talent:ana-gum", "Built on 'Dau tonul'", SMARK),
    (GALA, "MMB Music x Brands Awards", "Bucharest", f"{C};{AW}", "Bronze, Best Artist × Brand Collaboration", MMB),
    ("2026-12-05", "Christmas Brew party with Irina Rimes", "Bucharest", f"{B};{PARTY};{IR};talent:andrei-niculae", "Hard Rock Cafe, 19:30; DJ set by Andrei Niculae", IESIM)))
gap("Start of the partnership", IR, "Q10", "Press says four years; first dated asset is Nov 2023", "WBT / Tuborg România")
gap("Irina Rimes × Zalando, Moldtelecom, Pepsi Space", IR, "Q2", "Cited pages do not mention Irina Rimes or were not readable", "WBT")
set_sources(T["sources.csv"], C, TODAY, (
    ("MMB Winners 2026", MMB, "MMB", GALA, "award_credit", "Bronze; credit: Irina Rimes, Tuborg, Global Records", "CONFIRMED"),
    ("Irina Rimes x Tuborg - Dau tonul", YT + DAU, "YouTube", "2024-07-17", "music_platform", "Date, views, song and video credits", "CONFIRMED"),
    ("Tuborg Christmas Brew video", YT + XMAS, "YouTube (Tuborg Romania)", "2023-11-29", "brand_post", "Official video", "CONFIRMED"),
    ("Concert Irina Rimes | Christmas Brew Party", IESIM, "IESIM.ro", "2026-11-30", "news", "Date, venue, DJ set", "CONFIRMED"),
    ("Tuborg dă tonul experiențelor memorabile", SMARK, "SMARK", "2024-08-08", "trade_press", "Campaign, talents, client quotes", "CONFIRMED"),
    ("Caravana Tuborg Christmas Brew", BRASOV, "Iubim Brașovul", "2026-12-04", "news", "Four-year partnership, cities, 5 Dec concert", "CONFIRMED"),
    ("Company register", "https://listafirme.ro/united-romanian-breweries-bereprod-srl-5857302/", "Lista Firme", U, "company_register", "Not readable at re-check (403)", "UNVERIFIED")))
finish()
