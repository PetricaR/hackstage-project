"""Audience reaction per campaign: read the comments on its YouTube videos and count what they say.

    PYTHONPATH=src .venv/bin/python pipelines/youtube/campaign_reaction.py --read-only   # only count comments
    PYTHONPATH=src .venv/bin/python pipelines/youtube/campaign_reaction.py               # classify and write

Needs YOUTUBE_API_KEY in .env (1 quota unit per 100 comments) and BigQuery access for AI.CLASSIFY. Videos are the
ones the graph links to the campaign. Comment texts stay in the client's local cache (var/, deleted after 30 days
as YouTube's terms ask) and go to BigQuery as query parameters, without author names. Only the counts are written,
to data/campaigns/<KEY>/data/reaction.json.

Left out before counting: comments by the channel itself, repeated texts, templated comments (see `templated`:
two Lidl videos have dozens built from the same English phrases) and all but the latest comment of each person
(one INNA fan wrote over a hundred). How many of each is in the file.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import UTC, datetime

from dotenv import load_dotenv

from services.youtube_discovery import YouTubeClient
from wbt_agent import config, facts
from wbt_agent.market import get_market

TEMPLATE_AUTHORS = 3  # a phrase this many people used word for word is a template, not a coincidence
TEMPLATE_WORDS = 6  # shorter comments ("love this song") repeat naturally
TEMPLATE_SHARE = 0.2  # below this share of a campaign's comments, shared phrases are a song title or a running joke
PAGES = 10  # at most 1,000 comment threads per video
LOCATION = "us-central1"
ENDPOINT = "gemini-3.8-flash"
VIDEO = re.compile(r"(?:watch\?v=|shorts/|youtu\.be/)([\w-]{11})(?![\w-])")
# Every comment gets one answer from each list. The video's title is given as context.
SQL = f"""
SELECT id,
  AI.CLASSIFY(('Comentariu la videoclipul "', title, '": ', text), categories => [
    ('pozitiv', 'laudă, entuziasm, susținere, afecțiune, emoji pozitive'),
    ('negativ', 'critică, dezamăgire, ironie răutăcioasă, plângere'),
    ('neutru', 'întrebare, informație, remarcă sau glumă fără o părere clară'),
    ('neclar', 'spam, reclamă sau text din care nu se înțelege nimic')], endpoint => '{ENDPOINT}') AS sentiment,
  AI.CLASSIFY(('Despre ce vorbește comentariul la videoclipul "', title, '": ', text), categories => [
    ('artist sau piesă', 'artistul, creatorul, actorii, piesa, vocea, muzica'),
    ('brand sau campanie', 'brandul, produsul, concursul, reclama, oferta'),
    ('altceva', 'orice altceva, sau nu se poate spune')], endpoint => '{ENDPOINT}') AS subject
