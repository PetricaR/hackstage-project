#!/usr/bin/env python3
"""Campaign report prototype: what WBT talents did for one brand, with public YouTube numbers.

1. Reads the brand, its campaigns, festivals, credits, talents and every piece of evidence from the talent
   knowledge graph in BigQuery (talent_knowledge_graph + kg_evidence).
2. Fetches public numbers for every YouTube video: the YouTube Data API when YOUTUBE_API_KEY is set, else the
   public watch page. Baseline = median views of the channel's last uploads of the same format (Short or video),
   from the channel's public RSS feed.
3. Stores one row per piece of content in kg_content (MERGE on content_id) and renders a self-contained HTML
   report. Instagram numbers are not fetched: the report marks them as missing and lets the team type them in.

    .venv/bin/python scripts/campaign_report.py --brand brand:coca-cola --since 2025
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import statistics
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests
from google.cloud import bigquery

ROOT = Path(__file__).resolve().parents[2]  # repository root
DATA = ROOT / "data" / "graph_v1"
TEMPLATE = Path(os.environ.get("REPORT_TEMPLATE", Path(__file__).with_name("campaign_report_template.html")))
G = "talent_knowledge_graph"
UA = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}
YT_COOKIES = {"SOCS": "CAI", "CONSENT": "PENDING+987"}  # skip the EU consent interstitial
TALENT_CONTENT = {"disclosure_hashtag", "title+disclosure_hashtag", "social_post", "talent_post"}


def log(msg: str) -> None:
    print(f"[report] {msg}", file=sys.stderr, flush=True)


# ---------------------------------------------------------------------------------------------- BigQuery


def q(c: bigquery.Client, ds: str, sql: str, **params: Any) -> list[dict]:
    qp = []
    for k, v in params.items():
        if isinstance(v, list):
            qp.append(bigquery.ArrayQueryParameter(k, "STRING", v))
        elif isinstance(v, int):
            qp.append(bigquery.ScalarQueryParameter(k, "INT64", v))
        else:
            qp.append(bigquery.ScalarQueryParameter(k, "STRING", v))
    cfg = bigquery.QueryJobConfig(default_dataset=ds, query_parameters=qp)
    return [dict(r.items()) for r in c.query(sql, job_config=cfg).result()]


def read_graph(c: bigquery.Client, ds: str, brand: str, since: int) -> dict:
    b = q(c, ds, f"""GRAPH {G}
MATCH (b:Brand) WHERE b.entity_id = @brand
OPTIONAL MATCH (b)-[:IN_GROUP]->(g:BrandGroup)
RETURN b.entity_id AS id, b.name AS name, b.category AS category, b.subcategory AS subcategory, g.name AS grp""",
          brand=brand)  # fmt: skip
    if not b:
        raise SystemExit(f"brand {brand} not in the graph")
    campaigns = q(c, ds, f"""GRAPH {G}
MATCH (c:Campaign)-[:FOR_BRAND]->(b:Brand) WHERE b.entity_id = @brand AND (c.year IS NULL OR c.year >= @since)
RETURN c.entity_id AS id, c.name AS name, c.year AS year, c.period AS period, c.format AS format,
  c.recognition AS recognition, c.n_participants AS n_participants, c.n_brands AS n_brands""",
                  brand=brand, since=since)  # fmt: skip
    cids = [x["id"] for x in campaigns]
    # every evidence row about the brand or its campaigns
    ev = q(c, ds, """SELECT v.rel_id, v.subject_id, s.name AS subject, s.entity_type AS subject_type, v.predicate,
  v.object_id, o.name AS object, o.entity_type AS object_type, v.evidence_level, v.evidence_tier, v.evidence_type,
  v.role, v.platform, v.year, v.as_of, v.source_url, v.note
FROM kg_evidence v JOIN kg_entity s ON s.entity_id = v.subject_id JOIN kg_entity o ON o.entity_id = v.object_id
WHERE (v.object_id = @brand AND v.predicate = 'WORKED_WITH')
   OR v.object_id IN UNNEST(@cids) OR v.subject_id IN UNNEST(@cids)
   OR (v.subject_id = @brand AND v.predicate = 'CLIENT_OF')
