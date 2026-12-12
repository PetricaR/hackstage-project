# ig_scraper — Instagram scraper as a Cloud Run Job

Takes the same input as `apify/instagram-scraper` and writes items in the same shape (JSONL). Results go to GCS and to the BigQuery table `warehouse_dev.instagram_items`. It uses [instaloader](https://instaloader.github.io/) for Instagram access.

## What works

| `resultsType` | Logged out | With `INSTA_SESSION_ID` |
| --- | --- | --- |
| `details` profile (bio, followers, verified, latest 12 posts) | yes (no `externalUrl`) | yes |
| `details` post / reel URL | yes (no video view counts) | yes |
| `posts` / `reels` for a profile, with `onlyPostsNewerThan` | yes (tested 20 posts) | yes |
| `comments` (post URLs) | no: Instagram returns "login required" | yes (tested, with replies) |
| `mentions` (posts that tag a profile) | usually no | yes |
| hashtags, places, `search` | usually no | yes |

Tested from a laptop, logged out: profile details, 20 posts, a single reel. Comments failed with "login required". Nothing has been tested yet from Cloud Run IPs or with a session. Instagram is stricter with datacenter IPs, so see "Limits" below.

## Run locally

```bash
pip install -r requirements.txt
python main.py inputs/example_posts.json          # writes out/<run_id>/task-0000.jsonl
```

## Deploy

```bash
./deploy.sh        # uses the gcloud default project, europe-west1
```

This creates the Artifact Registry repo, bucket `<project>-instagram`, service account `ig-scraper` and the job, and gives the service account BigQuery and bucket access.

## Run many profiles in parallel

```bash
# profiles.txt: one username or URL per line (or a CSV with a username/url/instagram column)
python launch.py --profiles profiles.txt --type posts --limit 100 --since 2026-01-01
python launch.py --profiles profiles.txt --type details --per-task 5     # 5 profiles per task
python launch.py --input inputs/example_posts.json --wait                # Apify-style JSON input
python launch.py --profiles profiles.txt --dry-run                       # just print the command
```

`launch.py` counts the profiles, uploads the input to `gs://<bucket>/inputs/` and starts one execution with `--tasks = profiles / per-task`. By default each profile gets its own task, which means its own container, its own retry and usually its own outbound IP. Up to `PARALLELISM` tasks (20, set in `deploy.sh`) run at the same time. The rest wait in the queue.

Each task writes `gs://<bucket>/instagram/<execution>/task-NNNN.jsonl` and appends its rows to BigQuery. Every task runs one BigQuery load job, and BigQuery allows 1,500 load jobs per table per day. For lists of several hundred profiles run several times a day, use `--per-task 5` or more.

Manual equivalent: `gcloud run jobs execute ig-scraper --region europe-west1 --tasks N --update-env-vars JOB_INPUT_URI=gs://...`.

```sql
SELECT JSON_VALUE(data.shortCode) AS code, owner_username, item_timestamp,
       INT64(data.likesCount) AS likes, JSON_VALUE(data.caption) AS caption
FROM warehouse_dev.instagram_items
WHERE results_type = 'posts' AND NOT is_error
QUALIFY ROW_NUMBER() OVER (PARTITION BY entity_id ORDER BY collected_at DESC) = 1;
```

Each run appends rows and never overwrites them, so re-scraping a post gives you a likes/comments history over time.

To run on a schedule, use Cloud Scheduler with an HTTP target `POST https://run.googleapis.com/v2/projects/<p>/locations/europe-west1/jobs/ig-scraper:run`, with OAuth as a service account that has `roles/run.invoker`.

## Logged-in session: `INSTA_SESSION_ID`

The scraper logs in with the `sessionid` cookie of an instagram.com browser session (DevTools → Application → Cookies → `sessionid`). Put it in the project's `.env`:

```bash
INSTA_SESSION_ID="6731...%3A...%3A..."
```

- Locally, `main.py` reads it from the nearest `.env`.
- `./deploy.sh` copies it into Secret Manager as `INSTA_SESSION_ID` (a new version on each deploy) and gives it to the job as an environment variable. After you refresh the cookie in `.env`, run `./deploy.sh` again.
- The session is checked at startup. If it has expired, the job logs a warning and continues logged out.

Use a dedicated account, not a personal or brand account. Automated use breaks Instagram's terms, and the account can be checkpointed or banned. Every parallel task uses the same session, so very high parallelism with one account is the fastest way to get it flagged. A cookie created on your laptop and then used from Google IPs can also trigger a checkpoint.

## Limits compared with Apify

- Apify routes requests through large residential proxy pools and account pools, and maintains the scraper as Instagram changes. This job does neither. When Instagram rate-limits or blocks a task, the job records a `rate_limited` / `login_required` error item and stops that task. It does not try to get around the block.
- Speed: about 5 s per post (instaloader paces requests, and some fields cost an extra request). 100 posts per profile is about 8 min per task. Many profiles run in parallel as separate tasks (see above).
- When instaloader breaks after an Instagram change, update it: `pip install -U instaloader`, then redeploy.
- Only public content is scraped. Private profiles return a `private` error item.
