# campaign-research (Cloud Run Job)

Gemini Deep Research for the campaigns in `data/campaigns/campaigns.csv`, one Cloud Run task per campaign.

- Project `global-records-group-e-dev`, region `europe-west1`, job `campaign-research`
- Output: `gs://global-records-group-e-dev-campaign-research/data_campaigns/<campaign_id>/` (the local copy is `data/campaigns/`)
- `GEMINI_API_KEY` comes from Secret Manager (synced from `.env` by `deploy.sh`)

```bash
bash pipelines/campaign_research/cloud_job/deploy.sh                      # build + create/update the job (re-run after code/prompt/graph changes)
python pipelines/campaign_research/cloud_job/launch.py                    # every campaign without a local data/campaigns/<id>/ folder
python pipelines/campaign_research/cloud_job/launch.py --ids GR19-LIDL-POEM WBT-FUGITI
python pipelines/campaign_research/cloud_job/launch.py --sync             # bucket -> data/campaigns/ (only campaigns missing locally)
```

Retries are safe: a task downloads its folder from the bucket first; a completed campaign is skipped,
an unfinished interaction is resumed (not started again). The folder is uploaded every 2 minutes.

After `--sync`, re-check YouTube locally (YouTube often blocks cloud IPs):
`python pipelines/campaign_research/run_campaign_research.py --campaign-id <id> --youtube`.
