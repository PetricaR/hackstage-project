"""Instagram radar: the YouTube radar's flow on Instagram accounts.

  find → must-pass checks → fit score → recommendation (Semnează / Nu încă / Refuză) → watch.

Weights, tiers, checks and decisions are the ones in services/youtube_radar.py, and what does not depend on the platform is
imported from there. What differs, because Meta's official API differs:

- no search: the candidates come from services/instagram_leads.py;
- one account per call, against an hourly limit: accounts already on disk are used first, and a run that hits the limit
  returns what it has, marked `partial`;
- views exist for reels only (paid views included), so an account with too few reels is judged on likes + comments;
- other people's comments and the "paid partnership" label cannot be read: authenticity rests on figures alone, and
  unmarked collaborations are something to check, never a failed check;
- no country: an account counts as Romanian by the language of its bio and captions.

  PYTHONPATH=src python -m services.instagram_radar --category food --tier emergent   # one search
  PYTHONPATH=src python -m services.instagram_radar --warm 400                        # read ahead, waiting at Meta's limit
  PYTHONPATH=src python -m services.instagram_radar --weekly                          # re-read the watchlist
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import time
from collections import Counter
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import unquote

from services import instagram_leads
from services.instagram_discovery import (
    POSTS_READ,
    InstagramClient,
    InstagramError,
    MissingToken,
    RateLimited,
    TokenExpired,
    clean_handle,
)
from services.instagram_leads import BARE_RE, NOT_ACCOUNTS, Leads, company_names, graph_leads, is_company, search_leads
from services.youtube_radar import (
    DEEP_PROFILES,
    FAMILY_QUERIES,
    MIN_AGE,
    SAFETY_WORKERS,
    TIERS,
    WEIGHTS,
    Cancelled,  # noqa: F401  (raised by `progress`, caught by the routes)
    GraphIndex,
    _benchmarks,
    _finish,
    _public,
    _score,
    active_check,
    authenticity_check,
    cached_safety,
    category_fit,
    channel_detail,
    channel_stats,
    clamp,
    contacts_of,
    disclosure_check,
    families_of,
    fold,
    gemini_safety,
    growth_signal,
    lookalike_fit,
    median,
    parse_time,
    performance_signal,
    record_snapshot,
    resolve_families,
    romanian_share,
    roster_signal,
    safety_check,
    snapshot_history,
    subs_change,
    tier_of,
    tokens,
)

logger = logging.getLogger(__name__)

PLATFORM = "instagram"
DISCLAIMER = "Scoruri și verificări calculate de WBT din date publice Instagram, nu de Instagram."
WORDS = {"upload": "postare", "uploads": "postări", "uploads_the": "postările", "views": "vizualizări", "views_the": "Vizualizările",
         "viral": "o postare virală izolată, exclusă din creștere", "paid_unknown": "eticheta „Parteneriat plătit” nu e vizibilă în API ({n} postări comerciale)"}
WORDS_FEED = {**WORDS, "views": "interacțiuni", "views_the": "Interacțiunile"}
LABELS = ("Feed", "Reels")
MIN_POSTS = 8  # growth compares at least 4 posts with the 4 before them
# What earns the full mark, by tier: about twice the median of the 59 accounts read on 2026-12-13
# (reels views / followers 39%, 31%, 12%; reels engagement 3.1%, 2.2%, 1.7%; feed interactions / followers 2.9%, 1.4%, 0.6%).
REEL_REFS = {"emergent": (0.80, 0.06), "mid": (0.60, 0.045), "mare": (0.25, 0.035)}
FEED_REFS = {"emergent": 0.06, "mid": 0.03, "mare": 0.012}
USAGE_STOP = 95  # percent of Meta's hourly limit: past it, a search stops starting new reads
MAX_CACHED = 400  # accounts already on disk that one search looks at
TRIAGE = 150  # candidates per search whose username is sorted into person / company
BUSINESS_RE = re.compile(r"(magazin online|shop online|online shop|online store|showroom|livrare (?:gratuita|in toata|rapida)|rezervari|pagina oficiala a|"
                         r"official (?:page|account) of|brand romanesc|producator|post(?:ul)? tv|agentie|\bagency\b|\bs\.?r\.?l\b|suntem (?:o|un|cea|cel)\b|deschis (?:zilnic|de)|program:)")
RO_PLACE_RE = re.compile(r"🇷🇴|\b(?:romania|romanian|bucuresti|bucharest|cluj|timisoara|iasi|constanta|brasov|sibiu|oradea|craiova|chisinau|moldova)\b|\.ro\b")
RO_LETTERS_RE = re.compile(r"[ășțţ]", re.I)  # letters no other language of these accounts has
COUNTRY_RE = re.compile(r"([a-z]{3,})(romania)\b", re.I)
LINK_RE = re.compile(r"instagram\.com/(?:stories/)?([A-Za-z0-9._]{1,30})", re.I)


# ------------------------------------------------------------------------------------------------ posts

def post_record(p: dict) -> dict:
    """One post in the shape of youtube_radar.video_record: `short` = a reel."""
    caption = p.get("caption") or ""
    first = next((line.strip() for line in caption.splitlines() if line.strip()), "")
    return {"id": p["id"], "url": p.get("url"), "title": (first[:90].rsplit(" ", 1)[0] + "…" if len(first) > 90 else first) or "Postare fără text",
            "description": caption[:5000], "published": p.get("published") or "", "views": p.get("views"), "likes": p.get("likes"),
            "comments": p.get("comments"), "duration_s": None, "short": p.get("type") == "REELS", "paid": None}


def interactions(v: dict) -> int | None:
    """Likes + comments; None when the likes are hidden, never 0."""
    return None if v["likes"] is None else v["likes"] + (v["comments"] or 0)


def brand_text(v: dict) -> str:
    """The caption, plus its handles written as words: `omv_romania` → `omv romania`, `lidlromania` → `lidl romania`."""
    t = v["description"]
    split = BARE_RE.sub(lambda m: re.sub(r"[._]+", " ", m.group(0)), t)
    return t + "\n" + COUNTRY_RE.sub(r"\1 \2", split)


def judged_on_reels(posts: list[dict], now: datetime) -> bool:
    """Reels have views, so they come first; an account with too few of them is judged on likes + comments."""
    def ready(short: bool, value: Callable[[dict], Any]) -> int:
        return sum(v["short"] == short and value(v) is not None and (t := parse_time(v["published"])) is not None and now - t >= MIN_AGE[short] for v in posts)

    reels, feed = ready(True, lambda v: v["views"]), ready(False, interactions)
    return reels >= MIN_POSTS or reels >= feed


def performance(posts: list[dict], followers: int | None, now: datetime, reels: bool) -> dict:
    tier = tier_of(followers) or "emergent"
    if reels:
        return performance_signal(posts, followers, now, True, REEL_REFS[tier]) | {"basis": "views", "interactions_median": None}
    vs = [x for v in posts if not v["short"] and (x := interactions(v)) is not None and (t := parse_time(v["published"])) and now - t >= MIN_AGE[False]][:15]
    med = median(vs)
    eng = med / followers if med is not None and followers else None
    return {"views_median": None, "views_per_sub": None, "engagement": round(eng, 4) if eng is not None else None,
            "score": round(clamp(eng / FEED_REFS[tier]), 3) if eng is not None else None, "basis": "interactions",
            "interactions_median": int(med) if med is not None else None}


# ------------------------------------------------------------------------------------------------ who it is

def match(gi: GraphIndex, handle: str, contacts: dict) -> dict | None:
    """The graph's talent behind an account. A company's account is not a match."""
    for key, how in ((f"ig:{handle}", "handle Instagram"), (f"ti:{(contacts.get('tiktok') or '').lower()}", "TikTok")):
        tid = gi.by_handle.get(key)
        if tid and (gi.kg.nodes.get(tid) or {}).get("type") == "talent":
            return {"talent_id": tid, "how": how}
    return None


def bio_agency(gi: GraphIndex, bio: str) -> str | None:
    """The talent agency a bio names through its account or its email domain (`ingrid@wbt.ro`)."""
    from wbt_agent.kg import WBT

    f = fold(bio)
    if re.search(r"@wbt\.ro\b", f) or any(f"@{h}" in f for h in instagram_leads.WBT_HANDLES):
        return WBT
    said = {re.sub(r"[^a-z0-9]", "", x) for x in re.findall(r"@([a-z0-9][a-z0-9._-]+)", f)}
    for key, owner in gi.by_handle.items():
        if key.startswith("ig:") and str(owner).startswith("agency:") and re.sub(r"[^a-z0-9]", "", key[3:]) in said:
            return owner
    for aid in {a for xs in gi.agency_of.values() for a in xs if str(a).startswith("agency:") and a != WBT}:
        name = re.sub(r"[^a-z0-9]", "", fold(gi.kg.name(aid)))
        if len(name) >= 6 and any(x.startswith(name) for x in said):
            return aid
    return None


def agency_status(gi: GraphIndex, talent_id: str | None, bio: str) -> dict:
    from wbt_agent.kg import WBT

    known = gi.agency_status(talent_id)
    if known["status"] in ("wbt", "competitor"):
        return known
    aid = bio_agency(gi, bio)
    if not aid:
        return known
    if aid == WBT:
        return {"status": "wbt", "label": "La WBT (după bio)", "agencies": [aid]}
    return {"status": "competitor", "label": f"La concurență ({gi.kg.name(aid)}, după bio)", "agencies": [aid]}


def is_romanian(acc: dict, posts: list[dict]) -> bool:
    """Romanian creators often write in English here, so a place in the bio or a couple of Romanian captions is enough."""
    if RO_PLACE_RE.search(fold(acc.get("biography") or "")) or sum(bool(RO_LETTERS_RE.search(v["description"])) for v in posts) >= 2:
        return True
    texts = [acc.get("biography") or "", *[v["description"] for v in posts[:20]]]
    return romanian_share([t for t in texts if len(re.findall(r"[^\W\d_]{2,}", t)) >= 3]) >= 0.3


# ------------------------------------------------------------------------------------------------ the profile

def _posts(acc: dict) -> list[dict]:
    return sorted((post_record(p) for p in acc["posts"]), key=lambda v: v["published"], reverse=True)


def _as_channel(acc: dict) -> dict:
    """The account as the shared functions expect a channel."""
    return {"id": acc["handle"], "snippet": {"title": acc.get("name") or acc["handle"], "description": acc.get("biography") or ""},
            "statistics": {"videoCount": acc.get("posts_total")}}


def _cand_tokens(acc: dict, posts: list[dict]) -> set[str]:
    return tokens(" ".join([acc.get("biography") or "", *[v["description"] for v in posts[:20]]]))


def _families(acc: dict, posts: list[dict]) -> Counter:
    return families_of(_as_channel(acc), [{"title": v["description"][:300]} for v in posts[:20]])


def _profile(kg, gi: GraphIndex, acc: dict, posts: list[dict], now: datetime, *, model: dict | None = None, fit_fams: Iterable[str] = (),
             query: str | None = None, bid: str | None = None) -> dict[str, Any]:
    """Everything about one account that needs no model. Same keys as youtube_radar._profile; `_` keys are not for the UI."""
    handle, followers, bio = acc["handle"].lower(), acc.get("followers"), acc.get("biography") or ""
    fit_fams = list(fit_fams)
    reels = judged_on_reels(posts, now)
    # Likes + comments stand in for the views of an account without reels.
    metric = posts if reels else [{**v, "short": False, "views": interactions(v)} for v in posts]
    contacts = contacts_of(f"{bio}\n{acc.get('website') or ''}")
    contacts["instagram"] = handle
    found = match(gi, handle, contacts)
    tid = (found or {}).get("talent_id")
    fam, cand_tokens = _families(acc, posts), _cand_tokens(acc, posts)
    growth = growth_signal(metric, now, reels, POSTS_READ) | {"metric": "views" if reels else "interactions"}
    perf = performance(posts, followers, now, reels)
    disc = disclosure_check(posts, gi, kg.ref_year, max_status="yellow", text_of=brand_text)
    if model:
        fit = lookalike_fit(cand_tokens, fam, model, reels)
    elif fit_fams:
        fit = category_fit(fam, fit_fams)
    elif query and (qt := tokens(query)):
        fit = round(clamp(sum(bool(tokens(v["description"]) & qt) for v in posts[:20]) / max(1, min(20, len(posts))) * 2), 3)
    else:
        fit = None
    roster = roster_signal(gi, fam, cand_tokens, tier_of(followers))
    brands = list(dict.fromkeys(x["brand_id"] for x in disc["brand_years"]))
    commercial = None
    if disc["commercial"]:
        commercial = round(0.45 * clamp(disc["commercial"] / 5) + 0.15 * clamp(len(brands) / 3) + 0.4 * (disc["marked_ratio"] or 0), 3)
    conflict = []
    if bid:
        comp = set(kg.competitors(bid))
        conflict = [{"brand_id": b, "brand": kg.name(b)} for b in sorted(disc["_recent_brands"] & comp)]
    agency = agency_status(gi, tid, bio)
    stats = channel_stats(_as_channel(acc), metric, now, reels, POSTS_READ)
    stats["shorts_share"] = round(sum(v["short"] for v in posts) / len(posts), 2) if posts else None  # `metric` hides the reels of a feed account
    return {
        "platform": PLATFORM, "channel_id": handle, "name": acc.get("name") or handle, "handle": f"@{handle}", "url": f"https://www.instagram.com/{handle}/",
        "avatar": acc.get("avatar"), "country": None, "subs": followers, "tier": tier_of(followers), "format": LABELS[reels], "videos_read": len(posts),
        "growth": growth, "performance": perf, "stats": stats, "families": [f for f, _ in fam.most_common(3)],
        "brands": [{"id": b, "name": kg.name(b)} for b in brands[:8]], "conflict": conflict, "contacts": contacts,
        "graph_match": ({**found, "name": kg.name(tid)} if found else None), "roster": roster, "is_wbt": agency["status"] == "wbt",
        "_checks": {"active": active_check(growth["last_upload_days"], growth["cadence_per_month"], WORDS), "disclosure": _public(disc), "agency": agency},
        "_components": {"growth": growth["score"], "fit": fit, "performance": perf["score"], "commercial": commercial, "roster": roster["score"]},
        "_vids": posts, "_collabs": disc["_collabs"], "_words": WORDS if reels else WORDS_FEED, "_bio": bio,
    }


def _rate(c: dict, mode: str, auth: dict | None, safety: dict | None, weights: dict[str, float] | None = None) -> None:
    _score(c, mode, auth, safety, weights, c["_words"])


def _typical(c: dict) -> int | None:
    p = c["performance"]
    return p["views_median"] if p["basis"] == "views" else p["interactions_median"]


def _deep_checks(c: dict, client: InstagramClient, tier_eng: float | None, now: datetime) -> list[str]:
    """Authenticity and the snapshot of this read. Returns the texts the brand-safety check reads."""
    at = parse_time(c.get("read_at")) or now  # a cached read must not count as a second, later one
    root = client.cache_dir
    seen = snapshot_history(c["channel_id"], now, root)
    jump = None
    if not any(s["at"] == at.isoformat() for s in seen):
        jump = record_snapshot(c["channel_id"], c["subs"], _typical(c), at, root, ("Urmăritori", f"{c['_words']['views']} tipice"))
    auth = authenticity_check(c["performance"], tier_eng, c["subs"], None, jump)
    if auth["status"] != "unknown":
        auth["label"] = auth["label"].replace("(estimare)", "(estimare, fără comentarii: API-ul nu le dă)")
    c["_checks"]["authenticity"] = auth
    c["snapshots"] = snapshot_history(c["channel_id"], now, root)
    c["stats"]["subs_change"] = subs_change(c["snapshots"], now)
    return [t for t in [c["_bio"], *[v["description"][:600] for v in c["_vids"][:12]]] if t.strip()]


# ------------------------------------------------------------------------------------------------ the run

def roster_accounts(kg, gi: GraphIndex) -> dict[str, str]:
    """username → WBT talent, for every Instagram account the graph knows."""
    return {k[3:]: tid for k, tid in gi.by_handle.items() if k.startswith("ig:") and tid in kg.wbt_roster}


def _model_profile(client: InstagramClient, kg, gi: GraphIndex, like: str) -> dict:
    tid = kg.resolve(like, "talent")
    if not tid:
        raise InstagramError(f"Nu găsesc talentul „{like}” în graf.")
    handles = [k[3:] for k, t in gi.by_handle.items() if t == tid and k.startswith("ig:")]
    if not handles:
        raise InstagramError(f"{kg.name(tid)} nu are un cont Instagram cunoscut în graf.")
    acc = next((a for h in handles if (a := client.profile(h))), None)
    if not acc:
        raise InstagramError(f"Contul Instagram al lui {kg.name(tid)} nu poate fi citit prin API (cont personal sau restricționat).")
    posts = _posts(acc)
    terms = [w for w, _ in Counter(w for v in posts for w in tokens(v["description"])).most_common(6)]
    return {"talent_id": tid, "name": kg.name(tid), "channel_id": acc["handle"].lower(), "families": _families(acc, posts), "tokens": _cand_tokens(acc, posts),
            "short": judged_on_reels(posts, client.clock()), "terms": terms, "subs": acc.get("followers")}


def _ranked(kg, gi: GraphIndex, client: InstagramClient, leads: Leads, fit_fams: list[str], *, include_wbt: bool, excluded: Counter,
            kinds_fn: Callable | None) -> tuple[list[str], list[str]]:
    """(accounts already on disk, accounts to read), the best supported first. Known companies and WBT's own are left out."""
    names = company_names(kg)
    fams = set(fit_fams)

    def weight(h: str) -> tuple:
        lead = leads.found[h]
        asked = any(s.startswith("Găsit pe Google") for s in lead["sources"])
        near = bool(fams) and any(fams & set(kg.props(t).get("topic_families") or []) for t in lead["by"])
        return (-asked, -near, -len(lead["by"]), -lead["n"], h)

    disk, fresh = [], []
    for h in sorted(leads.found, key=weight):
        tid = gi.by_handle.get(f"ig:{h}")
        if tid in kg.wbt_roster and not include_wbt:
            excluded["wbt"] += 1
        elif (tid and (kg.nodes.get(tid) or {}).get("type") != "talent") or (not tid and is_company(h, names)):
            excluded["business"] += 1
        else:
            (disk if client.is_cached(h) else fresh).append(h)
    if kinds_fn and fresh:
        head = fresh[:TRIAGE]
        kind = kinds_fn(head, client)
        out = [h for h in head if kind.get(h) == "firma"]
        foreign = [h for h in head if kind.get(h) == "strain"]
        excluded["business"] += len(out)
        excluded["language"] += len(foreign)
        fresh = sorted((h for h in head if h not in {*out, *foreign}), key=lambda h: kind.get(h) != "creator") + fresh[TRIAGE:]
    return disk[:MAX_CACHED], fresh


