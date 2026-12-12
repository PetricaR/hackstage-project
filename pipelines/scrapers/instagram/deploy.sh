#!/usr/bin/env bash
# Builds the image and creates/updates the Cloud Run Job. Safe to re-run.
set -euo pipefail

PROJECT_ID="${PROJECT_ID:-$(gcloud config get-value project 2>/dev/null)}"
REGION="${REGION:-europe-west1}"
JOB="${JOB:-ig-scraper}"
REPO="${REPO:-hackstage}"
BUCKET="${BUCKET:-${PROJECT_ID}-instagram}"
BQ_TABLE="${BQ_TABLE:-${PROJECT_ID}.warehouse_dev.instagram_items}"
SA_NAME="ig-scraper"
SA="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/${JOB}:$(date +%Y%m%d-%H%M%S)"
PARALLELISM="${PARALLELISM:-20}"       # tasks running at the same time (0 = as many as quota allows)
ENV_FILE="${ENV_FILE:-$(dirname "$0")/../.env}"   # INSTA_SESSION_ID is read from here

gcloud services enable run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com \
  bigquery.googleapis.com storage.googleapis.com secretmanager.googleapis.com --project "$PROJECT_ID"

gcloud artifacts repositories describe "$REPO" --location "$REGION" --project "$PROJECT_ID" >/dev/null 2>&1 \
  || gcloud artifacts repositories create "$REPO" --repository-format docker --location "$REGION" --project "$PROJECT_ID"

gcloud storage buckets describe "gs://$BUCKET" >/dev/null 2>&1 \
  || gcloud storage buckets create "gs://$BUCKET" --location "$REGION" --project "$PROJECT_ID" --uniform-bucket-level-access

DATASET="${BQ_TABLE#*.}"; DATASET="${DATASET%%.*}"
bq --project_id "$PROJECT_ID" show "$DATASET" >/dev/null 2>&1 \
  || bq --project_id "$PROJECT_ID" mk --location EU "$DATASET"

gcloud iam service-accounts describe "$SA" --project "$PROJECT_ID" >/dev/null 2>&1 \
  || gcloud iam service-accounts create "$SA_NAME" --display-name "Instagram scraper job" --project "$PROJECT_ID"
for role in roles/bigquery.jobUser roles/bigquery.dataEditor; do
  gcloud projects add-iam-policy-binding "$PROJECT_ID" --member "serviceAccount:$SA" --role "$role" --condition None >/dev/null
done
gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" --member "serviceAccount:$SA" --role roles/storage.objectAdmin >/dev/null

gcloud builds submit --tag "$IMAGE" --project "$PROJECT_ID" .

SECRET_FLAGS=()
ENV_VARS="OUTPUT_BUCKET=${BUCKET},BQ_TABLE=${BQ_TABLE}"
# Sync INSTA_SESSION_ID from .env into Secret Manager (a new version on every deploy, so a refreshed
# cookie in .env reaches the job), and expose it to the job as an env var. Never echoed.
SESSION_ID="$(grep -E '^INSTA_SESSION_ID=' "$ENV_FILE" 2>/dev/null | head -1 | cut -d= -f2- | tr -d "\"' " || true)"
if [[ -n "$SESSION_ID" ]]; then
  gcloud secrets describe INSTA_SESSION_ID --project "$PROJECT_ID" >/dev/null 2>&1 \
    || gcloud secrets create INSTA_SESSION_ID --replication-policy automatic --project "$PROJECT_ID"
  printf '%s' "$SESSION_ID" | gcloud secrets versions add INSTA_SESSION_ID --data-file=- --project "$PROJECT_ID" >/dev/null
  gcloud secrets add-iam-policy-binding INSTA_SESSION_ID --member "serviceAccount:$SA" \
    --role roles/secretmanager.secretAccessor --project "$PROJECT_ID" >/dev/null
  SECRET_FLAGS=(--set-secrets "INSTA_SESSION_ID=INSTA_SESSION_ID:latest")
  echo "INSTA_SESSION_ID synced to Secret Manager"
else
  echo "No INSTA_SESSION_ID in $ENV_FILE; the job will run logged out"
fi

gcloud run jobs deploy "$JOB" \
  --image "$IMAGE" \
  --region "$REGION" \
  --project "$PROJECT_ID" \
  --service-account "$SA" \
  --tasks 1 \
  --parallelism "$PARALLELISM" \
  --max-retries 1 \
  --task-timeout 3h \
  --cpu 1 \
  --memory 1Gi \
  --set-env-vars "$ENV_VARS" \
  ${SECRET_FLAGS[@]+"${SECRET_FLAGS[@]}"}

echo
echo "Deployed $JOB. Run it with:"
echo "  python launch.py --profiles profiles.txt --type posts --limit 100 --since 2026-01-01"
