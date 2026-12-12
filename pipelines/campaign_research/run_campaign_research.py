"""
Run Gemini Deep Research for one campaign from data/campaigns/campaigns.csv.

  python pipelines/campaign_research/run_campaign_research.py                          # first campaign (index 0)
  python pipelines/campaign_research/run_campaign_research.py --campaign-id MMB26-COKE-TOUR
  python pipelines/campaign_research/run_campaign_research.py --dry-run                # write prompt only, no API call
  python pipelines/campaign_research/run_campaign_research.py --stream                 # live thought summaries
  python pipelines/campaign_research/run_campaign_research.py --campaign-id MMB26-COKE-TOUR --resume <interaction_id>
  python pipelines/campaign_research/run_campaign_research.py --campaign-id MMB26-COKE-TOUR --postprocess   # rebuild data/ from raw tables
  python pipelines/campaign_research/run_campaign_research.py --campaign-id MMB26-COKE-TOUR --youtube       # re-check cited YouTube videos, then rebuild data/
"""
import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))  # services/

from services.campaign_research_service import (
    CSV_PATH,
    DEEP_RESEARCH_AGENT,
    build_prompt,
    RUN_SUBDIR,
    campaign_dir,
    sub_dir,
    postprocess,
    load_campaign,
    run_campaign,
)
from services.youtube_check import check_videos


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--csv", default=str(CSV_PATH))
    p.add_argument("--index", type=int, default=0, help="row index in the CSV (default 0 = first campaign)")
    p.add_argument("--campaign-id", help="select by campaign_id instead of index")
    p.add_argument("--dry-run", action="store_true", help="build and save the prompt, do not call the API")
    p.add_argument("--stream", action="store_true", help="stream thought summaries live (with reconnect)")
    p.add_argument("--resume", metavar="INTERACTION_ID", help="resume polling an existing interaction")
    p.add_argument("--postprocess", action="store_true",
                   help="only rebuild data/ from research_run/raw_tables (graph alignment, repairs, enrichment)")
    p.add_argument("--youtube", action="store_true",
                   help="read the cited YouTube pages (dates, views, channels), then rebuild data/ (manual fixes: run curate_data.py after)")
    p.add_argument("--poll-seconds", type=int, default=10)
    args = p.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    row = load_campaign(args.csv, index=args.index, campaign_id=args.campaign_id)
    cid = row["campaign_id"]
    print(f"Campaign: {cid} – {row.get('campaign_title', '')} ({row.get('brand', '')})")
    print(f"Agent:    {DEEP_RESEARCH_AGENT}")

    if args.dry_run:
        prompt = build_prompt(row)
        # prompt_preview.md, so a dry run never overwrites the prompt of a completed run
        path = sub_dir(campaign_dir(cid), RUN_SUBDIR) / "prompt_preview.md"
        path.write_text(prompt, encoding="utf-8")
        print(f"\nPrompt written to {path} ({len(prompt):,} chars)\n")
        print(prompt.split("## 3. ")[0])  # show the filled input section
        return 0

    if args.youtube:
        raw = campaign_dir(cid) / RUN_SUBDIR / "raw_tables"
        if not any(raw.glob("*.csv")):
            print(f"No raw tables in {raw}")
            return 1
        videos = check_videos([f.read_text(encoding="utf-8") for f in sorted(raw.glob("*.csv"))], campaign_dir(cid) / RUN_SUBDIR)
        print("YouTube:", {s: sum(v["status"] == s for v in videos.values()) for s in ("ok", "missing", "unreadable")})

    if args.postprocess or args.youtube:
        summary = postprocess(campaign_dir(cid), cid)
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        print(f"Report: {campaign_dir(cid) / RUN_SUBDIR / 'quality_report.md'}")
        return 0

    meta = run_campaign(row, stream=args.stream, resume_id=args.resume, poll_seconds=args.poll_seconds)
    print("\n" + json.dumps(meta, indent=2, ensure_ascii=False))
    return 0 if meta.get("status") == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