def radar(
    kg,
    client: InstagramClient | None = None,
    mode: str = "recruit",
    category: str | None = None,
    query: str | None = None,
    like: str | None = None,
    tier: str | None = None,
    brand: str | None = None,
    k: int = 10,
    source: str = "both",
    safety_fn: Callable[[list[str]], list[dict] | None] | None | str = "auto",
    include_wbt: bool = False,
    max_queries: int = 3,
    channel_ids: Iterable[str] | None = None,
    max_deep: int = DEEP_PROFILES,
    weights: dict[str, float] | None = None,
    progress: Callable[[str, int, int], None] | None = None,
    search_fn: Callable[[str], str | None] | str = "auto",
    kinds_fn: Callable | None | str = "auto",
) -> dict[str, Any]:
    """One scouting run, with the arguments, stages and result of youtube_radar.radar.

    `max_deep` caps the accounts read from Meta now; accounts already on disk cost nothing and come on top of it.
    """
    client = client or InstagramClient()
    if safety_fn == "auto":
        safety_fn = cached_safety(client, gemini_safety)  # looked up now, so tests can replace it
    search_fn = instagram_leads.gemini_search if search_fn == "auto" else search_fn
    kinds_fn = instagram_leads.kinds if kinds_fn == "auto" else kinds_fn
    step = progress or (lambda *_: None)
    now = client.clock()
    calls = client.calls
    gi = GraphIndex(kg)
    cat, fit_fams = resolve_families(kg, category)
    bid = kg.resolve(brand, "brand") if brand else None
    if bid and not fit_fams:
        cat, fit_fams = resolve_families(kg, kg.props(bid).get("category"))
    model = _model_profile(client, kg, gi, like) if like else None

    # 1. Candidates: Google Search for the theme, and who the saved data points to.
    queries: list[str] = []
    if query:
        queries.append(query)
    if model:
        queries.append(" ".join(model["terms"][:2]) or model["name"])
    for f in fit_fams[:2]:
        queries += FAMILY_QUERIES.get(f, [])[:2]
    queries = list(dict.fromkeys(q for q in queries if q))[:max_queries] or ["vlog românia", "rețete"]
    leads = Leads()
    if channel_ids is not None:  # a given list (backtest): no discovery
        source, kinds_fn = "given", None
        for h in channel_ids:
            leads.add(h, "Listă dată")
    if source in ("graph", "both"):
        step("find", 0, len(queries) + 1)
        leads = graph_leads(gi, client, model["channel_id"] if model else None)
        if model:  # few accounts are tied to one talent: whoever is already on disk is compared with the model too
            for h, lead in graph_leads(gi, client).found.items():
                if client.is_cached(h):
                    leads.found.setdefault(h, lead)
    if source in ("search", "both"):
        step("find", 1, len(queries) + 1)
        with ThreadPoolExecutor(max_queries) as pool:
            found = [Leads() for _ in queries]
            list(pool.map(lambda x: search_leads(x[0], client, x[1], tier, search_fn), zip(found, queries)))
        for got in found:
            for h, lead in got.found.items():
                for s in lead["sources"]:
                    leads.add(h, s)
    if model:
        leads.found.pop(model["channel_id"], None)
    excluded: Counter = Counter()
    disk, fresh = _ranked(kg, gi, client, leads, fit_fams, include_wbt=include_wbt, excluded=excluded, kinds_fn=kinds_fn)
    fresh = fresh[:max_deep]

    # 2. Read them. Size and language are known only after the read: the API has no cheaper look.
    lo, hi = TIERS.get(tier, (1_000, 10**12))
    out: list[dict] = []
    read = 0
    stopped: str | None = None
    total = len(disk) + len(fresh)
    for i, h in enumerate([*disk, *fresh]):
        step("read", i, total)
        if i >= len(disk) and (client.usage() or 0) >= USAGE_STOP:
            stopped = "Limita orară Instagram e aproape atinsă."
            break
        try:
            with client.reading() as reading:
                acc = client.profile(h)
        except MissingToken:
            raise
        except (RateLimited, TokenExpired) as exc:
            if not read:
                raise
            stopped = str(exc)
            break
        except InstagramError as exc:
            logger.warning("instagram radar, @%s: %s", h, exc)
            excluded["unreadable"] += 1
            continue
        if acc is None:
            excluded["unreadable"] += 1
            continue
        read += 1
        followers = acc.get("followers")
        if followers is not None and not lo <= followers < hi:
            excluded["tier"] += 1
            continue
        posts = _posts(acc)
        tid = gi.by_handle.get(f"ig:{h}")
        if not tid and not is_romanian(acc, posts):  # the graph's talents come from Romanian agencies and campaigns
            excluded["language"] += 1
            continue
        if not tid and BUSINESS_RE.search(fold(acc.get("biography") or "")):
            excluded["business"] += 1
            continue
        c = _profile(kg, gi, acc, posts, now, model=model, fit_fams=fit_fams, query=query, bid=bid)
        if c["is_wbt"] and not include_wbt:
            excluded["wbt"] += 1
            continue
        out.append(c | {"sources": leads.found[h]["sources"], "read_at": reading.at(now)})
    if stopped and not out:
        raise RateLimited(f"{stopped} Niciun cont citit nu se potrivește căutării; încearcă din nou peste o oră.")

    # 3. Engagement is compared within a tier and within a basis: views for reels, followers for feed posts.
    def eng_of(c: dict) -> tuple:
        return c["tier"], c["performance"]["basis"]

    tier_eng = {key: median([c["performance"]["engagement"] for c in out if eng_of(c) == key]) for key in {eng_of(c) for c in out}}
    for c in out:
        _rate(c, mode, None, None, weights)
    out.sort(key=lambda c: -(c["score"] or 0))
    top = out[:k]
    texts = []
    for i, c in enumerate(top):
        step("check", i, 2 * len(top))
        texts.append(_deep_checks(c, client, tier_eng.get(eng_of(c)), now))
    with ThreadPoolExecutor(SAFETY_WORKERS) as pool:
        for i, (c, safety) in enumerate(zip(top, pool.map(lambda t: safety_check(t, safety_fn), texts))):
            step("check", len(top) + i, 2 * len(top))
            c["_checks"]["safety"] = safety
            _rate(c, mode, c["_checks"]["authenticity"], safety, weights)
    top.sort(key=lambda c: -(c["score"] or 0))
    benchmarks = _benchmarks([c for c in out if c["performance"]["basis"] == "views"])
    top = [_finish(c) for c in top]
    return {
        "status": "success", "platform": PLATFORM, "mode": mode, "category": cat, "families": fit_fams, "query": query, "tier": tier,
        "like": {"talent_id": model["talent_id"], "name": model["name"]} if model else None,
        "brand": {"id": bid, "name": kg.name(bid)} if bid else None, "queries": queries if source in ("search", "both") else [],
        "source": source, "read_at": now.isoformat(), "candidates": top, "partial": bool(stopped), "partial_reason": stopped,
        "n_found": len(leads.found), "n_read": len(out), "excluded": dict(excluded), "benchmarks": benchmarks,
        **_usage(client, calls), "disclaimer": DISCLAIMER,
    }


