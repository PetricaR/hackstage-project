"""Curate GR19-LIDL-POEM: automatic post-processing, then manual fixes from a web re-check of the sources (2026-12-13).

    python data/campaigns/GR19-LIDL-POEM/research_run/curate_data.py
"""
import sys
from pathlib import Path

CAMPAIGN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAMPAIGN_DIR.parents[2] / "src"))

from services.kg_postprocess import (  # noqa: E402,F401
    U, drop, load_tables, new_row, postprocess, prune_orphans, save_tables, set_period, set_rel, set_sources, set_timeline, set_youtube, upsert,
)

KEY = "GR19-LIDL-POEM"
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


C, B, LIDL, TM, IR, GR = ("campaign:viata-de-familie-nu-e-cum-te-astepti-e-mai-tare", "brand:lidl", "company:lidl-discount-srl", "talent:the-motans",
                          "talent:irina-rimes", "company:global-records")
SMARK = "https://www.smark.ro/articol/46148/the-motans-si-irina-rimes-spun-povestea-din-noua-campanie-de-brand-lidl"
SPOT = "https://www.youtube.com/watch?v=NvglaTRTado"
VIDEO = "https://www.youtube.com/watch?v=6HCnT_NqrQI"
CONCERT = "https://www.youtube.com/watch?v=e_EQDYQ37gU"
ADEV = "https://adevarul.ro/showbiz/muzica/video-care-a-fost-cea-mai-ascultata-piesa-1973977.html"
VOQ = "https://voq.ro/muzica-romaneasca/irina-rimes-inna-the-motans-povesti-in-timp-lidl-anniversary/"
SI = next((r["url"] for r in T["sources.csv"].rows if "marketingmagazin.si" in (r.get("url") or "")), U)
NAS = "https://n-avemsange.ro/category/donation-news/evenimente/"
SONG = "song:the-motans-poem"
START = "2019-04-18"

# ── Removed: a Slovenian lyricist (another country's adaptation), a tracker-only Avon row, competitor campaigns from other years ──
forget("person:feri-lainscek")
drop(H, lambda r: "bookingagentinfo" in (r.get("evidence_url") or ""))
drop(T["competitor_campaigns.csv"], lambda r: not (r.get("start_date") or "").startswith("2019"))
drop(R, lambda r: r["relationship_type"] == "COMPETES_WITH" and r["source_id"] == "brand:kaufland")

# ── Campaign ──
upsert(E, "entity_id", C, description="Lidl Romania brand campaign 'Viața de familie nu e cum te aștepți. E mai tare' (18 Apr 2019): a manifesto spot "
       "about a couple becoming a family, with 'POEM' by The Motans feat. Irina Rimes (Global Records) as soundtrack", evidence_url=SMARK, evidence_type="trade_press",
       confidence="CONFIRMED")
set_period(T, C, START, U)
set_rel(R, C, "FOR_BRAND", B, role="main_sponsor", campaign_id=C, valid_from=START, evidence_url=SMARK, evidence_type="trade_press", confidence="CONFIRMED")
set_rel(R, GR, "CREDITED_ON", C, role="music (soundtrack)", campaign_id=C, valid_from=START, evidence_url=SMARK, evidence_type="trade_press", confidence="CONFIRMED",
        notes="'într-o producție Global Records'")
set_rel(R, "agency:golin-ketchum", "CREDITED_ON", C, role="pr", campaign_id=C, valid_from=START, evidence_url=SMARK, evidence_type="trade_press", confidence="CONFIRMED",
        notes="Issued the press release (SMARK Update, 18 Apr 2019)")
for t, role in ((TM, "soundtrack artist (Denis Roabeș)"), (IR, "soundtrack artist (featured)")):
    set_rel(R, t, "PARTICIPATED_IN", C, role=role, properties="deliverables=soundtrack 'POEM'", campaign_id=C, valid_from=START, evidence_url=SMARK,
            evidence_type="trade_press", confidence="CONFIRMED", notes="Song licensed as the spot's soundtrack; not in the spot as performers")
for r in R.rows:
    if r["target_id"] == SONG and r["relationship_type"] == "PERFORMS":
        r["role"] = {TM: "main; composer; lyricist", IR: "featured; composer; lyricist"}.get(r["source_id"], r["role"])
        r["valid_from"] = "2019-04-11"
upsert(T["songs.csv"], "song_id", SONG, release_date="2019-04-11", youtube_url=VIDEO, usage_in_campaign="soundtrack of the manifesto spot", evidence_url=VIDEO,
       evidence_type="platform", confidence="CONFIRMED",
       artist_ids_with_roles=f"{TM}=main;{IR}=featured;talent:sebastian-barac=composer;talent:marcel-botezan=composer")
for r in R.rows:
    if r["source_id"] == SONG and r["relationship_type"] == "USED_IN" and r["target_id"].startswith("content:"):
        r.update(evidence_url=SPOT)

# ── The song video credits belong to the song video, not to the Lidl spot ──
for r in R.rows:
    if r["relationship_type"] == "CREDITED_PERSON_ON" and r["target_id"].startswith("content:yt-the-motans-poem"):
        r.update(campaign_id=U, notes="Credit on the 'POEM' music video (Global Records), not on the Lidl spot")
    if r["source_id"] == "company:loops-production":
        r.update(campaign_id=U, notes="Producer of the 'POEM' music video")
