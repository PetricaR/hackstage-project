"""Curate GR22-BUZZHOUSE-S1: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-13).

    python data/campaigns/GR22-BUZZHOUSE-S1/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, prune_orphans, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "GR22-BUZZHOUSE-S1"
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


C, SAM, GR, WBT = "campaign:buzz-house-summer-2022-first-edition", "brand:samsung", "company:global-records", "agency:wbt"
ALIST = "https://www.alistmagazine.ro/lifestyle-category/buzz-house-un-concept-fresh-de-continut-pentru-devoratorii-de-tik-tok-si-nu-numai/"
SAMSUNG = "https://news.samsung.com/ro/samsung-prezinta-buzz-house-mai-mult-decat-o-casa-ci-un-intreg-ecosistem-de-produse-interconectate"
PEPSI = "https://www.iqads.ro/articol/60673/brandurile-pepsi-si-lay-s-au-facilitat-experienta-buzz-house-casa-in-care-mai"
PEPSI = next((r["url"] for r in T["sources.csv"].rows if "iqads.ro/articol/60673" in (r.get("url") or "")), PEPSI)
WLM = "https://www.welovemusic.ro/buzz-house-record-peste-asteptari-100-de-milioane-reach-pe-tik-tok/"
YT = "https://www.youtube.com/watch?v="
BIFA, EP5 = YT + "ONouv3GXFl0", YT + "XTkbVqzzlQE"
START, END = "2022-07-18", "2022-07-31"
CREATORS = ("talent:vlad-neamtu", "talent:denis-matros", "talent:jasmine-saraj", "talent:alexas-story", "talent:cezara-cristescu", "talent:claudisky")

# ── Removed: the 2023 edition's song 'Buzz Buzz' (Adi Istrate), the 2025 film's director, a duplicate person for BRomania (Matei Dima),
# a Lay's manager whose interview is not about Buzz House, representation rows sourced from an unrelated article or a listicle,
# a prize fund read from a playlist title, an empty competitor row ──
forget("talent:adi-istrate", "song:buzz-house-buzz-buzz", "person:florin-babei", "person:matei-dima", "person:alexandra-constantin", "agency:elite-media-united")
drop(T["content.csv"], lambda r: "szgwLQ-92cY" in (r.get("content_url") or ""))
drop(R, lambda r: r["relationship_type"] == "REPRESENTED_BY" and "tvmania.libertatea.ro/carlas" in (r.get("evidence_url") or ""))
drop(R, lambda r: r["relationship_type"] == "CLIENT_OF" and r["source_id"] == SAM)
drop(T["financials.csv"], lambda r: "music.youtube.com" in (r.get("source_url") or ""))
T["competitor_campaigns.csv"].rows = [r for r in T["competitor_campaigns.csv"].rows if r.get("brand_id") not in (U, "", None)]
for r in TA.rows:
    if r.get("management_agency_id") in ("agency:elite-media-united",):
        r["management_agency_id"] = U

# ── Campaign ──
upsert(E, "entity_id", C, description="Buzz House, first edition (18–31 Jul 2022): six TikTok creators lived in a villa on Lake Snagov equipped with Samsung "
       "SmartThings products, with daily content on TikTok, Instagram and YouTube, guest artists and the anthem 'BIFA'. A Global Records / Global Talent United "
       "project; partners Samsung, Lidl, Pepsi, Lay's, Banca Transilvania, Bioderma, SsangYong, Fresh, Splend'or, Tazz, Promenada", evidence_url=ALIST,
       evidence_type="news", confidence="CONFIRMED")
set_period(T, C, START, END)
for r in R.rows:
    if r["source_id"] == C and r["relationship_type"] == "FOR_BRAND":
        r.update(evidence_url=SAMSUNG if r["target_id"] == SAM else PEPSI if r["target_id"] in ("brand:pepsi", "brand:lays") else ALIST,
                 evidence_type="press_release" if r["target_id"] == SAM else "trade_press" if r["target_id"] in ("brand:pepsi", "brand:lays") else "news",
                 role="main partner (smart home)" if r["target_id"] == SAM else "partner", notes="Listed under 'Parteneri' (Alist Magazine)")
drop(R, lambda r: r["source_id"] == C and r["relationship_type"] == "RUN_BY")
set_rel(R, C, "RUN_BY", GR, role="organizer", campaign_id=C, valid_from=START, valid_to=END, evidence_url=ALIST, evidence_type="news", confidence="CONFIRMED",
        notes="'cel mai nou proiect marca Global Records'; Samsung: 'realizat în colaborare cu Global Records'")
drop(R, lambda r: r["relationship_type"] == "CREDITED_ON" and r["target_id"] == C)
set_rel(R, WBT, "CREDITED_ON", C, role="talent (as Global Talent United)", campaign_id=C, valid_from=START, valid_to=END, evidence_url=WLM, evidence_type="news",
        confidence="CONFIRMED", notes="'marca Global Talent United' (WBT's former name)")
set_rel(R, GR, "CREDITED_ON", C, role="music (anthem 'BIFA')", campaign_id=C, valid_from=START, valid_to=END, evidence_url=BIFA, evidence_type="platform",
        confidence="CONFIRMED", notes="(C) & (P) 2022 Global Records & Global Talent United")

# ── Creators and guests ──
for t in CREATORS:
    set_rel(R, t, "PARTICIPATED_IN", C, role="resident creator", properties="deliverables=TikTok content;episodes;anthem 'BIFA'", campaign_id=C, valid_from=START,
            valid_to=END, evidence_url=SAMSUNG, evidence_type="press_release", confidence="CONFIRMED")
    upsert(TA, "talent_id", t, evidence_url=ALIST, evidence_type="news", confidence="CONFIRMED")
GUESTS = {"talent:inna": ALIST, "talent:antonia": EP5, "talent:alex-velea": EP5, "talent:minelli": ALIST, "talent:alina-ceusan": ALIST, "talent:bromania": ALIST,
          "talent:nicole-cherry": WLM, "talent:graure": WLM, "talent:olivia-addams": WLM, "talent:carmen-grebenisan": WLM, "talent:larisa-iordache": EP5}
for t, src in GUESTS.items():
    set_rel(R, t, "PARTICIPATED_IN", C, role="guest", campaign_id=C, valid_from=START, valid_to=END, evidence_url=src,
            evidence_type="platform" if src == EP5 else "news", confidence="CONFIRMED")
upsert(TA, "talent_id", "talent:jorge", stage_name="Jorge", talent_type="artist", status="active", evidence_url=EP5, evidence_type="platform", confidence="CONFIRMED")
upsert(E, "entity_id", "talent:jorge", name="Jorge", entity_type="Talent", evidence_url=EP5, evidence_type="platform", confidence="CONFIRMED")
set_rel(R, "talent:jorge", "PARTICIPATED_IN", C, role="guest", properties="episode 5 (learned the 'BIFA' choreography)", campaign_id=C, valid_from=START, valid_to=END,
        evidence_url=EP5, evidence_type="platform", confidence="CONFIRMED")
for r in TA.rows:  # countries as market IDs
    if r.get("country") == "RO":
        r["country"] = "market:ro"

# ── Anthem 'BIFA' ──
upsert(T["songs.csv"], "song_id", "song:buzz-house-bifa", youtube_url=BIFA, usage_in_campaign="campaign anthem", release_date=START)
set_rel(R, "person:quick", "CREDITED_PERSON_ON", C, role="anthem producer / creative guidance", campaign_id=C, valid_from=START, valid_to=END, evidence_url=ALIST,
        evidence_type="news", confidence="CONFIRMED", notes="Credited by a resident creator; real name not stated")

# ── People ──
for r in P.rows:
    if r["person_id"] == "person:simona-panait":
        r.update(title="Marketing Director Samsung România & Bulgaria", evidence_url=SAMSUNG)
person("person:laurentiu-ion", "Laurențiu Ion", "Head of Digital & Media, PepsiCo România", "brand:pepsi", "brand lead (Pepsi, Lay's)", PEPSI, "trade_press")
set_rel(R, "person:simona-panait", "CREDITED_PERSON_ON", C, role="brand lead (Samsung)", campaign_id=C, evidence_url=SAMSUNG, evidence_type="press_release", confidence="CONFIRMED")

# ── Content ──
drop(T["content.csv"], lambda r: "oy_zp_TU-S4" in (r.get("content_url") or ""))
for r in T["content.csv"].rows:
    if "youtube.com" in r["content_url"]:
        r.update(account_id="account:youtube:buzzhouse", creator_id=C if "XTkbVqzzlQE" in r["content_url"] else GR, promotion_type="brand_owned")
upsert(T["accounts.csv"], "account_id", "account:youtube:buzzhouse", owner_id=C, platform="youtube", handle="BuZzHouse", metric_source="platform", evidence_url=BIFA)
for a in ("account:tiktok:buzzhousegeneration", "account:instagram:buzzhouse"):
    upsert(T["accounts.csv"], "account_id", a, platform=a.split(":")[1], evidence_url=ALIST)
for r in T["kpis.csv"].rows:
    if "welovemusic" in (r.get("source_url") or ""):
        r.update(confidence="CONFIRMED", measurement_period=f"{START}/{END}")
    if r["kpi"] == "House Followers":
        r.update(kpi="Combined followers of the residents", unit="followers")

# ── Timeline ──
set_timeline(T["timeline.csv"], (
    ("2022-07-15", "Project announced", "Romania", f"{C};{GR};{WBT}", "Six creators, guests and partners named", ALIST),
    (START, "Residents move in", "Snagov", f"{C};{SAM}", "Content on TikTok @buzzhousegeneration and Instagram @buzz.house; Samsung rewards promo 18–31 Jul", SAMSUNG),
    ("2022-07-20", "Daily YouTube episodes start", "YouTube", C, "Episodes on the official channel", ALIST),
    ("2022-07-25", "'BIFA' official video", "YouTube", "song:buzz-house-bifa", "BUZZ HOUSE - BIFA (Official Video)", BIFA),
    (END, "Last day in the house", "Snagov", C, "End of the first edition", WLM),
    ("2022-08-03", "Results published", "Romania", f"{C};{WBT}", "100M reach, 25M views, 28M views on #buzzhouse", WLM),
))
T["gaps.csv"].rows = [r for r in T["gaps.csv"].rows if "global-talent-united" not in (r.get("entity_id") or "")]
gap("Partner deliverables", C, "Q4", "Only Samsung and PepsiCo describe their role; the other nine partners are only listed", "Global Records")
T["sources.csv"].rows = []
set_sources(T["sources.csv"], C, TODAY, (
    ("BUZZ HOUSE – un concept fresh de conținut", ALIST, "Alist Magazine", "2022-07-15", "news", "Creators, guests, channels, partners", "CONFIRMED"),
    ("Samsung prezintă Buzz House", SAMSUNG, "Samsung Newsroom România", "2022-07", "press_release", "SmartThings house; creators' handles; promo 18–31 Jul", "CONFIRMED"),
    ("Pepsi și Lay's au facilitat experiența Buzz House", PEPSI, "IQads", "2022-08", "trade_press", "Partner role; Laurențiu Ion quote", "CONFIRMED"),
    ("Buzz House – 100 de milioane reach pe TikTok", WLM, "WeLoveMusic", "2022-08-03", "news", "Results; guests", "CONFIRMED"),
    ("BUZZ HOUSE – BIFA (Official Video)", BIFA, "YouTube (BuZzHouse)", "2022-07-25", "platform", "(C)&(P) Global Records & Global Talent United", "CONFIRMED"),
    ("Buzz House #5", EP5, "YouTube (BuZzHouse)", "2022-07-28", "platform", "Antonia, Alex Velea, Larisa Iordache, Jorge", "CONFIRMED"),
))
upsert(E, "entity_id", "market:ro", name="Romania", entity_type="Market")
drop(E, lambda r: r["entity_id"] in ("brand:UNKNOWN", "brand:unknown"))
finish()