def _usage(client: InstagramClient, calls_before: int = 0) -> dict[str, Any]:
    """Calls made now, and the percent of Meta's hourly limit: the place of the YouTube units in the result."""
    return {"units_spent": client.calls - calls_before, "units_today": client.usage() or 0, "units_budget": 100}


def resolve_account(client: InstagramClient, ref: str) -> dict:
    """A pasted profile link, @handle or username, to the account."""
    text = unquote((ref or "").strip())
    m = LINK_RE.search(text)
    name = m.group(1) if m else text
    try:
        handle = clean_handle(name.rstrip("."))
    except ValueError:
        handle = ""
    if not handle or handle in NOT_ACCOUNTS:
        raise InstagramError("Nu recunosc contul. Lipește un link de profil Instagram sau un @handle.")
    acc = client.profile(handle)
    if not acc:
        raise InstagramError(f"Contul @{handle} nu poate fi citit: nu există, e personal sau are restricție de vârstă. API-ul Meta citește doar conturi Business și Creator.")
    return acc


def analyze_account(kg, ref: str, client: InstagramClient | None = None, mode: str = "recruit", category: str | None = None, brand: str | None = None,
                    safety_fn: Callable[[list[str]], list[dict] | None] | None | str = "auto") -> dict[str, Any]:
    """One account in depth, WBT's own included: the same profile and checks as a search, plus every post read."""
    client = client or InstagramClient()
    if safety_fn == "auto":
        safety_fn = cached_safety(client, gemini_safety)
    now, calls = client.clock(), client.calls
    gi = GraphIndex(kg)
    cat, fit_fams = resolve_families(kg, category)
    with client.reading() as reading:
        acc = resolve_account(client, ref)
    posts = _posts(acc)
    c = _profile(kg, gi, acc, posts, now, fit_fams=fit_fams, bid=kg.resolve(brand, "brand") if brand else None)
    c |= {"sources": ["Analizat direct"], "read_at": reading.at(now)}
    safety = safety_check(_deep_checks(c, client, None, now), safety_fn)
    c["_checks"]["safety"] = safety
    # Without a category there is nothing to fit: the part leaves the score instead of counting as missing data.
    _rate(c, mode, c["_checks"]["authenticity"], safety, WEIGHTS if fit_fams else {**WEIGHTS, "fit": 0})
    detail = channel_detail(_as_channel(acc), posts, c["_collabs"], kg, LABELS)
    urls = {v["id"]: v["url"] for v in posts}
    for row in [*detail["uploads"], *detail["collabs"]]:
        row["url"] = urls.get(row["id"])
    return {"status": "success", "platform": PLATFORM, "mode": mode, "category": cat, "candidate": _finish(c), "detail": detail,
            **_usage(client, calls), "disclaimer": DISCLAIMER}