ORDER BY v.year DESC, v.subject_id""", brand=brand, cids=cids or [""])  # fmt: skip
    ev = [r for r in ev if r["year"] is None or r["year"] >= since]
    tids = sorted({r["subject_id"] for r in ev if r["subject_type"] == "talent"})
    talents = q(c, ds, f"""SELECT * FROM GRAPH_TABLE({G}
  MATCH (t:Talent) WHERE t.entity_id IN UNNEST(@tids)
  RETURN t.entity_id AS id, t.name AS name, t.ig_network_handle AS ig_handle, t.ig_followers AS ig_followers,
    t.youtube_subscribers AS youtube_subscribers, t.tiktok_followers AS tiktok_followers, t.gtu_url AS gtu_url)""",
                tids=tids or [""])  # fmt: skip
    pics = q(c, ds, """SELECT l.entity_id, w.profile_pic FROM kg_wbt_link l JOIN wbt_talent w ON w.handle = l.wbt_handle
WHERE l.entity_id IN UNNEST(@tids)""", tids=tids or [""])  # fmt: skip
    accounts = q(c, ds, """SELECT entity_id, platform, handle, url, platform_id FROM kg_account
WHERE entity_id IN UNNEST(@tids) ORDER BY platform""", tids=tids or [""])  # fmt: skip
    pic = {r["entity_id"]: r["profile_pic"] for r in pics}
    acc: dict[str, list] = {}
    for a in accounts:
        acc.setdefault(a.pop("entity_id"), []).append(a)
    for t in talents:
        t["pic"] = pic.get(t["id"])
        t["accounts"] = acc.get(t["id"], [])
    return {"brand": b[0], "campaigns": campaigns, "evidence": ev, "talents": talents}


# ---------------------------------------------------------------------------------------------- YouTube

session = requests.Session()
session.headers.update(UA)
session.cookies.update(YT_COOKIES)


def yt_id(url: str) -> str | None:
    m = re.search(r"(?:v=|youtu\.be/|/shorts/)([\w-]{11})", url or "")
    return m.group(1) if m else None


def ig_code(url: str) -> str | None:
    m = re.search(r"instagram\.com/(?:p|reel)/([\w-]+)", url or "")
    return m.group(1) if m else None


def is_short(vid: str) -> bool:
    r = session.head(f"https://www.youtube.com/shorts/{vid}", allow_redirects=False, timeout=15)
    time.sleep(0.2)
    return r.status_code == 200


def video_api(vid: str, key: str) -> dict:
    r = session.get("https://www.googleapis.com/youtube/v3/videos", timeout=20,
                    params={"id": vid, "part": "snippet,statistics,contentDetails", "key": key})  # fmt: skip
    r.raise_for_status()
    it = r.json()["items"][0]
    st, sn = it["statistics"], it["snippet"]
    d = re.findall(r"(\d+)([HMS])", it["contentDetails"]["duration"])
    secs = sum(int(n) * {"H": 3600, "M": 60, "S": 1}[u] for n, u in d)
    return {"title": sn["title"], "channel_id": sn["channelId"], "channel": sn["channelTitle"],
            "published": sn["publishedAt"], "duration_s": secs, "views": int(st.get("viewCount", 0)),
            "likes": int(st["likeCount"]) if "likeCount" in st else None,
            "comments": int(st["commentCount"]) if "commentCount" in st else None, "source": "YouTube Data API"}  # fmt: skip


def video_page(vid: str) -> dict:
    t = session.get(f"https://www.youtube.com/watch?v={vid}&hl=en&gl=RO", timeout=25).text
    m = re.search(r"ytInitialPlayerResponse\s*=\s*(\{.+?\});(?:var|</script>)", t)
    pr = json.loads(m.group(1)) if m else {}
    vd = pr.get("videoDetails", {})
    mf = pr.get("microformat", {}).get("playerMicroformatRenderer", {})
    lk = re.search(r'"likeCount"\s*:\s*"?(\d+)', t)
    cm = re.search(r'"commentCount"\s*:\s*\{[^}]*"simpleText"\s*:\s*"([\d,]+)"', t)
    time.sleep(0.3)
    return {"title": vd.get("title"), "channel_id": vd.get("channelId"), "channel": vd.get("author"),
            "published": mf.get("publishDate"), "duration_s": int(vd.get("lengthSeconds") or 0),
            "views": int(vd["viewCount"]) if vd.get("viewCount") else None,
            "likes": int(lk.group(1)) if lk else None,
            "comments": int(cm.group(1).replace(",", "")) if cm else None, "source": "public YouTube page"}  # fmt: skip


_baseline: dict[str, list[tuple[str, int, bool]]] = {}


def channel_uploads(channel_id: str) -> list[tuple[str, int, bool]]:
    """(video id, views, is_short) for the channel's latest uploads, from the public RSS feed."""
    if channel_id not in _baseline:
        x = session.get(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}", timeout=20).text
        out = []
        for e in re.findall(r"<entry>(.*?)</entry>", x, re.S):
            vid = re.search(r"<yt:videoId>([\w-]{11})</yt:videoId>", e)
            views = re.search(r'<media:statistics views="(\d+)"', e)
            if vid and views:
                out.append((vid.group(1), int(views.group(1)), is_short(vid.group(1))))
        _baseline[channel_id] = out
    return _baseline[channel_id]


