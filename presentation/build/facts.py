"""Every figure in the pitch deck, read from the repository. Run from the repo root:

    .venv/bin/python presentation/build/facts.py

Writes presentation/build/facts.json. The deck quotes these keys; nothing on a slide is typed by hand.
"""
from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
csv.field_size_limit(sys.maxsize)


def rows(path: Path) -> int:
    with path.open(newline="", encoding="utf-8") as f:
        return sum(1 for _ in csv.DictReader(f))


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def main() -> None:
    kg = ROOT / "data/graph/kg"
    nodes = {p.stem: rows(p) for p in sorted((kg / "nodes").glob("*.csv"))}
    edges = sum(rows(p) for p in (kg / "edges").glob("*.csv"))
    campaigns = list(csv.DictReader((ROOT / "data/campaigns/campaigns.csv").open(encoding="utf-8")))
    researched = [d for d in (ROOT / "data/campaigns").iterdir() if d.is_dir() and (d / "data").is_dir()]
    kg_src = (ROOT / "src/wbt_agent/kg.py").read_text(encoding="utf-8")
    weights = json.loads(re.search(r"weights = (\{[^}]+\})", kg_src).group(1).replace("'", '"'))
    forecast = json.loads((ROOT / "data/forecast/model_comparison.json").read_text(encoding="utf-8"))
    tools = sorted(set(re.findall(r"^def ([a-z_]+)\(", "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "src/wbt_agent/tools").glob("*.py")), re.M)))
    commits = git("log", "--all", "--format=%ad", "--date=iso-strict").splitlines()
    authors = sorted(set(git("log", "--all", "--format=%an").splitlines()))
    sys.path.insert(0, str(ROOT / "src"))
    from wbt_agent.tools import insight_tools  # the same functions the agent calls

    bench = insight_tools.agency_benchmark()
    verdicts = {c["campaign_id"]: insight_tools.campaign_effectiveness(c["campaign_id"]) for c in campaigns}
    samsung = verdicts["MMB26-SAMSUNG-BILET"]
    lidl_pool = insight_tools.discover_talents(brand="Lidl")["pool"]
    facts = {
        "graph": {
            "entities": sum(nodes.values()),
            "relations": edges,
            "entity_types": len(nodes),
            "relation_files": len(list((kg / "edges").glob("*.csv"))),
            "nodes": nodes,
            "sources": rows(kg / "kg3_sources.csv"),
            "evidence_rows": rows(kg / "kg3_evidence.csv"),
            "data_gaps_logged": rows(kg / "kg3_data_gaps.csv"),
        },
        "campaigns": {"listed": len(campaigns), "researched_datasets": len(researched)},
        "talent_score_weights": weights,
        "forecast": {k: forecast[k] for k in ("n", "creators", "local_median_abs_pct_error", "model_median_abs_pct_error", "winner", "ci95")},
        "forecast_base": {k: forecast["variants"]["base"][k] for k in ("n", "creators", "local_median_abs_pct_error", "model_median_abs_pct_error", "winner")},
        "agent_functions_in_tools": len(tools),
        "agency_benchmark": {
            "competing_agencies": len(bench["agencies"]),
            "wbt": {k: bench["wbt"][k] for k in ("roster", "clients")},
            "agencies": {a["agency"]: {"roster": a["roster"], "clients": a["clients"]} for a in bench["agencies"]},
            "prospect_brands_listed": [b["brand"] for b in bench["prospects"]],
        },
        "campaign_verdicts": {
            "computed": sum(v["verdict"]["status"] == "ok" for v in verdicts.values()),
            "locked_insufficient_evidence": sum(v["verdict"]["status"] != "ok" for v in verdicts.values()),
            "samsung_bilet_doar_dus": {"median_lift": samsung["content"]["median_lift"], "posts": samsung["content"]["with_creator_baseline"]},
        },
        "discovery_pool_outside_roster": lidl_pool,
        "git": {"commits": len(commits), "first": min(commits), "last": max(commits), "authors": len(authors)},
    }
    out = ROOT / "presentation/build/facts.json"
    out.write_text(json.dumps(facts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(facts, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
