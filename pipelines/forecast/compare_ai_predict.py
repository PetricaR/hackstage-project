"""Does BigQuery's AI.PREDICT (TabFM) estimate views better than the creator's own median?

Both methods predict the same held-out posts (wbt_agent.forecast.backtest_folds), with each group of extra
features from features.py in turn and with all of them. The rule: the variant with the lowest mean log error on
the first two folds is judged on the last one, and replaces the local method only when the 95% interval of the
difference, resampled by creator, stays below zero there. Data goes as query parameters: no table is read or
written. Cost per full run: a few million TabFM tokens, under a dollar; about 5 minutes.

    .venv/bin/python -m pip install -r pipelines/forecast/requirements.txt
    PYTHONPATH=src .venv/bin/python pipelines/forecast/compare_ai_predict.py

Run it again when the scrapers bring more creators. The result goes to data/forecast/model_comparison.json.
"""
from __future__ import annotations

import json
import math
import random
import statistics
from collections import defaultdict
from datetime import UTC, datetime

from google.cloud import bigquery

from wbt_agent import config, forecast

ENSEMBLES = 8
LOCATION = "us-central1"
TYPES = {"platform": "STRING", "format": "STRING", "log_median": "FLOAT64", "iqr": "FLOAT64", "n_hist": "INT64",
         "log_recent": "FLOAT64", "month": "INT64", "age_days": "INT64", "label": "FLOAT64", "row_id": "INT64"}
SQL = f"""SELECT row_id, predicted_label FROM AI.PREDICT(
  (SELECT * FROM UNNEST(@train)), (SELECT * FROM UNNEST(@test)), label_col => 'label', n_ensembles => {ENSEMBLES})"""


def _param(name: str, rows: list[dict], cols: list[str], types: dict[str, str]) -> bigquery.ArrayQueryParameter:
    return bigquery.ArrayQueryParameter(name, "STRUCT", [
        bigquery.StructQueryParameter(None, *[bigquery.ScalarQueryParameter(c, types[c], r[c]) for c in cols]) for r in rows])


def predict(client: bigquery.Client, fold: dict, extra: dict[str, str]) -> list[float]:
    types = {**TYPES, **extra}
    feats = [c for c in types if c not in ("label", "row_id")]
    test = [{**x, "row_id": i} for i, x in enumerate(fold["test"])]
    cfg = bigquery.QueryJobConfig(maximum_bytes_billed=config.BQ_MAX_BYTES, query_parameters=[
        _param("train", fold["train"], [*feats, "label"], types), _param("test", test, [*feats, "row_id"], types)])
    got = {r["row_id"]: r["predicted_label"] for r in client.query(SQL, job_config=cfg).result()}
    return [got[i] for i in range(len(test))]


def compare(pairs: list[tuple[str, float, float, float]], draws: int = 4000) -> dict:
    """pairs: (creator, actual, local, model), all in logs."""
    diff = defaultdict(list)
    for c, y, loc, mod in pairs:
        diff[c].append(abs(mod - y) - abs(loc - y))
    rng, creators = random.Random(0), sorted(diff)
    means = sorted(statistics.mean(v for c in rng.choices(creators, k=len(creators)) for v in diff[c]) for _ in range(draws))
    mean = statistics.mean(v for d in diff.values() for v in d)
    lo, hi = means[int(draws * 0.025)], means[int(draws * 0.975)]

    def ape(i: int) -> float:
        return round(statistics.median(abs(math.exp(p[i] - p[1]) - 1) for p in pairs), 3)

    return {"n": len(pairs), "creators": len(creators), "local_median_abs_pct_error": ape(2), "model_median_abs_pct_error": ape(3),
            "mean_log_error_diff": round(mean, 4), "ci95": [round(lo, 4), round(hi, 4)], "winner": "model" if mean < 0 and hi < 0 else "local"}


def main() -> None:
    import features  # needs numpy

    client = bigquery.Client(project=config.BQ_PROJECT, location=LOCATION)
    folds = forecast.backtest_folds()
    ids = {x["_id"] for f in folds for s in ("train", "test") for x in f[s]}
    vec = features.embeddings(client, {i: features.static()[i]["caption"] for i in sorted(ids)})
    folds = [features.enrich(f, vec) for f in folds]
    variants = {"base": {}, **features.GROUPS, "all": features.TYPES}
    pairs = {v: [[(x["_creator"], x["label"], x["log_median"], p) for x, p in zip(f["test"], predict(client, f, extra), strict=True)]
                 for f in folds] for v, extra in variants.items()}
    table = {v: compare([p for f in fs for p in f]) for v, fs in pairs.items()}
    # Many variants are tried, so one is picked on the first folds and judged on the last, which did not pick it.
    chosen = min(pairs, key=lambda v: compare([p for f in pairs[v][:-1] for p in f])["mean_log_error_diff"])
    r = {**compare(pairs[chosen][-1]), "chosen": chosen, "variants": table}
    won = r["winner"] == "model"
    r["summary"] = (f"AI.PREDICT (TabFM, BigQuery) a fost comparat cu mediana creatorului în {len(variants)} variante (moment, creator, text, geografie, "
                    f"embeddings). Cea mai bună, confirmată pe {r['n']} postări separate de la {r['creators']} creatori: "
                    f"eroare mediană {r['model_median_abs_pct_error'] * 100:.0f}% față de {r['local_median_abs_pct_error'] * 100:.0f}%. "
                    + ("Modelul e mai bun." if won else "Diferența nu e dovedită, deci folosim mediana creatorului."))
    r["date"] = datetime.now(UTC).date().isoformat()
    forecast.COMPARISON.parent.mkdir(parents=True, exist_ok=True)
    forecast.COMPARISON.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for v, t in table.items():
        print(f"{v:10} median err {t['model_median_abs_pct_error']:.3f} (local {t['local_median_abs_pct_error']:.3f})  log diff {t['mean_log_error_diff']:+.4f} {t['ci95']}",
              "per fold", [compare(f)["mean_log_error_diff"] for f in pairs[v]])
    print("chosen", chosen, {k: r[k] for k in ("n", "creators", "mean_log_error_diff", "ci95", "winner")})
    print(r["summary"])


if __name__ == "__main__":
    main()
