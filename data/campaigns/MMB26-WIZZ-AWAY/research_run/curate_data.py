"""Curate MMB26-WIZZ-AWAY: automatic post-processing, then manual fixes from a web re-check
of primary sources (2026-12-12).

    python data/campaigns/MMB26-WIZZ-AWAY/research_run/curate_data.py

Note: the Wizz Air press release (wizzair.com news, 2026-06-12) could not be read during the
re-check (HTTP 405), so facts that only come from it are marked UNVERIFIED.
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402
    U, drop, load_tables, new_row, postprocess, save_tables, set_rel, upsert,
)

KEY = "MMB26-WIZZ-AWAY"
C = "campaign:wizz-away-a-summer-anthem-with-a-boarding-pass"
INNA = "talent:inna"
TODAY = "2026-12-12"
START = "2026-06-12"
MMB = "https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/"
KISS = "https://www.kissfm.ro/articol/50593/cele-mai-de-succes-colaborari-dintre-muzica-si-branduri-au-fost-premiate-in-cadrul-primei-gale-mmb-music-x-brands-awards"
WIZZ = "https://www.wizzair.com/en-gb/information-and-services/about-us/news/2026/06/12/wizz-away-singer-inna-launches-summer-s-anthem-inspired-by-spontaneous-travel"
VIDEO = "https://www.youtube.com/watch?v=oy_zp_TU-S4"
AUDIO = "https://www.youtube.com/watch?v=_B15jPF7sps"
LIDL = "https://www.revistabiz.ro/chef-dumitrescu-inna-si-horia-tecau-sunt-in-cea-mai-recenta-campanie-lidl/"
EFFIE_CANS = "https://effie.ro/campaign/inna-music-cans-album-2/"
UNVER = "From the Wizz Air press release / video description; the release could not be read during the re-check"


def main() -> None:
    summary = postprocess(CAMPAIGN_DIR, KEY)
    data = CAMPAIGN_DIR / "data"
    T = load_tables(data)
    E, R = T["entities.csv"], T["relationships.csv"]

    upsert(E, "entity_id", C, aliases="Wizz Away", subtype="artist x brand",
           description="INNA's summer anthem 'Wizz Away' for Wizz Air, released 12 June 2026 with a music video; "
                       "MMB 2026 Silver, Best Artist × Brand Collaboration.",
           country="Romania", category="Travel & leisure", subcategory="airline", external_ids=f"campaign_key:{KEY}",
           evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")

    # ── Awards: one Silver; Live Music was a shortlist only ──
    AW = T["awards.csv"]
    upsert(AW, "award_id", "award:mmb-2026-silver-collab", result="WIN", level="Silver", source_url=MMB,
           credited_as_listed="INNA, Wizz Air, Global Records")
    upsert(AW, "award_id", "award:mmb-2026-silver-live", category="Best Live Music × Brand Experience", result="SHORTLIST",
           level="Shortlist", source_url=MMB, credited_as_listed="INNA, Wizz Air, Global Records")
    upsert(E, "entity_id", "award:mmb-2026-silver-collab", name="MMB 2026 – Best Artist × Brand Collaboration (Silver)",
           evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
    upsert(E, "entity_id", "award:mmb-2026-silver-live", name="MMB 2026 – Best Live Music × Brand Experience (shortlist)",
           evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
    set_rel(R, C, "WON_AWARD", "award:mmb-2026-silver-collab", properties="result=win;level=silver", campaign_id=C,
            valid_from="2026-11-10", valid_to="2026-11-10", evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
    set_rel(R, C, "WON_AWARD", "award:mmb-2026-silver-live", properties="result=shortlist", campaign_id=C,
            valid_from="2026-11-10", valid_to="2026-11-10", evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED",
            notes="Shortlist only; the raw research claimed a second Silver")

    # ── Credits ──
    drop(R, lambda r: r["source_id"] == "company:global-records" and r["relationship_type"] == "CREDITED_ON")
    set_rel(R, "company:global-records", "CREDITED_ON", C, role="label / music", properties=U, campaign_id=C,
            valid_from=START, valid_to=U, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
    for a, role in (("agency:ngm-creative", "creative"), ("company:loops-production", "production")):
        for r in R.rows:
            if r["source_id"] == a and r["relationship_type"] == "CREDITED_ON":
                r.update(role=role, confidence="UNVERIFIED", notes=f"Not in the MMB credit line. {UNVER}")
        upsert(E, "entity_id", a, confidence="UNVERIFIED")
    set_rel(R, INNA, "PARTICIPATED_IN", C, role="performer; songwriter", properties="deliverables=song 'Wizz Away';music video",
            campaign_id=C, valid_from=START, valid_to=U, evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")
    # Global Records is INNA's label; representation is WBT (from the graph). The raw source was a business profile.
    drop(R, lambda r: (r["source_id"], r["relationship_type"], r["target_id"]) == (INNA, "REPRESENTED_BY", "company:global-records"))
    upsert(T["talents.csv"], "talent_id", INNA, management_agency_id="agency:wbt", label_id="company:global-records")

    # ── People and song credits only from the unreadable release / video description ──
    for r in T["people.csv"].rows:
        r["confidence"] = "UNVERIFIED"
    for r in E.rows:
        if r["entity_id"].startswith("person:"):
            r["confidence"] = "UNVERIFIED"
    for r in R.rows:
        if r["source_id"].startswith("person:"):
            r.update(confidence="UNVERIFIED", notes=UNVER)
    upsert(T["songs.csv"], "song_id", "song:inna-wizz-away", release_date=START, youtube_url=VIDEO, usage_in_campaign="campaign anthem",
           confidence="CONFIRMED")

    # ── Content ──
    for r in T["content.csv"].rows:
        r.update(publication_date=START, evidence_type="talent_post")

    # ── INNA's other brand work (verified) ──
    H = T["talent_brand_history.csv"]
    for r in H.rows:
        if r["talent_id"] == INNA and r["brand_id"] == "brand:lidl":
            r.update(campaign_name="Plusul care contează (Lidl Plus 5 years; McCann Worldgroup Romania)", start_date="2025-10-02",
                     evidence_url=LIDL, evidence_type="trade_press", confidence="CONFIRMED")
        if r["talent_id"] == INNA and r["brand_id"] == "brand:coca-cola":
            r.update(campaign_name="INNA Music Cans Album (Coca-Cola Zero Sugar; McCann Worldgroup Romania)", start_date=U,
                     evidence_url=EFFIE_CANS, evidence_type="award_credit", confidence="CONFIRMED")
        if r["talent_id"] == INNA and r["brand_id"] == "brand:wizz-air":
            r.update(partnership_type="campaign", campaign_name="Wizz Away – A Summer Anthem With a Boarding Pass",
                     start_date=START, end_date=U, overlaps_campaign_period="yes")
    drop(H, lambda r: r["talent_id"] == INNA and r["brand_id"] == "brand:samsung")
    H.rows.append(new_row(H, talent_id=INNA, brand_id="brand:samsung", brand_name="Samsung", brand_category="Electronics & telecom",
                          brand_subcategory="smartphones", partnership_type="campaign",
                          campaign_name="Bilet doar dus – A Christmas Song for Everyone Far From Home (MMB 2026 Bronze)",
                          start_date="2024-11-29", end_date="2024-12-31", is_competitor_of_campaign_brand="no", overlaps_campaign_period="no",
                          evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED"))
    upsert(E, "entity_id", "brand:samsung", name="Samsung", entity_type="Brand", category="Electronics & telecom",
           subcategory="smartphones", evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED")

    # ── Competitors: keep, but say what they are ──
    for r in T["competitor_campaigns.csv"].rows:
        r["notes"] = f"Price promotion, not a music campaign. {r.get('notes', '')}".strip()

    # ── Timeline ──
    TL = T["timeline.csv"]
    TL.rows = []
    for d, st, act, ids, desc, url in (
        (START, "CONFIRMED", "Song and music video released", f"{C};{INNA};song:inna-wizz-away",
         "'INNA - Wizz Away' on YouTube; Wizz Air press release the same day", VIDEO),
        ("2026-11-10", "CONFIRMED", "MMB Music x Brands Awards", f"{C};award:mmb-2026-silver-collab",
         "Silver, Best Artist × Brand Collaboration; shortlist in Best Live Music × Brand Experience", MMB),
        ("2026-11-12", "CONFIRMED", "Awards coverage", C, "Kiss FM article on the MMB winners", KISS),
    ):
        TL.rows.append(new_row(TL, date=d, date_status=st, activity=act, location="Romania", entity_ids=ids, description=desc, source_url=url))

    # ── Gaps ──
    G = T["gaps.csv"]
    for gap, eid, q, why, src in (
        ("Agency and crew credits", C, "Q5", "NGM Creative, Loops Production and the crew come only from the Wizz Air release, unreadable at re-check", "wizzair.com press release; video description"),
        ("Campaign mechanic ('boarding pass')", C, "Q4", "How the boarding-pass element worked is not documented in a readable source", "Wizz Air"),
        ("Video views and engagement", "content:youtube:wizz-away-official", "Q4", "YouTube page not readable; figures came from a search page", "YouTube Data API"),
        ("INNA × Banca Transilvania role", INNA, "Q2", "Bank blog not readable (403); only a third-party tracker", "Banca Transilvania"),
        ("Year of INNA Music Cans (Coca-Cola Zero Sugar)", INNA, "Q10", "Effie page gives no year", "effie.ro archive"),
    ):
        G.rows.append(new_row(G, gap=gap, entity_id=eid, graph_question=q, why_it_matters=why, suggested_source=src))

    # ── Sources (verified 2026-12-12) ──
    S = T["sources.csv"]
    for i, (title, url, pub, d, et, ev, conf) in enumerate((
        ("MMB Music x Brands Awards – Winners 2026", MMB, "Mastering the Music Business", "2026-11", "award_credit", "Silver (collab); shortlist (live); credit line; Samsung Bronze", "CONFIRMED"),
        ("MMB winners – Kiss FM", KISS, "Kiss FM", "2026-11-12", "news", "Silver for Wizz Away", "CONFIRMED"),
        ("INNA - Wizz Away (YouTube)", VIDEO, "YouTube", START, "talent_post", "Official video exists; details not readable", "CONFIRMED"),
        ("Wizz Air press release", WIZZ, "Wizz Air", START, "brand_site", "Not readable at re-check (HTTP 405)", "UNVERIFIED"),
        ("Lidl Plus campaign with INNA", LIDL, "Revista Biz", "2025-10-02", "trade_press", "Plusul care contează; McCann", "CONFIRMED"),
        ("INNA Music Cans Album", EFFIE_CANS, "Effie Romania", U, "award_credit", "Coca-Cola Zero Sugar; McCann", "CONFIRMED"),
    ), start=1):
        drop(S, lambda r: r.get("url") == url)
        S.rows.append(new_row(S, source_id=f"SRC-V{i:02d}", title=title, url=url, publisher=pub, publication_date=d,
                              evidence_type=et, evidence=ev, confidence=conf, related_entity_ids=C, last_verified=TODAY))

    save_tables(data, T)
    print("postprocess:", {k: v for k, v in summary.items() if k not in ("shape_repairs", "unresolved_ids")})
    print({n: len(t.rows) for n, t in sorted(T.items())})


if __name__ == "__main__":
    main()
