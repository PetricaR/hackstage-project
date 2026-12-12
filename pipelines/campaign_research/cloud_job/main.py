"""One Cloud Run task = one campaign: Gemini Deep Research, then upload the folder to GCS.

Env:
    CAMPAIGN_IDS   comma-separated campaign_ids; task i runs CAMPAIGN_IDS[i]
    BUCKET         output bucket (folders go to gs://$BUCKET/$PREFIX/<campaign_id>/)
    PREFIX         default "data_campaigns"
    GEMINI_API_KEY from Secret Manager

Safe to retry: the task first downloads what the bucket already has for its campaign.
  completed run_meta + data/  -> skip
  interaction_id, not done    -> resume polling that interaction (no second billed run)
  otherwise                   -> start a new research
While it runs, the folder is uploaded every UPLOAD_EVERY seconds, so the interaction id
survives a crashed container.
"""
from __future__ import annotations

import json
import logging
import os
import sys
import threading
from pathlib import Path

from google.cloud import storage

from services.campaign_research_service import RUN_META, RUN_SUBDIR, campaign_dir, load_campaign, run_campaign

BUCKET = os.environ["BUCKET"]
PREFIX = os.environ.get("PREFIX", "data_campaigns").strip("/")
UPLOAD_EVERY = int(os.environ.get("UPLOAD_EVERY", "120"))

log = logging.getLogger("research_job")
gcs = storage.Client()
bucket = gcs.bucket(BUCKET)


def download(cid: str, out: Path) -> int:
    n = 0
    for blob in gcs.list_blobs(BUCKET, prefix=f"{PREFIX}/{cid}/"):
        dest = out / blob.name[len(f"{PREFIX}/{cid}/"):]
        dest.parent.mkdir(parents=True, exist_ok=True)
        blob.download_to_filename(dest)
        n += 1
    return n


def upload(cid: str, out: Path) -> int:
    n = 0
    for p in sorted(out.rglob("*")):
        if p.is_file():
            bucket.blob(f"{PREFIX}/{cid}/{p.relative_to(out).as_posix()}").upload_from_filename(p)
            n += 1
    return n


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ids = [c.strip() for c in os.environ["CAMPAIGN_IDS"].replace(",", " ").split() if c.strip()]
    idx = int(os.environ.get("CLOUD_RUN_TASK_INDEX", "0"))
    if idx >= len(ids):
        log.info("task %s: no campaign (only %s ids)", idx, len(ids))
        return 0
    cid = ids[idx]
    row = load_campaign(campaign_id=cid)
    out = campaign_dir(cid)
    log.info("task %s/%s -> %s (attempt %s)", idx, len(ids), cid, os.environ.get("CLOUD_RUN_TASK_ATTEMPT", "0"))

    log.info("downloaded %s existing files", download(cid, out))
    meta_path = out / RUN_SUBDIR / RUN_META
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    if meta.get("status") == "completed" and any((out / "data").glob("*.csv")):
        log.info("%s already completed, skipping", cid)
        return 0

    stop = threading.Event()

    def _sync():
        while not stop.wait(UPLOAD_EVERY):
            try:
                upload(cid, out)
            except Exception as e:  # keep researching even if one upload fails
                log.warning("periodic upload failed: %s", e)

    threading.Thread(target=_sync, daemon=True).start()
    try:
        resume = meta.get("interaction_id") if meta.get("status") != "completed" else None
        result = run_campaign(row, stream=not resume, resume_id=resume)
        if resume and result.get("status") != "completed":
            log.warning("resumed interaction %s failed (%s); starting a new research", resume, result.get("error"))
            result = run_campaign(row, stream=True)
    finally:
        stop.set()
        log.info("uploaded %s files to gs://%s/%s/%s/", upload(cid, out), BUCKET, PREFIX, cid)

    log.info("%s: status=%s error=%s", cid, result.get("status"), result.get("error"))
    return 0 if result.get("status") == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