for r in P.rows:
    if r["person_id"] in ("person:valeria-vdovii", "person:cristi-ochiu"):
        r["campaign_role"] = U

# ── The Motans Grand Concert (31 May 2019): Lidl thanked, not shown as part of this campaign ──
for r in R.rows:
    if r["target_id"] == "event:the-motans-grand-concert-2019" or r["source_id"] == "event:the-motans-grand-concert-2019":
        r.update(campaign_id=U)
        if r["relationship_type"] == "SPONSORS":
            r.update(evidence_url=CONCERT, evidence_type="platform", notes="'Mulțumiri speciale LIDL Romania, Electrica Furnizare și KISS FM' (concert video)")
drop(R, lambda r: r["source_id"] == "event:the-motans-grand-concert-2019" and r["relationship_type"] == "PART_OF_CAMPAIGN")
upsert(T["events.csv"], "event_id", "event:the-motans-grand-concert-2019", campaign_id=U, evidence_url=CONCERT, evidence_type="platform")

# ── KPIs: the song, not the spot ──
for r in T["kpis.csv"].rows:
    if "POEM" in r["kpi"] or r["kpi"].startswith(("Views on YouTube Official", "Peak Position")):
        r["kpi"] = r["kpi"] if "song" in r["kpi"] else f"{r['kpi']} – song 'POEM'"
    if r["kpi"].startswith("Peak Position on MediaForest"):
        r.update(kpi="Media Forest Summer Chart 2019 – song 'POEM'", measurement_period="summer 2019", source_url=ADEV)
    if r["kpi"].startswith("Peak Position on România Airplay"):
        r["confidence"] = "CORROBORATED"

# ── Brand history ──
for r in H.rows:
    if r["brand_id"] == "brand:google":
        r.update(campaign_name="#DateToDonate (N-avem SANGE?!, with Google Romania and Lidl)", start_date="2021-12", end_date="2021-12", partnership_type="campaign",
                 evidence_type="news", overlaps_campaign_period="no")
H.rows.append(new_row(H, talent_id=IR, brand_id="brand:google", brand_name="Google", brand_category="Technology", brand_subcategory="software", partnership_type="campaign",
                      campaign_name="#DateToDonate (N-avem SANGE?!, with Google Romania and Lidl)", start_date="2021-12", end_date="2021-12",
                      is_competitor_of_campaign_brand="no", overlaps_campaign_period="no", evidence_url=NAS, evidence_type="news", confidence="CONFIRMED"))
for r in R.rows:
    if r["relationship_type"] == "COLLABORATED_WITH" and "voq.ro" in (r.get("evidence_url") or ""):
        r.update(valid_from="2026-07", valid_to="2026-07", notes="'Povești în timp' mashup, Lidl 15 years campaign (July 2026)")
upsert(T["songs.csv"], "song_id", "song:lidl-povesti-in-timp-mashup", release_date="2026-07", usage_in_campaign="later Lidl campaign (15 years in Romania)")

# ── Timeline ──
set_timeline(T["timeline.csv"], (
    ("2019-04-11", "'POEM' released", "YouTube", f"{SONG};{TM};{IR};{GR}", "Official video on THE MOTANS Official; 1M views in 24 h", VIDEO),
    (START, "Campaign launch", "Romania", f"{C};{B};{TM};{IR}", "Manifesto spot with 'POEM' as soundtrack", SMARK),
    ("2019-05-31", "The Motans Grand Concert", "Arenele Romane, Bucharest", f"event:the-motans-grand-concert-2019;{TM};{IR}", "Lidl among the partners thanked", CONCERT),
    ("2019-10-01", "'POEM' passes 30M views", "online", SONG, "No. 1 in the Media Forest Summer Chart 2019; credited as the Lidl campaign soundtrack", ADEV),
    ("2021-10", "Slovenian version for Lidl Slovenia", "Slovenia", f"{SONG};{B}", "New Slovenian lyrics, released mid-October 2021", SI),
    ("2026-07-29", "'Povești în timp'", "Romania", f"song:lidl-povesti-in-timp-mashup;{B};{TM};{IR};talent:inna", "Mashup of 'Poem', '3 Inimi', 'Pentru că' for Lidl's 15 years", VOQ),
))
T["sources.csv"].rows = []
set_sources(T["sources.csv"], C, TODAY, (
    ("The Motans și Irina Rimes spun povestea din noua campanie de brand Lidl", SMARK, "SMARK (Golin Ketchum release)", START, "trade_press", "Campaign, soundtrack, song figures", "CONFIRMED"),
    ("Viata de familie nu este cum te astepti. E mai tare", SPOT, "YouTube (Lidl Romania)", START, "platform", "Manifesto spot", "CONFIRMED"),
    ("The Motans feat. Irina Rimes – POEM", VIDEO, "YouTube (THE MOTANS Official)", "2019-04-11", "platform", "Song credits and video crew", "CONFIRMED"),
    ("The Motans – Grand Concert Live @ Arenele Romane", CONCERT, "YouTube (Global Records)", "2019-07-25", "platform", "Thanks to Lidl, Electrica Furnizare, KISS FM", "CONFIRMED"),
    ("Cea mai ascultată piesă a verii", ADEV, "Adevărul", "2019-10-01", "news", "30M views; Media Forest summer no. 1; Lidl soundtrack", "CONFIRMED"),
    ("Povești în timp", VOQ, "VOQ", "2026-07-29", "news", "Lidl 15-year mashup", "CONFIRMED"),
))
finish()
