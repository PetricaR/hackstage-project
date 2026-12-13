"""Backtest: would the Instagram radar have ranked WBT's own talents above other Romanian accounts of the same size?

The pair of youtube_backtest: same comparison (AUC within a tier), same signing weights. It is a diagnostic only:
weights are never tuned on the roster. Meta's hourly limit makes a full read slow, so the pool is what is already on
disk (`python -m services.instagram_radar --warm N` fills it); the report says how much of the roster that covers.

  PYTHONPATH=src python -m services.instagram_backtest     # writes var/sessions/instagram_backtest.md
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from services.instagram_discovery import InstagramClient
from services.instagram_leads import graph_leads
from services.instagram_radar import DISCLAIMER, _ranked, radar, roster_accounts
from services.youtube_backtest import SIGNING_WEIGHTS, auc
from services.youtube_radar import TIERS, GraphIndex


def run(kg, client: InstagramClient | None = None, others: list[str] | None = None, max_others: int = 120) -> dict:
    client = client or InstagramClient()
    gi = GraphIndex(kg)
    roster = roster_accounts(kg, gi)
    wbt = [h for h in roster if client.is_cached(h)]
    if others is None:
        others, _ = _ranked(kg, gi, client, graph_leads(gi, client), [], include_wbt=False, excluded=Counter(), kinds_fn=None)
    others = [h for h in others if h not in roster and client.is_cached(h)][:max_others]
    pool = wbt + others
    res = radar(kg, client, channel_ids=pool, k=max(1, len(pool)), safety_fn=None, include_wbt=True, max_deep=0, weights=SIGNING_WEIGHTS)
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
    pairs = [(r["auc"], r["wbt"] * r["others"]) for r in rows if r["auc"] is not None]
    pooled = round(sum(a * w for a, w in pairs) / sum(w for _, w in pairs), 3) if pairs else None
    return {"at": datetime.now(timezone.utc).isoformat(), "rows": rows, "auc_within_tier": pooled, "wbt_scored": sum(r["wbt"] for r in rows),
            "wbt_channels": len(wbt), "wbt_total": len(roster), "others": len(others), "read": res["n_read"], "excluded": res["excluded"],
            "weights": SIGNING_WEIGHTS, "units_spent": res["units_spent"], "units_today": res["units_today"]}


def to_markdown(r: dict) -> str:
    lines = [f"# Backtest Radar Instagram ({r['at'][:10]})", "", f"_{DISCLAIMER}_", "",
             f"Bazin: {r['wbt_channels']} din {r['wbt_total']} conturi WBT (doar cele deja citite) + {r['others']} alte conturi citite; "
             f"{r['read']} cu scor (excluse: {r['excluded'] or 'niciunul'}). Scor de semnare: creștere 35%, performanță 35%, istoric comercial 30%.",
             "", f"**AUC pe același nivel: {r['auc_within_tier'] if r['auc_within_tier'] is not None else 'prea puține date'}** (0,5 = întâmplare, 1 = mereu).", "",
             "| Nivel | Conturi WBT | Alte conturi | AUC | WBT în top 10 | Rată de bază | Poziția mediană WBT |", "|---|---|---|---|---|---|---|"]
    for x in r["rows"]:
        lines.append(f"| {x['tier']} | {x['wbt']} | {x['others']} | {x['auc'] if x['auc'] is not None else '–'} | "
                     f"{x['wbt_in_top10']}/{x['top10_slots']} | {x['base_rate'] if x['base_rate'] is not None else '–'} | {x['wbt_median_rank'] or '–'} |")
    lines += ["", "**Cum se citește.** E un diagnostic: spune dacă scorul seamănă cu alegerile WBT de până acum, nu dacă un creator va reuși. "
              "Ponderile nu se calibrează pe roster. Dovada de calitate rămâne validarea prospectivă: ce decid agenții cu recomandările din pipeline.", "",
              "Limite: conturile citite nu sunt un eșantion aleatoriu. Sunt cele etichetate în datele noastre, deci multe au deja campanii sau agenție."]
    return "\n".join(lines) + "\n"


def main() -> None:  # pragma: no cover
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    from wbt_agent import config
    from wbt_agent.kg import get_kg

    r = run(get_kg())
    out = Path(config.SESSIONS_DIR) / "instagram_backtest.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(to_markdown(r), encoding="utf-8")
    out.with_suffix(".json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    print(to_markdown(r))


if __name__ == "__main__":  # pragma: no cover
    main()