FROM UNNEST(@rows)"""


def read_comments(client: YouTubeClient, vid: str) -> dict:
    got = client._get("videos", {"part": "snippet,statistics", "id": vid})["items"]
    if not got:
        return {"video": vid, "available": False, "texts": []}
    v, texts, token = got[0], [], None
    owner = v["snippet"]["channelId"]
    for _ in range(PAGES):
        d = client._get("commentThreads", {"part": "snippet", "videoId": vid, "maxResults": 100, "order": "time",
                                           "textFormat": "plainText", "pageToken": token})
        for it in d.get("items", []):
            s = it["snippet"]["topLevelComment"]["snippet"]
            author = (s.get("authorChannelId") or {}).get("value") or s.get("authorDisplayName") or ""
            if author != owner and (t := (s.get("textOriginal") or s.get("textDisplay") or "").strip()):
                texts.append((author, t))
        token = d.get("nextPageToken")
        if not token:
            break
    return {"video": vid, "available": True, "disabled": bool(d.get("comments_disabled")), "title": v["snippet"]["title"],
            "reported": int(v["statistics"].get("commentCount", 0)), "texts": texts, "truncated": bool(token)}


def campaign_videos() -> dict[str, list[str]]:
    m, out = get_market(), {}
    for cid in m.campaign_posts:
        key = m.campaigns[cid].get("campaign_key")
        vids = [x.group(1) for p in m.posts_of_campaign(cid) if p.platform == "youtube" and (x := VIDEO.search(p.url or ""))]
        if key and vids:
            out[key] = list(dict.fromkeys(vids))
    return out


def templated(comments: list[tuple[str, str]]) -> set[int]:
    """Positions of a campaign's comments that are put together from stock phrases: at least TEMPLATE_WORDS long,
    with most words inside 3-word phrases that TEMPLATE_AUTHORS different people used, and only when they make
    up TEMPLATE_SHARE of them all. It says the text is a template, not who posted it or why."""
    words = [re.findall(r"\w+", t.lower()) for _, t in comments]
    users = defaultdict(set)
    for (author, _), w in zip(comments, words, strict=True):
        for i in range(len(w) - 2):
            users[tuple(w[i:i + 3])].add(author)
    out = set()
    for n, w in enumerate(words):
        covered = {k for i in range(len(w) - 2) if len(users[tuple(w[i:i + 3])]) >= TEMPLATE_AUTHORS for k in range(i, i + 3)}
        if len(w) >= TEMPLATE_WORDS and len(covered) >= len(w) / 2:
            out.add(n)
    return out if len(out) >= TEMPLATE_SHARE * len(comments) else set()


def usable(videos: list[dict]) -> tuple[list[dict], dict[str, int]]:
    """One comment per person, without templates and repeats, and how many of each were dropped."""
    flat = [(v["title"], a, t) for v in videos for a, t in v["texts"]]
    fake = templated([(a, t) for _, a, t in flat])
    people, texts, rows = set(), set(), []
    dropped = Counter(template=len(fake), same_person=0, same_text=0)
    for n, (title, author, t) in enumerate(flat):
        if n in fake:
            continue
        k = " ".join(t.lower().split())
        if author in people:
            dropped["same_person"] += 1
        elif k in texts and len(k.split()) >= TEMPLATE_WORDS:
            dropped["same_text"] += 1
        else:
            people.add(author)
            texts.add(k)
            rows.append({"id": len(rows), "title": title, "text": t[:600]})
    return rows, dict(dropped)


def classify(rows: list[dict]) -> list[dict]:
    from google.cloud import bigquery

    client = bigquery.Client(project=config.BQ_PROJECT, location=LOCATION)
    types = {"id": "INT64", "title": "STRING", "text": "STRING"}
    param = bigquery.ArrayQueryParameter("rows", "STRUCT", [bigquery.StructQueryParameter(
        None, *[bigquery.ScalarQueryParameter(c, t, r[c]) for c, t in types.items()]) for r in rows])
    cfg = bigquery.QueryJobConfig(maximum_bytes_billed=config.BQ_MAX_BYTES, query_parameters=[param])
    return [dict(r) for r in client.query(SQL, job_config=cfg).result()]


def summary(videos: list[dict], rows: list[dict], labels: list[dict], dropped: dict[str, int]) -> dict:
    ok = [x for x in labels if x["sentiment"] and x["subject"]]
    clear = [x for x in ok if x["sentiment"] != "neclar"]
    counts = Counter(x["sentiment"] for x in clear)
    enough = len(clear) >= facts.MIN_COMMENTS
    out = {"status": "ok" if enough else "date_insuficiente", "n_comments": len(clear), "min": facts.MIN_COMMENTS,
           "unclear": len(ok) - len(clear), "unclassified": len(rows) - len(ok)}
    if enough:
        out |= {"counts": dict(counts), "shares": {k: round(counts[k] / len(clear), 3) for k in ("pozitiv", "neutru", "negativ")},
                "by_subject": {s: dict(Counter(x["sentiment"] for x in clear if x["subject"] == s)) for s in ("artist sau piesă", "brand sau campanie", "altceva")}}
    return out | {"dropped": dropped, "videos": [{k: v[k] for k in ("video", "reported", "disabled", "truncated")} | {"read": len(v["texts"])} for v in videos if v["available"]],
                  "unavailable": [v["video"] for v in videos if not v["available"]],
                  "method": f"AI.CLASSIFY ({ENDPOINT}) pe comentariile YouTube, un comentariu de persoană, fără răspunsuri, fără cele ale canalului și fără cele scrise după șablon",
                  "as_of": datetime.now(UTC).date().isoformat()}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--campaign", help="only this campaign key")
    ap.add_argument("--read-only", action="store_true", help="count the comments, classify and write nothing")
    args = ap.parse_args()
    load_dotenv(config.ROOT / ".env")
    client = YouTubeClient()
    client.purge()
    for key, vids in campaign_videos().items():
        if args.campaign and key != args.campaign:
            continue
        videos = [read_comments(client, v) for v in vids]
        rows, dropped = usable([v for v in videos if v["available"]])
        print(key, "videos", len(vids), "unavailable", sum(not v["available"] for v in videos), "disabled", sum(v.get("disabled", False) for v in videos),
              "reported", sum(v.get("reported", 0) for v in videos), "usable", len(rows), dropped, flush=True)
        if args.read_only:
            continue
        s = summary(videos, rows, classify(rows) if len(rows) >= facts.MIN_COMMENTS else [], dropped)
        if len(rows) < facts.MIN_COMMENTS:
            s |= {"n_comments": len(rows), "unclassified": 0}
        (config.CAMPAIGNS_DIR / key / "data" / "reaction.json").write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("   ", s["status"], s.get("shares"), s.get("by_subject"), "unclear", s["unclear"], "unclassified", s["unclassified"], flush=True)
    print("YouTube units used:", client.spent)


if __name__ == "__main__":
    main()
