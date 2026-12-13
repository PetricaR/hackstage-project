# Instagram official API → BigQuery

Cloud Run Job `instagram-api` (project `global-records-group-e-dev`, `europe-west1`). It reads followers and the latest 25 posts of each handle through Meta's Business Discovery API. No scraping, no Apify.

| Table in `warehouse_dev` | Content |
|---|---|
| `ig_handles` | the list; set `active = FALSE` to skip a handle |
| `ig_profiles` | one row per handle per read; `status` is `ok` or `unreadable` (personal, age-gated or missing account) |
| `ig_posts` | one row per post per read; `views` exists for reels only and includes paid views; an empty number means Instagram did not give it |

```bash
PYTHONPATH=src .venv/bin/python pipelines/scrapers/instagram_api/load_handles.py   # tables + list
bash pipelines/scrapers/instagram_api/deploy.sh                                    # build + deploy
gcloud run jobs execute instagram-api --region europe-west1 --project global-records-group-e-dev
```

- A handle is read again after 7 days (`REFRESH_DAYS`). Each read adds rows, so follower growth is a query over `ig_profiles`.
- Meta's hourly limit allowed about 60 accounts in the first test. The job waits 30 minutes at the limit and goes on; a new execution resumes from BigQuery.
- The token lasts about 60 days. Renew it before it expires, then run `deploy.sh` again to send it to Secret Manager:
  `PYTHONPATH=src python -m services.instagram_discovery --extend-token`