# ------------------------------------------------------------------------------------------------ roster audit

def roster_audit(kg, client: InstagramClient | None = None, max_new: int = DEEP_PROFILES) -> dict[str, Any]:
    """ANPC check on WBT's own talents. Meta's limit does not allow the whole roster at once: every run reads `max_new` more."""
    client = client or InstagramClient()
    now, calls = client.clock(), client.calls
    gi = GraphIndex(kg)
    roster = roster_accounts(kg, gi)
    rows, unreadable, new, stopped = [], 0, 0, None
    for h in sorted(roster, key=lambda h: (not client.is_cached(h), h)):
        if not client.is_cached(h):
            if new >= max_new or (client.usage() or 0) >= USAGE_STOP:
                stopped = "Restul se citește la următoarea verificare: Meta limitează câte conturi se citesc pe oră."
                break
            new += 1
        try:
            acc = client.profile(h)
        except MissingToken:
            raise
        except (RateLimited, TokenExpired) as exc:
            if not rows:
                raise
            stopped = str(exc)
            break
        except InstagramError as exc:
            logger.warning("instagram audit, @%s: %s", h, exc)
            acc = None
        if acc is None:
            unreadable += 1
            continue
        posts = _posts(acc)
        rows.append({"talent_id": roster[h], "name": kg.name(roster[h]), "channel_id": h, "channel": f"@{h}", "url": f"https://www.instagram.com/{h}/",
                     "avatar": acc.get("avatar"), "videos_read": len(posts),
                     "disclosure": _public(disclosure_check(posts, gi, kg.ref_year, max_status="yellow", text_of=brand_text))})
    order = {"red": 0, "yellow": 1, "green": 2}
    rows.sort(key=lambda r: (order.get(r["disclosure"]["status"], 3), -r["disclosure"]["unmarked"], r["name"]))
    return {"status": "success", "platform": PLATFORM, "read_at": now.isoformat(), "talents": rows, "n_channels": len(rows), "n_total": len(roster),
            "unreadable": unreadable, "partial": bool(stopped), "partial_reason": stopped,
            "with_collabs": sum(r["disclosure"]["commercial"] > 0 for r in rows),
            "collab_videos": sum(r["disclosure"]["commercial"] for r in rows), "unmarked": sum(r["disclosure"]["unmarked"] for r in rows),
            "red": 0, "yellow": sum(r["disclosure"]["status"] == "yellow" for r in rows), **_usage(client, calls), "disclaimer": DISCLAIMER,
            "note": "Posibil nemarcat: API-ul Instagram nu arată eticheta „Parteneriat plătit”. Deschide postarea înainte de a concluziona. "
                    "Uz intern, pentru conformitate (ANPC: #publicitate, #ad, „produs oferit de”)."}