def thumb(vid: str) -> str | None:
    r = session.get(f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg", timeout=15)
    if r.ok and r.headers.get("content-type", "").startswith("image/jpeg"):
        return "data:image/jpeg;base64," + base64.b64encode(r.content).decode()
    return None


def youtube(vid: str) -> dict:
    key = os.environ.get("YOUTUBE_API_KEY")
    v = video_api(vid, key) if key else video_page(vid)
    v["is_short"] = is_short(vid)
    ups = [u for u in channel_uploads(v["channel_id"]) if u[0] != vid and u[2] == v["is_short"]] if v["channel_id"] else []
    v["baseline_n"] = len(ups)
    v["baseline_median_views"] = int(statistics.median(u[1] for u in ups)) if len(ups) >= 3 else None
    v["thumb"] = thumb(vid)
    return v


# ---------------------------------------------------------------------------------------------- content


def kind_of(r: dict) -> str:
    et = (r["evidence_type"] or "").lower()
    if et.startswith("agency_instagram"):
        return "agency"
    if et in ("award_or_press", "award_credits", "brand_site") or r["evidence_level"] in ("credited", "source"):
        return "press"
    if yt_id(r["source_url"]) or ig_code(r["source_url"]) or et in TALENT_CONTENT:
        return "talent"
    return "other"


def build_content(g: dict, fetch: bool) -> list[dict]:
    items: dict[str, dict] = {}
    camp_ids = {x["id"] for x in g["campaigns"]}
    for r in g["evidence"]:
        url = r["source_url"]
        if not url or r["subject_type"] != "talent" or kind_of(r) != "talent":
            continue
        vid, code = yt_id(url), ig_code(url)
        cid = f"youtube:{vid}" if vid else f"instagram:{code}" if code else url
        it = items.setdefault(cid, {
            "content_id": cid, "url": url, "platform": "YouTube" if vid else "Instagram" if code else r["platform"],
            "talent_id": r["subject_id"], "campaign_id": None, "year": r["year"],
            "evidence": [], "video_id": vid})  # fmt: skip
        if r["object_id"] in camp_ids:
            it["campaign_id"] = r["object_id"]
        it["evidence"].append({k: r[k] for k in ("evidence_level", "evidence_type", "role", "note")})
    out = list(items.values())
    for it in out:
        if fetch and it["video_id"]:
            log(f"YouTube {it['video_id']}")
            it.update(youtube(it["video_id"]))
    return out


def store(c: bigquery.Client, ds: str, brand: str, content: list[dict]) -> None:
    run_at = datetime.now(UTC).isoformat()
    rows = [{
        "content_id": x["content_id"], "url": x["url"], "platform": x["platform"], "talent_id": x["talent_id"],
        "brand_id": brand, "campaign_id": x["campaign_id"], "title": x.get("title"),
        "published_at": x.get("published"), "duration_s": x.get("duration_s"), "is_short": x.get("is_short"),
        "views": x.get("views"), "likes": x.get("likes"), "comments": x.get("comments"),
        "baseline_median_views": x.get("baseline_median_views"), "baseline_n": x.get("baseline_n"),
        "metrics_source": x.get("source"), "fetched_at": run_at} for x in content]  # fmt: skip
    schema = [bigquery.SchemaField(n, t) for n, t in [
        ("content_id", "STRING"), ("url", "STRING"), ("platform", "STRING"), ("talent_id", "STRING"),
        ("brand_id", "STRING"), ("campaign_id", "STRING"), ("title", "STRING"), ("published_at", "TIMESTAMP"),
        ("duration_s", "INT64"), ("is_short", "BOOL"), ("views", "INT64"), ("likes", "INT64"), ("comments", "INT64"),
        ("baseline_median_views", "INT64"), ("baseline_n", "INT64"), ("metrics_source", "STRING"),
        ("fetched_at", "TIMESTAMP")]]  # fmt: skip
    c.query(f"""CREATE TABLE IF NOT EXISTS `{ds}.kg_content` (
  content_id STRING NOT NULL, url STRING, platform STRING, talent_id STRING, brand_id STRING, campaign_id STRING,
  title STRING, published_at TIMESTAMP, duration_s INT64, is_short BOOL,
  views INT64, likes INT64, comments INT64,
  baseline_median_views INT64 OPTIONS(description = "median views of the channel's latest uploads of the same format"),
  baseline_n INT64, metrics_source STRING, fetched_at TIMESTAMP,
  PRIMARY KEY (content_id) NOT ENFORCED
) OPTIONS(description = 'Talent content promoting a brand, with the latest public metrics (scripts/campaign_report.py)')""").result()
    cfg = bigquery.LoadJobConfig(schema=schema, write_disposition="WRITE_TRUNCATE")
    c.load_table_from_json(rows, f"{ds}.kg_content_stage", job_config=cfg).result()
    c.query(f"""MERGE `{ds}.kg_content` T USING `{ds}.kg_content_stage` S ON T.content_id = S.content_id
WHEN MATCHED THEN UPDATE SET {", ".join(f"{f.name} = S.{f.name}" for f in schema[1:])}
WHEN NOT MATCHED THEN INSERT ROW""").result()
    log(f"kg_content: {len(rows)} rows merged")


# ---------------------------------------------------------------------------------------------- main


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", default="global-records-group-e-dev")
    p.add_argument("--dataset", default="warehouse_dev")
    p.add_argument("--brand", default="brand:coca-cola")
    p.add_argument("--since", type=int, default=2025, help="first year to include")
    p.add_argument("--out", help="output folder (default data/wbt/reports/<brand slug>)")
    p.add_argument("--no-fetch", action="store_true", help="skip YouTube, reuse the saved JSON")
    a = p.parse_args()
    ds = f"{a.project}.{a.dataset}"
    out = Path(a.out) if a.out else DATA / "wbt/reports" / a.brand.split(":", 1)[1]
    out.mkdir(parents=True, exist_ok=True)
    js = out / "report.json"
    if a.no_fetch:
        data = json.loads(js.read_text())
    else:
        location = bigquery.Client(project=a.project).get_dataset(ds).location
        c = bigquery.Client(project=a.project, location=location)
        g = read_graph(c, ds, a.brand, a.since)
        log(f"{g['brand']['name']}: {len(g['campaigns'])} campaigns, {len(g['evidence'])} evidence rows, "
            f"{len(g['talents'])} talents")  # fmt: skip
        content = build_content(g, fetch=True)
        store(c, ds, a.brand, content)
        data = {**g, "content": content, "since": a.since,
                "generated_at": datetime.now(UTC).isoformat(), "dataset": ds,
                "youtube_source": "YouTube Data API" if os.environ.get("YOUTUBE_API_KEY") else "public YouTube pages"}  # fmt: skip
        js.write_text(json.dumps(data, ensure_ascii=False, default=str, indent=1))
    html = TEMPLATE.read_text().replace("__DATA__", json.dumps(data, ensure_ascii=False, default=str).replace("</", "<\\/"))
    (out / "index.html").write_text(html)
    log(f"wrote {(out / 'index.html').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
