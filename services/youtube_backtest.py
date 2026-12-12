"""Backtest: would the radar have ranked WBT's own talents above other Romanian channels of the same size?

The pool: every WBT talent with a YouTube channel in the graph, plus the non-WBT Romanian channels the radar's
usual searches find. Every channel is scored the same way. Category fit and roster fit are left out (the first
needs a brief, the second would mark WBT's talents down for being in the roster already); what is left is what an
agent judges before signing: steady growth, real performance, commercial track record.

Big and small channels are not comparable, so the comparison is made within each tier:
AUC = how often a WBT channel scores above a non-WBT channel of the same tier (0.5 = chance, 1 = always).

  python -m services.youtube_backtest            # writes data_sessions/youtube_backtest.md
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from services.youtube_discovery import YouTubeClient
from services.youtube_radar import DISCLAIMER, FAMILY_QUERIES, TIERS, GraphIndex, radar

SIGNING_WEIGHTS = {"growth": 0.35, "fit": 0, "performance": 0.35, "commercial": 0.30, "roster": 0}


def auc(pos: list[float], neg: list[float]) -> float | None:
    if not pos or not neg:
        return None
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return round(wins / (len(pos) * len(neg)), 3)


def run(kg, client: YouTubeClient | None = None, max_others: int = 120) -> dict:
    client = client or YouTubeClient()
    gi = GraphIndex(kg)
    wbt = [cid for cid, tid in gi.youtube_channels().items() if tid in kg.wbt_roster]
    others: list[str] = []
    for qs in FAMILY_QUERIES.values():
        for q in qs[:2]:
            for hit in client.search_videos(q):  # the same searches the radar runs: cached for 7 days
                if hit["channel_id"] not in gi.by_channel and hit["channel_id"] not in others:
                    others.append(hit["channel_id"])
    pool = wbt + others[:max_others]
    res = radar(kg, client, channel_ids=pool, k=len(pool), safety_fn=None, include_wbt=True, deep_checks=False,
                max_deep=len(pool), weights=SIGNING_WEIGHTS)
    rows = []
    for t in TIERS:
        cs = [c for c in res["candidates"] if c["tier"] == t and c["score"] is not None]
        pos = [c["score"] for c in cs if c["is_wbt"]]
        neg = [c["score"] for c in cs if not c["is_wbt"]]
        ranked = sorted(cs, key=lambda c: -c["score"])
        top = ranked[:10]
        rows.append({"tier": t, "wbt": len(pos), "others": len(neg), "auc": auc(pos, neg),
                     "wbt_in_top10": sum(c["is_wbt"] for c in top), "top10_slots": len(top),
                     "base_rate": round(len(pos) / len(cs), 3) if cs else None,
                     "wbt_median_rank": sorted(i + 1 for i, c in enumerate(ranked) if c["is_wbt"])[len(pos) // 2] if pos else None})
    all_pos = [c["score"] for c in res["candidates"] if c["is_wbt"] and c["score"] is not None]
    pairs = [(r["auc"], r["wbt"] * r["others"]) for r in rows if r["auc"] is not None]
    pooled = round(sum(a * w for a, w in pairs) / sum(w for _, w in pairs), 3) if pairs else None
    return {"at": datetime.now(timezone.utc).isoformat(), "rows": rows, "auc_within_tier": pooled, "wbt_scored": len(all_pos),
            "wbt_channels": len(wbt), "others": len(others[:max_others]), "read": res["n_read"], "excluded": res["excluded"],
            "weights": SIGNING_WEIGHTS, "units_spent": client.spent, "units_today": client.units_today()}


def to_markdown(r: dict) -> str:
    verdict = ("Radarul pune talentele WBT peste canalele comparabile mai des decât întâmplarea." if (r["auc_within_tier"] or 0) >= 0.6
               else "Radarul nu reproduce rosterul actual: caută alt profil (vezi mai jos). Dovada de calitate vine din validarea "
                    "prospectivă: deciziile agenților pe recomandările din pipeline.")
    lines = [f"# Backtest Radar YouTube ({r['at'][:10]})", "", f"_{DISCLAIMER}_", "",
             f"Bazin: {r['wbt_channels']} canale WBT din graf + {r['others']} canale românești găsite de căutările Radarului; "
             f"{r['read']} citite (excluse: {r['excluded'] or 'niciunul'}). Scor de semnare: creștere 35%, performanță 35%, istoric comercial 30%.",
             "", f"**AUC pe același nivel: {r['auc_within_tier']}** (0,5 = întâmplare, 1 = mereu). {verdict}", "",
             "| Nivel | Canale WBT | Alte canale | AUC | WBT în top 10 | Rată de bază | Poziția mediană WBT |",
             "|---|---|---|---|---|---|---|"]
    for x in r["rows"]:
        lines.append(f"| {x['tier']} | {x['wbt']} | {x['others']} | {x['auc'] if x['auc'] is not None else '–'} | "
                     f"{x['wbt_in_top10']}/{x['top10_slots']} | {x['base_rate'] if x['base_rate'] is not None else '–'} | {x['wbt_median_rank'] or '–'} |")
    lines += ["", "**Ce înseamnă.** Talentele WBT sunt, pe YouTube, creatori stabiliți pentru care platforma e secundară: postează rar, "
              "iar ultimele videoclipuri au mai puține vizualizări decât cele dinainte. Radarul caută creatori YouTube-native în creștere, "
              "deci un AUC sub 0,5 arată că rosterul și Radarul acoperă profiluri diferite. Ponderile nu se calibrează pe roster: "
              "ar împinge Radarul spre canale mari și stagnante, opusul scoutingului.", "",
              "**Dovada folosită:** în pipeline, fiecare prospect păstrează recomandarea Radarului; precizia = câte recomandări "
              "„Semnează” / „Propune” au fost duse de agenți la „contactat” sau mai departe, față de câte au fost refuzate.", "",
              f"Cotă folosită: {r['units_spent']} unități (azi: {r['units_today']}).", "",
              "Limite: talentele WBT au fost alese din mai multe motive decât YouTube (Instagram, TV, muzică), iar canalele "
              "găsite de căutări sunt cele cu videoclipuri recente în trend. AUC-ul spune dacă scorul seamănă cu alegerile WBT, "
              "nu dacă un creator anume va reuși."]
    return "\n".join(lines) + "\n"


def main() -> None:  # pragma: no cover
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    from wbt_agent import config
    from wbt_agent.kg import get_kg

    r = run(get_kg())
    out = Path(config.SESSIONS_DIR) / "youtube_backtest.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(to_markdown(r), encoding="utf-8")
    out.with_suffix(".json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    print(to_markdown(r))


if __name__ == "__main__":  # pragma: no cover
    main()
