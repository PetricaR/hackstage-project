#!/usr/bin/env bash
# Builds the image and creates/updates the Cloud Run Job "instagram-api". Safe to re-run.
# Run load_handles.py once before it: the job's permissions are given on the tables that script creates.
#   bash pipelines/scrapers/instagram_api/deploy.sh
set -euo pipefail
cd "$(dirname "$0")/../../.."  # repository root

PROJECT_ID="${PROJECT_ID:-global-records-group-e-dev}"
REGION="${REGION:-europe-west1}"
DATASET="${DATASET:-warehouse_dev}"
JOB="${JOB:-instagram-api}"
REPO="${REPO:-hackstage}"
IG_USER_ID="${IG_USER_ID:-17841406927691396}"
SA_NAME="instagram-api"
SA="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/${JOB}:$(date +%Y%m%d-%H%M%S)"

# A new service account takes a few seconds to be visible everywhere.
retry() { for i in 1 2 3 4 5 6; do "$@" >/dev/null && return 0; sleep 10; done; return 1; }

gcloud iam service-accounts describe "$SA" --project "$PROJECT_ID" >/dev/null 2>&1 \
  || gcloud iam service-accounts create "$SA_NAME" --display-name "Instagram official API job" --project "$PROJECT_ID"
retry gcloud projects add-iam-policy-binding "$PROJECT_ID" --member "serviceAccount:$SA" --role roles/bigquery.jobUser --condition None

# Only its own three tables, not the whole dataset.
grant() { retry bq --project_id "$PROJECT_ID" query --use_legacy_sql=false \
  "GRANT \`roles/bigquery.$1\` ON TABLE \`$PROJECT_ID.$DATASET.$2\` TO 'serviceAccount:$SA'"; }
grant dataViewer ig_handles
grant dataEditor ig_profiles
grant dataEditor ig_posts

# INSTAGRAM_TOKEN: .env -> Secret Manager (new version only when it changed). Never echoed.
KEY="$(grep -E '^INSTAGRAM_TOKEN=' .env | tail -1 | cut -d= -f2- | tr -d "\"' ")"
[[ -n "$KEY" ]] || { echo "INSTAGRAM_TOKEN missing in .env"; exit 1; }
gcloud secrets describe INSTAGRAM_TOKEN --project "$PROJECT_ID" >/dev/null 2>&1 \
  || gcloud secrets create INSTAGRAM_TOKEN --replication-policy automatic --project "$PROJECT_ID"
CUR="$(gcloud secrets versions access latest --secret INSTAGRAM_TOKEN --project "$PROJECT_ID" 2>/dev/null || true)"
[[ "$CUR" == "$KEY" ]] || printf '%s' "$KEY" | gcloud secrets versions add INSTAGRAM_TOKEN --data-file=- --project "$PROJECT_ID" >/dev/null
unset KEY CUR
retry gcloud secrets add-iam-policy-binding INSTAGRAM_TOKEN --member "serviceAccount:$SA" \
  --role roles/secretmanager.secretAccessor --project "$PROJECT_ID"

# Minimal build context (never ships .env or the venv)
CTX="$(mktemp -d)"; trap 'rm -rf "$CTX"' EXIT
mkdir -p "$CTX/src/services"
cp src/services/__init__.py src/services/paths.py src/services/instagram_discovery.py "$CTX/src/services/"
cp pipelines/scrapers/instagram_api/{main.py,requirements.txt,Dockerfile} "$CTX/"
gcloud builds submit "$CTX" --tag "$IMAGE" --project "$PROJECT_ID"

# One task: Meta's limit is per app, so parallel tasks would only share it.
gcloud run jobs deploy "$JOB" \
  --image "$IMAGE" \
  --region "$REGION" \
  --project "$PROJECT_ID" \
  --service-account "$SA" \
  --tasks 1 \
  --max-retries 1 \
  --task-timeout 12h \
  --cpu 1 \
  --memory 512Mi \
  --set-env-vars "BQ_DATASET=${PROJECT_ID}.${DATASET},IG_USER_ID=${IG_USER_ID}" \
  --set-secrets "INSTAGRAM_TOKEN=INSTAGRAM_TOKEN:latest"

echo "Deployed. Run it with: gcloud run jobs execute $JOB --region $REGION --project $PROJECT_ID"