# ------------------------------------------------------------------------------------------------ weekly re-read

def weekly(kg, client: InstagramClient | None = None) -> dict[str, Any]:
    """Re-read every watched prospect and record what changed since the last read."""
    from wbt_agent import prospects

    client = client or InstagramClient()
    now, calls = client.clock(), client.calls
    gi = GraphIndex(kg)
    client.purge()
    prospects.purge_stale(now)
    watched = [p for p in prospects.list_all(PLATFORM) if p["status"] not in ("refuzat", "semnat")]
    changes: list[dict] = []
    stopped, read = None, 0
    for p in watched:
        h = p["channel_id"]
        try:
            with client.reading() as reading:
                acc = client.profile(h)
        except MissingToken:
            raise
        except (RateLimited, TokenExpired) as exc:
            if not read:
                raise
            stopped = str(exc)
            break
        except InstagramError as exc:
            logger.warning("instagram weekly, @%s: %s", h, exc)
            continue
        read += 1
        if acc is None:
            changes.append({"channel_id": h, "name": p.get("name"), "kind": "dispărut", "label": "Contul nu mai poate fi citit (șters, redenumit sau trecut pe personal)"})
            continue
        c = _profile(kg, gi, acc, _posts(acc), now) | {"read_at": reading.at(now)}
        _deep_checks(c, client, None, now)
        subs, growth, agency, disc = c["subs"], c["growth"], c["_checks"]["agency"], c["_checks"]["disclosure"]
        prev = p.get("last_read") or {}
        row = {"channel_id": h, "name": c["name"]}
        if prev.get("subs") and subs:
            d = subs / prev["subs"] - 1
            if abs(d) >= 0.10:
                changes.append({**row, "kind": "creștere" if d > 0 else "scădere",
                                "label": f"Urmăritori {d:+.0%} de la {prev.get('at', '')[:10]} ({prev['subs']:,} → {subs:,})".replace(",", ".")})
        if agency["status"] != prev.get("agency") and agency["status"] in ("competitor", "wbt"):
            changes.append({**row, "kind": "agenție", "label": agency["label"]})
        if disc["unmarked"] > (prev.get("unmarked") or 0):
            changes.append({**row, "kind": "ANPC", "label": f"Colaborări noi posibil nemarcate: {disc['unmarked']}"})
        quiet, was = growth["last_upload_days"], prev.get("last_upload_days")
        if quiet is not None and quiet > 45 and was is not None and was <= 45:
            changes.append({**row, "kind": "pauză", "label": f"Nicio postare de {quiet} zile"})
        prospects.refresh(h, {"name": c["name"], "handle": c["handle"], "avatar": c["avatar"],
                              "brand_ties": prospects.brand_ties(disc["brand_years"]), "graph_talent": (c["graph_match"] or {}).get("talent_id"),
                              "last_read": {"at": c["read_at"], "subs": subs, "agency": agency["status"], "unmarked": disc["unmarked"], "growth": growth["ratio"],
                                            "views_median": c["performance"]["views_median"],
                                            "interactions_median": c["performance"]["interactions_median"], "engagement": c["performance"]["engagement"],
                                            "cadence": growth["cadence_per_month"], "last_upload_days": quiet}}, PLATFORM)
    prospects.save_changes(changes, now, PLATFORM)
    return {"status": "success", "platform": PLATFORM, "read_at": now.isoformat(), "watched": len(watched), "changes": changes, "partial": bool(stopped),
            "partial_reason": stopped, **_usage(client, calls), "disclaimer": DISCLAIMER}


