"""Extra features for the AI.PREDICT comparison: timing, creator, text, geography and caption embeddings.

Only what is known before a post goes out. Likes, comments, shares and saves are left out (they come with the
views), and so are follower counts (we have today's, not the ones on the day of the post). The captions stand in
for the concept a campaign plan would have, so the text features show the most such a concept could bring.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import unicodedata
from functools import lru_cache

import numpy as np
from google.cloud import bigquery

from services import paths
from wbt_agent import config

EMBED_MODEL = "embeddinggemma-2"  # built into BigQuery: the text is not sent to another service
PCA_DIMS = 16
NEIGHBOURS = 15
BUCHAREST = (44.43, 26.10)

# Places named in the location tags and captions: pattern -> (country, lat, lon). Romanian forms included.
PLACES = {
    r"bucharest|bucuresti|bucurestiul\w*|herastrau|pipera|baneasa|padurile regale|palatul parlamentului|corinthia bucharest": ("RO", 44.43, 26.10),
    r"cluj|cluj-napoca|untold": ("RO", 46.77, 23.60), r"timisoara": ("RO", 45.75, 21.23), r"iasi": ("RO", 47.16, 27.59),
    r"brasov|poiana brasov": ("RO", 45.65, 25.60), r"sibiu": ("RO", 45.80, 24.15), r"zalau|salaj": ("RO", 47.19, 23.06),
    r"constanta|mamaia|costinesti|vama veche|neversea": ("RO", 44.18, 28.63), r"oradea": ("RO", 47.05, 21.93),
    r"craiova": ("RO", 44.33, 23.79), r"galati": ("RO", 45.44, 28.05), r"sinaia|busteni|predeal": ("RO", 45.35, 25.55),
    r"romania": ("RO", 45.94, 24.97),
    r"chisinau|moldova": ("MD", 47.01, 28.86), r"milan|milano": ("IT", 45.46, 9.19), r"imola": ("IT", 44.34, 11.71),
    r"roma|rome": ("IT", 41.90, 12.50), r"monza": ("IT", 45.58, 9.27), r"lamborghini museum": ("IT", 44.66, 11.13),
    r"italia|italy": ("IT", 42.50, 12.50), r"paris": ("FR", 48.86, 2.35), r"monaco": ("MC", 43.74, 7.42),
    r"south of france|les roches rouges|cannes|franta|france": ("FR", 43.50, 6.90),
    r"crete|creta": ("GR", 35.24, 24.81), r"athens|atena": ("GR", 37.98, 23.73), r"thasos": ("GR", 40.78, 24.71),
    r"grecia|greece|santorini|mykonos": ("GR", 37.50, 25.00), r"spa.francorchamps": ("BE", 50.44, 5.97),
    r"hungaroring|budapest|budapesta": ("HU", 47.50, 19.04), r"kyiv|kiev|ucraina|ukraine": ("UA", 50.45, 30.52),
    r"abu dhabi|yas marina|abudhabi\w*": ("AE", 24.47, 54.60), r"dubai": ("AE", 25.20, 55.27),
    r"izmir": ("TR", 38.42, 27.14), r"istanbul|turcia|turkey": ("TR", 41.01, 28.98), r"miami": ("US", 25.76, -80.19),
    r"new york": ("US", 40.71, -74.01), r"los angeles|hollywood": ("US", 34.05, -118.24), r"las vegas": ("US", 36.17, -115.14),
    r"london|londra": ("GB", 51.51, -0.13), r"crewe|silverstone": ("GB", 52.50, -1.80), r"barcelona": ("ES", 41.39, 2.17),
    r"madrid|spania|spain|ibiza": ("ES", 40.42, -3.70), r"viena|vienna|austria": ("AT", 48.21, 16.37),
    r"berlin|germania|germany": ("DE", 52.52, 13.40), r"amsterdam|zandvoort": ("NL", 52.37, 4.90), r"bali|waimarang": ("ID", -8.65, 115.20),
    r"thailanda|thailand|bangkok": ("TH", 13.76, 100.50), r"maldive|maldives": ("MV", 3.20, 73.22), r"japonia|japan|tokyo": ("JP", 35.68, 139.69),
    r"las palmas|tenerife": ("ES", 28.29, -16.63), r"bulgaria|sofia": ("BG", 42.70, 23.32), r"mexic|mexico": ("MX", 19.43, -99.13),
}
_PLACES = [(re.compile(rf"(?<!\w)(?:{p})(?!\w)"), v) for p, v in PLACES.items()]

GROUPS: dict[str, dict[str, str]] = {
    "timing": {"weekday": "INT64", "hour": "INT64", "log_duration": "FLOAT64", "gap_days": "INT64"},
    "creator": {"creator": "STRING", "niche": "STRING"},
    "text": {"caption_len": "INT64", "n_hashtags": "INT64", "n_mentions": "INT64", "emoji": "INT64", "question": "BOOL",
             "language": "STRING", "original_audio": "STRING", "coauthored": "BOOL"},
    "geo": {"geo_country": "STRING", "geo_km": "FLOAT64", "geo_tagged": "BOOL"},
    "embedding": {f"e{i}": "FLOAT64" for i in range(PCA_DIMS)},
    "similar": {"similar_lift": "FLOAT64", "similar_score": "FLOAT64"},
}
TYPES = {c: t for g in GROUPS.values() for c, t in g.items()}


def fold_text(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower().replace("ı", "i")) if unicodedata.category(c) != "Mn")


def place(text: str) -> tuple[str, float] | None:
    """(country, km from Bucharest) of the first known place that the text names."""
    t = re.sub(r"l.?or+e?al paris", "", fold_text(text))  # a brand, not a place
    hit = min(((m.start(), v) for rx, v in _PLACES if (m := rx.search(t))), default=None)
    if not hit:
        return None
    country, lat, lon = hit[1]
    a, b, c, d = map(math.radians, (*BUCHAREST, lat, lon))
    h = math.sin((c - a) / 2) ** 2 + math.cos(a) * math.cos(c) * math.sin((d - b) / 2) ** 2
    return country, round(2 * 6371 * math.asin(math.sqrt(h)))


def _short(url: str) -> str:
    return re.split(r"[/=]", url.rstrip("/"))[-1]


@lru_cache(maxsize=1)
def _raw() -> dict[str, dict]:
    """Location tag, sound and language from the saved scraper runs, which the graph does not carry."""
    out: dict[str, dict] = {}
    for f in sorted((paths.TALENTS / "raw").rglob("*.json")):
        if f.name in {"run_log.json", "comments.json", "manifest.json"}:
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        for x in (d.get("items") if isinstance(d, dict) else d) or []:
            if not isinstance(x, dict) or not (key := str(x.get("shortCode") or x.get("id") or "")):
                continue
            mi, mm = x.get("musicInfo") or {}, x.get("musicMeta") or {}
            own = mi.get("uses_original_audio", mm.get("musicOriginal"))
            out[key] = {"location": x.get("locationName") or "", "language": x.get("textLanguage") or "",
                        "original_audio": "unknown" if own is None else str(bool(own)).lower()}
    return out


@lru_cache(maxsize=1)
def _times() -> dict[str, str]:
    out = {}
    for f in (paths.TALENTS / "work" / "talents").glob("*/posts.csv"):
        with f.open(encoding="utf-8", newline="") as fh:
            out.update({_short(r["url"]): r["created_utc"] for r in csv.DictReader(fh) if len(r["created_utc"]) >= 13})
    return out


@lru_cache(maxsize=1)
def static() -> dict[str, dict]:
    """Per post id: every feature that does not depend on the split, and the caption."""
    with (paths.GRAPH / "kg/nodes/talent.csv").open(encoding="utf-8", newline="") as fh:
        niche = {r["entity_id"]: (r["topic_families"] or "unknown").split("|")[0] for r in csv.DictReader(fh)}
    with (paths.GRAPH / "kg/nodes/content.csv").open(encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["creator_id"].startswith("talent:")]
    out = {}
    for r in rows:
        key, cap = _short(r["url"]), r["caption"]
        raw, when = _raw().get(key, {}), _times().get(key, "")
        tag = raw.get("location", "")
        where = place(tag) or place(cap)
        out[r["entity_id"]] = {
            "caption": cap, "hour": int(when[11:13]) if when else -1,
            "log_duration": math.log1p(float(r["duration_s"] or 0)),
            "creator": r["creator_id"], "niche": niche.get(r["creator_id"], "unknown"),
            "caption_len": len(cap), "n_hashtags": cap.count("#"), "n_mentions": cap.count("@"),
            "emoji": sum(unicodedata.category(c) == "So" for c in cap), "question": "?" in cap,
            "language": raw.get("language") or "unknown", "original_audio": raw.get("original_audio", "unknown"),
            "coauthored": r["relation"] == "coauthor" or bool(r["coauthors"]),
            "geo_country": where[0] if where else "none", "geo_km": float(where[1]) if where else -1.0, "geo_tagged": bool(tag)}
    return out


def embeddings(client: bigquery.Client, texts: dict[str, str]) -> dict[str, np.ndarray]:
    """Caption embeddings from AI.EMBED, kept in a local cache so that a rerun pays only for new captions."""
    cache = config.BQ_CACHE_DIR / f"{EMBED_MODEL}.json"
    have = json.loads(cache.read_text()) if cache.exists() else {}
    key = {i: hashlib.sha256(t.encode()).hexdigest()[:24] for i, t in texts.items()}
    todo = {key[i]: t[:2000] for i, t in texts.items() if key[i] not in have and t.strip()}
    items = list(todo.items())
    for a in range(0, len(items), 500):
        cfg = bigquery.QueryJobConfig(maximum_bytes_billed=config.BQ_MAX_BYTES, query_parameters=[
            bigquery.ArrayQueryParameter("t", "STRUCT", [bigquery.StructQueryParameter(
                None, bigquery.ScalarQueryParameter("k", "STRING", k), bigquery.ScalarQueryParameter("c", "STRING", c)) for k, c in items[a:a + 500]])])
        sql = f"SELECT k, AI.EMBED(c, model => '{EMBED_MODEL}') AS e FROM UNNEST(@t)"
        for r in client.query(sql, job_config=cfg).result():
            if r["e"] and r["e"].get("result"):
                have[r["k"]] = [round(v, 5) for v in r["e"]["result"]]
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(have))
    dim = len(next(iter(have.values())))
    vec = {i: np.array(have.get(k) or [0.0] * dim) for i, k in key.items()}
    return {i: v / (np.linalg.norm(v) or 1) for i, v in vec.items()}


def enrich(fold: dict, vec: dict[str, np.ndarray]) -> dict:
    """The fold with every feature. PCA is fitted on the training posts, and a post's similar posts are earlier
    ones of the same creator: before it for training, before the cut for the test."""
    train, test = [[{**x, **{k: v for k, v in static()[x["_id"]].items() if k != "caption"}} for x in fold[s]] for s in ("train", "test")]
    T, E = np.array([vec[x["_id"]] for x in train]), np.array([vec[x["_id"]] for x in test])
    mean = T.mean(0)
    axes = np.linalg.svd(T - mean, full_matrices=False)[2][:PCA_DIMS]
    date_t, who = np.array([x["_date"] for x in train]), np.array([x["creator"] for x in train])
    plat, lift = np.array([x["platform"] for x in train]), np.array([x["label"] - x["log_median"] for x in train])
    for rows, M in ((train, T), (test, E)):
        for x, v, p in zip(rows, M, (M - mean) @ axes.T, strict=True):
            x.update({f"e{i}": float(p[i]) for i in range(PCA_DIMS)})
            past = (who == x["creator"]) & (plat == x["platform"]) & (date_t < min(x["_date"], fold["cut"]))
            x["weekday"] = x["_weekday"]
            x["gap_days"] = x["_gap"]
            x["similar_lift"], x["similar_score"] = 0.0, 0.0
            if past.sum() >= NEIGHBOURS:
                sim, y = T[past] @ v, lift[past]
                top = np.argsort(-sim)[:NEIGHBOURS]
                x["similar_lift"], x["similar_score"] = float(np.median(y[top])), float(sim[top].mean())
    return {"cut": fold["cut"], "train": train, "test": test}
