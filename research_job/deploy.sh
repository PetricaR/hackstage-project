#!/usr/bin/env bash
# Builds the image and creates/updates the Cloud Run Job "campaign-research". Safe to re-run.
#   bash research_job/deploy.sh
set -euo pipefail
cd "$(dirname "$0")/.."

PROJECT_ID="${PROJECT_ID:-global-records-group-e-dev}"
REGION="${REGION:-europe-west1}"
JOB="${JOB:-campaign-research}"
REPO="${REPO:-hackstage}"
BUCKET="${BUCKET:-${PROJECT_ID}-campaign-research}"
SA_NAME="campaign-research"
SA="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/${JOB}:$(date +%Y%m%d-%H%M%S)"
PARALLELISM="${PARALLELISM:-10}"   # Deep Research runs at the same time; the rest wait in the queue

gcloud services enable run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com \
  storage.googleapis.com secretmanager.googleapis.com --project "$PROJECT_ID"

gcloud artifacts repositories describe "$REPO" --location "$REGION" --project "$PROJECT_ID" >/dev/null 2>&1 \
  || gcloud artifacts repositories create "$REPO" --repository-format docker --location "$REGION" --project "$PROJECT_ID"

gcloud storage buckets describe "gs://$BUCKET" >/dev/null 2>&1 \
  || gcloud storage buckets create "gs://$BUCKET" --location "$REGION" --project "$PROJECT_ID" \
       --uniform-bucket-level-access --public-access-prevention

gcloud iam service-accounts describe "$SA" --project "$PROJECT_ID" >/dev/null 2>&1 \
  || gcloud iam service-accounts create "$SA_NAME" --display-name "Campaign deep research job" --project "$PROJECT_ID"
gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" --member "serviceAccount:$SA" \
  --role roles/storage.objectAdmin >/dev/null

# GEMINI_API_KEY: .env -> Secret Manager (new version only when it changed). Never echoed.
KEY="$(grep -E '^GEMINI_API_KEY=' .env | head -1 | cut -d= -f2- | tr -d "\"' ")"
[[ -n "$KEY" ]] || { echo "GEMINI_API_KEY missing in .env"; exit 1; }
gcloud secrets describe GEMINI_API_KEY --project "$PROJECT_ID" >/dev/null 2>&1 \
  || gcloud secrets create GEMINI_API_KEY --replication-policy automatic --project "$PROJECT_ID"
CUR="$(gcloud secrets versions access latest --secret GEMINI_API_KEY --project "$PROJECT_ID" 2>/dev/null || true)"
[[ "$CUR" == "$KEY" ]] || printf '%s' "$KEY" | gcloud secrets versions add GEMINI_API_KEY --data-file=- --project "$PROJECT_ID" >/dev/null
unset KEY CUR
gcloud secrets add-iam-policy-binding GEMINI_API_KEY --member "serviceAccount:$SA" \
  --role roles/secretmanager.secretAccessor --project "$PROJECT_ID" >/dev/null

# Minimal build context (never ships .env or the venv)
CTX="$(mktemp -d)"; trap 'rm -rf "$CTX"' EXIT
mkdir -p "$CTX"/{services,data_campaigns,graph/data/wbt/kg_bq,research_job}
cp services/__init__.py services/campaign_research_service.py services/kg_postprocess.py services/youtube_check.py "$CTX/services/"
cp -R prompts "$CTX/"
cp data_campaigns/campaigns.csv data_campaigns/mmb_2026_awards.csv "$CTX/data_campaigns/"
cp graph/data/wbt/kg_bq/kg_graph.json "$CTX/graph/data/wbt/kg_bq/"
cp graph/data/wbt/wbt_talent_social.csv "$CTX/graph/data/wbt/"
cp research_job/main.py research_job/requirements.txt "$CTX/research_job/"
cp research_job/Dockerfile "$CTX/Dockerfile"
gcloud builds submit "$CTX" --tag "$IMAGE" --project "$PROJECT_ID"

gcloud run jobs deploy "$JOB" \
  --image "$IMAGE" \
  --region "$REGION" \
  --project "$PROJECT_ID" \
  --service-account "$SA" \
  --tasks 1 \
  --parallelism "$PARALLELISM" \
  --max-retries 3 \
  --task-timeout 4h \
  --cpu 1 \
  --memory 1Gi \
  --set-env-vars "BUCKET=${BUCKET},PREFIX=data_campaigns" \
  --set-secrets "GEMINI_API_KEY=GEMINI_API_KEY:latest"

echo "Deployed $JOB -> gs://$BUCKET/data_campaigns/"
