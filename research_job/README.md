# campaign-research (Cloud Run Job)

Gemini Deep Research for the campaigns in `data_campaigns/campaigns.csv`, one Cloud Run task per campaign.

- Project `global-records-group-e-dev`, region `europe-west1`, job `campaign-research`
- Output: `gs://global-records-group-e-dev-campaign-research/data_campaigns/<campaign_id>/` (same layout as locally)
- `GEMINI_API_KEY` comes from Secret Manager (synced from `.env` by `deploy.sh`)

```bash
bash research_job/deploy.sh                      # build + create/update the job (re-run after code/prompt/graph changes)
python research_job/launch.py                    # every campaign without a local data_campaigns/<id>/ folder
python research_job/launch.py --ids GR19-LIDL-POEM WBT-FUGITI
python research_job/launch.py --sync             # bucket -> data_campaigns/
```

Retries are safe: a task downloads its folder from the bucket first; a completed campaign is skipped,
an unfinished interaction is resumed (not started again). The folder is uploaded every 2 minutes.

After `--sync`, re-check YouTube locally (YouTube often blocks cloud IPs):
`python run_campaign_research.py --campaign-id <id> --youtube`.
