"""Curate MMB26-COKE-TWIST: automatic post-processing, then manual fixes from a web re-check
of primary sources (2026-12-12).

    python data/campaigns/MMB26-COKE-TWIST/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402
    U, drop, load_tables, new_row, postprocess, save_tables, set_rel, upsert,
)

KEY = "MMB26-COKE-TWIST"
C = "campaign:when-one-twist-isnt-enough"
R_ = "talent:rares-maris"
TODAY = "2026-12-12"
START = "2024-04-17"
MMB = "https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/"
INTERNETICS = "https://internetics.ro/news/view/Stiri-WINNERS___NOMINEES___INTERNETICS_2024_283.htm"
INTERNETICS_NOM = "https://internetics.ro/news/view/Stiri-INTERNETICS_2024___NOMINEES___11_NOVEMBER_2024_280.htm"
EFFIE = "https://effie.ro/wp-content/uploads/Finalisti-Effie-2025.pdf"
PRESS = "https://www.coca-cola.com/ro/ro/media-center/coca-cola-cu-gust-de-lamaie-si-coca-cola-cu-gust-de-lamaie-verde"
BIZ_LAUNCH = "https://www.revistabiz.ro/coca-cola-lanseaza-doua-noi-variante-racoritoare-cu-gust-de-lamaie-si-de-lamaie-verde/"
GR = "https://globalrecords.com/our-artists/rares/"
SIGNED = "https://virginradio.ro/rares-maris-este-castigatorul-talent-show-ului-one-true-singer-o-productie-hbo-max-realizata-in-colaborare-cu-global-records/"
SPOTIFY = "https://open.spotify.com/artist/6Lovpq3UamSOdAbcQAqbz9"
RARES_NOTE = ("Not named in the April 2024 launch materials or the Internetics 2024 credits; credited on the MMB 2026 entry. "
              "Start of his involvement unknown.")


def main() -> None:
    summary = postprocess(CAMPAIGN_DIR, KEY)
    data = CAMPAIGN_DIR / "data"
    T = load_tables(data)
    E, R = T["entities.csv"], T["relationships.csv"]

    # ── Campaign and period ──
    upsert(E, "entity_id", C, aliases="Când un twist nu e de ajuns; When one twist is not enough",
           subtype="product launch", description="Launch campaign for Coca-Cola cu gust de Lămâie and Coca-Cola cu gust de Lămâie Verde "
           "(500 ml and 2 l recycled PET, 330 ml can), from April 2024. Rareș is credited on the MMB 2026 entry.",
           country="Romania", category="Food & drink", subcategory="soft drinks", external_ids=f"campaign_key:{KEY}",
           evidence_url=PRESS, evidence_type="brand_site", confidence="CONFIRMED")
    for r in R.rows:
        if r["valid_from"] == "2024-04-18":
            r["valid_from"] = START

    # ── Rareș: role and period ──
    set_rel(R, R_, "PARTICIPATED_IN", C, role="featured_artist", properties=U, campaign_id=C, valid_from=U, valid_to="2026",
            evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED", notes=RARES_NOTE)
    set_rel(R, R_, "WORKED_WITH", "brand:coca-cola", role="campaign", properties="campaign=When one twist isn't enough",
            campaign_id=C, valid_from=U, valid_to="2026", evidence_url=MMB, evidence_type="award_credit", confidence="CONFIRMED",
            notes=RARES_NOTE)
    # Global Records is his label (SIGNED_TO); representation is WBT (from the graph). The label page names no manager.
    drop(R, lambda r: (r["source_id"], r["relationship_type"], r["target_id"]) == (R_, "REPRESENTED_BY", "company:global-records"))
    set_rel(R, R_, "SIGNED_TO", "company:global-records", role=U, properties=U, campaign_id=U, valid_from="2022-05-12", valid_to=U,
            evidence_url=GR, evidence_type="agency_portfolio", confidence="CONFIRMED",
            notes="Signed after winning One True Singer (May 2022)")
    H = T["talent_brand_history.csv"]
    for r in H.rows:
        if r["talent_id"] == R_ and r["campaign_name"] == "When one twist isn't enough":
            r.update(start_date=U, end_date="2026", overlaps_campaign_period="yes", evidence_url=MMB, evidence_type="award_credit")
        if r["talent_id"] == R_ and r["campaign_name"] == "Coca-Cola on Tour":
            r.update(start_date="2026-05-04", end_date="2026-07-15", overlaps_campaign_period="unknown",
                     evidence_url=MMB, evidence_type="award_credit")
    upsert(T["talents.csv"], "talent_id", R_, management_agency_id="agency:wbt", label_id="company:global-records",
           official_site=GR, evidence_url=GR, evidence_type="agency_portfolio", confidence="CONFIRMED")

    # ── Spotify account (ID from the label's artist page) ──
    A = T["accounts.csv"]
    old = next((r for r in A.rows if r["owner_id"] == R_ and r["platform"] == "spotify"), None)
    drop(A, lambda r: r["owner_id"] == R_ and r["platform"] == "spotify")
    A.rows.append(new_row(A, account_id="account:spotify:rares-maris", owner_id=R_, platform="spotify", handle="rareș",
                          url=SPOTIFY, platform_id="6Lovpq3UamSOdAbcQAqbz9", verified=U,
                          followers=(old or {}).get("followers", U), followers_observed_at=(old or {}).get("followers_observed_at", U),
                          metric_source=(old or {}).get("metric_source", U), evidence_url=GR))
    drop(R, lambda r: r["relationship_type"] == "HAS_ACCOUNT" and r["target_id"].startswith("account:spotify:"))
    set_rel(R, R_, "HAS_ACCOUNT", "account:spotify:rares-maris", properties="verified=UNKNOWN", campaign_id=U, valid_from=U,
            valid_to=U, evidence_url=GR, evidence_type="agency_portfolio", confidence="CONFIRMED")

    # ── Agencies and credits ──
    for a, role, url, et, note in (
        ("agency:vml-romania", "creative", INTERNETICS, "award_credit", "Author of the entry (Internetics 2024); credited on MMB 2026"),
        ("agency:essence-mediacom", "media", INTERNETICS, "award_credit", "Credited on Internetics 2024"),
        ("agency:ogilvy-romania", "social", INTERNETICS, "award_credit", "Senior Social Media Manager credited on Internetics 2024"),
        ("agency:wpp-media", "media", MMB, "award_credit", "Credited on MMB 2026"),
        ("company:global-records", "talent / music", MMB, "award_credit", "Credited on MMB 2026 (Rareș's label)"),
    ):
        set_rel(R, a, "CREDITED_ON", C, role=role, properties=U, campaign_id=C, valid_from=START, valid_to=U,
                evidence_url=url, evidence_type=et, confidence="CONFIRMED", notes=note)

    # ── Awards ──
    AW = T["awards.csv"]
    upsert(AW, "award_id", "award:mmb-2026-gold-artist-brand", level="Gold",
           credited_as_listed="Rares, The Coca-Cola Company, VML Romania, WPP Media, Global Records", source_url=MMB)
    upsert(AW, "award_id", "award:internetics-2024-nominee-fmcg", category="FMCG - Drinks", source_url=INTERNETICS)
    upsert(AW, "award_id", "award:effie-2025-finalist", level="Finalist (not verified: source PDF unreadable)")
    upsert(E, "entity_id", "award:effie-2025-finalist", confidence="UNVERIFIED")
    for r in R.rows:
        if r["relationship_type"] == "WON_AWARD" and r["target_id"] == "award:effie-2025-finalist":
            r.update(valid_from="2025", valid_to="2025", confidence="UNVERIFIED",
                     notes="Effie 2025 finalists PDF could not be read; not verified")
        if r["relationship_type"] == "WON_AWARD" and r["target_id"] == "award:internetics-2024-nominee-fmcg":
            r.update(valid_from="2024-11-11", valid_to="2024-11-25", evidence_url=INTERNETICS)

    # ── Timeline (campaign only) ──
    TL = T["timeline.csv"]
    TL.rows = []
    for d, st, act, loc, ids, desc, url in (
        ("2022-05-12", "CONFIRMED", "Rareș signs with Global Records", "Romania", f"{R_};company:global-records",
         "After winning One True Singer (context for the talent)", SIGNED),
        (START, "CONFIRMED", "Launch announced", "Romania", f"{C};brand:coca-cola",
         "Coca-Cola cu gust de Lămâie and Lămâie Verde, 'Când un twist nu e de ajuns', from April 2024", PRESS),
        ("2024-04-18", "CONFIRMED", "Trade press coverage", "Romania", C, "Revista Biz article on the launch", BIZ_LAUNCH),
        ("2024-11-11", "CONFIRMED", "Internetics 2024 nominees", "Romania", f"{C};award:internetics-2024-nominee-fmcg",
         "Nominated in FMCG - Drinks", INTERNETICS_NOM),
        ("2024-11-25", "CONFIRMED", "Internetics 2024 results", "Romania", "award:internetics-2024-nominee-fmcg",
         "Remained a nominee (no trophy)", INTERNETICS),
        ("2025", "ESTIMATED", "Effie 2025 finalist", "Romania", "award:effie-2025-finalist", "Not verified (PDF unreadable)", EFFIE),
        ("2026-11-10", "CONFIRMED", "MMB Music x Brands Awards", "Bucharest", f"{C};award:mmb-2026-gold-artist-brand",
         "Gold, Best Artist × Brand Collaboration", MMB),
    ):
        TL.rows.append(new_row(TL, date=d, date_status=st, activity=act, location=loc, entity_ids=ids, description=desc, source_url=url))

    # ── Content ──
    CT = T["content.csv"]
    CT.rows = [new_row(CT, content_id="content:web-coca-cola-lemon-lime-launch", platform="web", creator_id="brand:coca-cola",
                       content_url=PRESS, publication_date=START, format="article", brand_id="brand:coca-cola", campaign_id=C,
                       promotion_type="brand_owned", paid_label_visible="no", metrics_checked_at=TODAY, evidence_type="brand_site")]
    set_rel(R, "brand:coca-cola", "CREATED", "content:web-coca-cola-lemon-lime-launch", properties=U, campaign_id=C,
            valid_from=START, valid_to=START, evidence_url=PRESS, evidence_type="brand_site", confidence="CONFIRMED")

    # ── People: dual title for Iuliana Nedelcu ──
    P = T["people.csv"]
    upsert(P, "person_id", "person:iuliana-nedelcu",
           title="Marketing Director, Coca-Cola România (April 2024); Senior Director SEE (Internetics 2024)")

    # ── Remove the unspecific competitor row and context-only entities ──
    T["competitor_campaigns.csv"].rows = []
    drop(E, lambda r: r["entity_id"] in ("agency:leo-burnett", "agency:ddb-romania", "agency:tribal",
                                                  "event:mmb-music-x-brands-awards-2026"))

    # ── Gaps ──
    G = T["gaps.csv"]
    for gap, eid, q, why, src in (
        ("When Rareș joined the campaign", R_, "Q2", "Not in the 2024 launch or Internetics credits; only MMB 2026 credits him", "VML Romania; Global Records"),
        ("Campaign content (videos, posts with Rareș)", C, "Q4", "No content URL found; YouTube search not readable", "YouTube Data API; Rareș's accounts"),
        ("Effie 2025 finalist status", "award:effie-2025-finalist", "Q10", "Finalists PDF unreadable", "effie.ro"),
        ("Competitor campaigns in the same period", "brand:coca-cola", "Q5", "Only a vague 'Pepsi 2024' row was found; removed", "Internetics / Effie lists"),
        ("Campaign end date", C, "Q10", "Launch April 2024; end not published", "Coca-Cola România"),
    ):
        G.rows.append(new_row(G, gap=gap, entity_id=eid, graph_question=q, why_it_matters=why, suggested_source=src))

    # ── Sources (verified 2026-12-12) ──
    S = T["sources.csv"]
    for i, (title, url, pub, d, et, ev) in enumerate((
        ("MMB Music x Brands Awards – Winners 2026", MMB, "Mastering the Music Business", "2026-11", "award_credit", "Gold; credit line"),
        ("Internetics 2024 – Winners & Nominees", INTERNETICS, "Internetics", "2024-11-25", "award_credit", "Nominee FMCG - Drinks; full team credits"),
        ("Coca-Cola cu gust de lămâie și lămâie verde", PRESS, "Coca-Cola România", START, "brand_site", "Launch, products, creative idea, Iuliana Nedelcu"),
        ("Coca-Cola lansează două noi variante", BIZ_LAUNCH, "Revista Biz", "2024-04-18", "trade_press", "Launch coverage"),
        ("Rareș – Global Records", GR, "Global Records", U, "agency_portfolio", "Label artist page; Spotify ID; social links"),
    ), start=1):
        drop(S, lambda r: r.get("url") == url)
        S.rows.append(new_row(S, source_id=f"SRC-V{i:02d}", title=title, url=url, publisher=pub, publication_date=d,
                              evidence_type=et, evidence=ev, confidence="CONFIRMED", related_entity_ids=C, last_verified=TODAY))

    save_tables(data, T)
    print("postprocess:", {k: v for k, v in summary.items() if k not in ("shape_repairs", "unresolved_ids")})
    print({n: len(t.rows) for n, t in sorted(T.items())})


if __name__ == "__main__":
    main()