# ------------------------------------------------------------------------------------------------ read ahead

def warm(kg, client: InstagramClient | None = None, n: int = 400, wait_minutes: float = 30, max_hours: float = 12,
         sleep: Callable[[float], None] = time.sleep, kinds_fn: Callable | None = instagram_leads.kinds) -> dict[str, int]:
    """Fill the cache with the best supported candidates, so a search has accounts to choose from.

    It shares Meta's hourly limit with the Cloud Run job `instagram-api`: do not run both at once.
    """
    client = client or InstagramClient()
    gi = GraphIndex(kg)
    leads = graph_leads(gi, client)
    excluded: Counter = Counter()
    _, fresh = _ranked(kg, gi, client, leads, [], include_wbt=False, excluded=excluded, kinds_fn=None)
    if kinds_fn:
        kind = kinds_fn(fresh[: 2 * n], client)  # about half are companies
        fresh = [h for h in fresh if kind.get(h) not in ("firma", "strain")]
    done = unreadable = 0
    end = client.clock() + timedelta(hours=max_hours)
    for h in fresh[:n]:
        while True:
            try:
                acc = client.profile(h)
            except RateLimited:
                if client.clock() + timedelta(minutes=wait_minutes) > end:
                    return {"read": done, "unreadable": unreadable, "left": len(fresh[:n]) - done}
                print(f"Limita Meta atinsă după {done} conturi; aștept {wait_minutes:g} minute.", flush=True)
                sleep(wait_minutes * 60)
                continue
            except (TokenExpired, MissingToken):
                raise
            except InstagramError as exc:
                logger.warning("instagram warm, @%s: %s", h, exc)
                acc = None
            break
        done += 1
        unreadable += acc is None
    return {"read": done, "unreadable": unreadable, "left": 0}


def main() -> None:  # pragma: no cover
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--weekly", action="store_true")
    ap.add_argument("--warm", type=int, metavar="N", help="read the best N candidates ahead, waiting at Meta's limit")
    ap.add_argument("--mode", default="recruit", choices=["recruit", "casting"])
    ap.add_argument("--category")
    ap.add_argument("--query")
    ap.add_argument("--like")
    ap.add_argument("--tier", choices=list(TIERS))
    ap.add_argument("--brand")
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--source", default="both", choices=["search", "graph", "both"])
    a = ap.parse_args()
    logging.basicConfig(level=logging.WARNING)
    from wbt_agent.kg import get_kg

    kg = get_kg()
    try:
        if a.warm:
            res: dict[str, Any] = warm(kg, n=a.warm)
        elif a.weekly:
            res = weekly(kg)
        else:
            res = radar(kg, mode=a.mode, category=a.category, query=a.query, like=a.like, tier=a.tier, brand=a.brand, k=a.k, source=a.source)
    except InstagramError as exc:
        raise SystemExit(str(exc)) from None
    print(json.dumps(res, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":  # pragma: no cover
    main()
