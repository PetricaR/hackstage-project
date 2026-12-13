"""Start one execution of the campaign-research Cloud Run Job, one task per campaign.

    python pipelines/campaign_research/cloud_job/launch.py                    # every campaign without a local data/campaigns/<id>/ folder
    python pipelines/campaign_research/cloud_job/launch.py --ids GR19-LIDL-POEM WBT-FUGITI
    python pipelines/campaign_research/cloud_job/launch.py --dry-run
    python pipelines/campaign_research/cloud_job/launch.py --sync             # download campaigns that have no local folder yet
    python pipelines/campaign_research/cloud_job/launch.py --sync --ids WBT-FUGITI   # download these, overwriting local files

Tasks are safe to retry (see main.py). Outputs: gs://$BUCKET/data_campaigns/<campaign_id>/
"""
from __future__ import annotations

import argparse
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data" / "campaigns"  # local copy; the bucket keeps the prefix data_campaigns/


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ids", nargs="*", help="campaign_ids (default: those without a local folder)")
    ap.add_argument("--project", default="global-records-group-e-dev")
    ap.add_argument("--region", default="europe-west1")
    ap.add_argument("--job", default="campaign-research")
    ap.add_argument("--bucket", default=None, help="default <project>-campaign-research")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--sync", action="store_true", help="download missing campaign folders (or --ids) into data/campaigns/")
    a = ap.parse_args()
    bucket = a.bucket or f"{a.project}-campaign-research"

    known = [r["campaign_id"] for r in csv.DictReader(open(DATA / "campaigns.csv", encoding="utf-8"))]
    ids = a.ids or [c for c in known if not (DATA / c).is_dir()]
    unknown = [c for c in ids if c not in known]
    if unknown:
        print("Not in campaigns.csv:", unknown)
        return 1
    if not ids:
        print("Nothing to run")
        return 0
    if a.sync:  # never touches existing local folders unless named in --ids: they hold manual curation
        print(f"{len(ids)} campaigns:", " ".join(ids))
        rc = 0
        for c in ids:
            if a.dry_run:
                continue
            (DATA / c).mkdir(parents=True, exist_ok=True)
            rc |= subprocess.call(["gcloud", "storage", "rsync", "-r", f"gs://{bucket}/data_campaigns/{c}", str(DATA / c)])
        return rc
    cmd = ["gcloud", "run", "jobs", "execute", a.job, "--project", a.project, "--region", a.region,
           "--tasks", str(len(ids)), "--update-env-vars", "^@^CAMPAIGN_IDS=" + ",".join(ids), "--async"]
    print(f"{len(ids)} campaigns:", " ".join(ids))
    print(" ".join(cmd))
    return 0 if a.dry_run else subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())
