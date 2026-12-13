#!/usr/bin/env bash
# Builds the image (Cloud Build) and creates/updates the Cloud Run service "wbt-influence-room". Safe to re-run.
#   bash deploy/deploy.sh                  public: anyone with the URL (default; the API has no login, so they spend your Gemini key)
#   ALLOW_PUBLIC=0 bash deploy/deploy.sh   private: only IAM-authorised Google accounts
#
# Open a private service in a browser through an authenticated local tunnel:
#   gcloud run services proxy wbt-influence-room --region europe-west1 --project global-records-group-e-dev --port 8090
set -euo pipefail
cd "$(dirname "$0")/.."  # repository root

PROJECT_ID="${PROJECT_ID:-global-records-group-e-dev}"
REGION="${REGION:-europe-west1}"
SERVICE="${SERVICE:-wbt-influence-room}"
REPO="${REPO:-hackstage}"
ALLOW_PUBLIC="${ALLOW_PUBLIC:-1}"
# Size: 4 CPUs speed up startup, compression and parallel work inside a request. MIN_INSTANCES=1 keeps one instance
# warm (no cold start), billed around the clock; MIN_INSTANCES=0 scales to zero.
CPU="${CPU:-4}"
MEMORY="${MEMORY:-4Gi}"
MIN_INSTANCES="${MIN_INSTANCES:-1}"
CACHE_BUCKET="${CACHE_BUCKET:-${PROJECT_ID}-wbt-influence-room-cache}"
SA_NAME="wbt-influence-room"
SA="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/${SERVICE}:$(date +%Y%m%d-%H%M%S)"

# A new service account takes a few seconds to be visible everywhere.
retry() { for _ in 1 2 3 4 5 6; do "$@" >/dev/null && return 0; sleep 10; done; return 1; }

gcloud iam service-accounts describe "$SA" --project "$PROJECT_ID" >/dev/null 2>&1 \
  || gcloud iam service-accounts create "$SA_NAME" --display-name "WBT Influence Room service" --project "$PROJECT_ID"

# Secrets: .env -> Secret Manager (new version only when the value changed). Never echoed.
# GEMINI_API_KEY is required; the others are optional and switch on the YouTube / Instagram radars.
SECRETS=()
sync_secret() {
  local name="$1" required="$2" val cur
  val="$(grep -E "^${name}=" .env 2>/dev/null | tail -1 | cut -d= -f2- | tr -d "\"' " || true)"
  if [[ -z "$val" ]]; then
    [[ "$required" == 1 ]] && { echo "$name missing in .env"; exit 1; }
    echo "  $name not set in .env: skipped"; return 0
  fi
  gcloud secrets describe "$name" --project "$PROJECT_ID" >/dev/null 2>&1 \
    || gcloud secrets create "$name" --replication-policy automatic --project "$PROJECT_ID" >/dev/null
  cur="$(gcloud secrets versions access latest --secret "$name" --project "$PROJECT_ID" 2>/dev/null || true)"
  [[ "$cur" == "$val" ]] || printf '%s' "$val" | gcloud secrets versions add "$name" --data-file=- --project "$PROJECT_ID" >/dev/null
  retry gcloud secrets add-iam-policy-binding "$name" --member "serviceAccount:$SA" \
    --role roles/secretmanager.secretAccessor --project "$PROJECT_ID"
  SECRETS+=("${name}=${name}:latest")
}
echo "==> Syncing secrets"
sync_secret GEMINI_API_KEY 1
sync_secret YOUTUBE_API_KEY 0
sync_secret INSTAGRAM_TOKEN 0

# Google Slides export signs in in the browser: the OAuth web client id is public, so a plain env var.
# Its "Authorized JavaScript origins" must include the service URL.
ENV_VARS="WBT_YT_CACHE_DIR=/app/var/cache/youtube,WBT_IG_CACHE_DIR=/app/var/cache/instagram,WBT_CACHE_PURGE=0"
GOOGLE_CLIENT_ID="$(grep -E "^GOOGLE_CLIENT_ID=" .env 2>/dev/null | tail -1 | cut -d= -f2- | tr -d "\"' " || true)"
[[ -n "$GOOGLE_CLIENT_ID" ]] && ENV_VARS+=",GOOGLE_CLIENT_ID=${GOOGLE_CLIENT_ID}" \
  || echo "  GOOGLE_CLIENT_ID not set in .env: Google Slides export off"

# The cache volume: YouTube and Instagram answers, so a restart or a deploy does not read (and pay quota for) them again.
# Only these. Sessions, prospects and brand feedback are private and the app has no login: they stay on the instance.
echo "==> Cache bucket gs://$CACHE_BUCKET"
gcloud storage buckets describe "gs://$CACHE_BUCKET" --project "$PROJECT_ID" >/dev/null 2>&1 \
  || gcloud storage buckets create "gs://$CACHE_BUCKET" --project "$PROJECT_ID" --location "$REGION" \
       --uniform-bucket-level-access --public-access-prevention --soft-delete-duration=0
# YouTube API policy: nothing is kept over 30 days. The bucket deletes it (no soft delete), the app skips its own purge.
LIFECYCLE="$(mktemp)"
echo '{"rule":[{"action":{"type":"Delete"},"condition":{"age":28}}]}' > "$LIFECYCLE"
gcloud storage buckets update "gs://$CACHE_BUCKET" --lifecycle-file "$LIFECYCLE" --project "$PROJECT_ID" >/dev/null
rm -f "$LIFECYCLE"
retry gcloud storage buckets add-iam-policy-binding "gs://$CACHE_BUCKET" --member "serviceAccount:$SA" \
  --role roles/storage.objectUser --project "$PROJECT_ID"
# uid/gid 65534 = nobody, the user the container runs as. Files once read are kept in memory (the file-cache volume).
# The app does not use file-cache itself, but it must be mounted too: otherwise the container does not start.
MOUNT_OPTIONS="uid=65534;gid=65534;metadata-cache-ttl-secs=600;cache-dir=cr-volume:file-cache;file-cache-max-size-mb=400"

# Minimal build context: never ships .env, var/ (private prospects/feedback), venvs or raw scrapes.
echo "==> Assembling build context"
CTX="$(mktemp -d)"; trap 'rm -rf "$CTX"' EXIT
mkdir -p "$CTX/src" "$CTX/data/talents/work"
rsync -a --exclude __pycache__ src/wbt_agent src/services "$CTX/src/"
rsync -a --exclude node_modules --exclude dist --exclude .vite src/web "$CTX/src/"
cp -R prompts "$CTX/"
cp deploy/Dockerfile "$CTX/"
rsync -a --exclude 'research_run/thoughts.log' data/campaigns data/graph data/graph_old data/forecast "$CTX/data/"
# The only file the app reads from data/talents: per-talent comments (audience quality).
rsync -a --include '*/' --include 'comments.csv' --exclude '*' data/talents/work/talents "$CTX/data/talents/work/"
echo "  context: $(du -sh "$CTX" | cut -f1)"

echo "==> Building $IMAGE"
gcloud builds submit "$CTX" --tag "$IMAGE" --project "$PROJECT_ID"

AUTH_FLAG="--no-allow-unauthenticated"
[[ "$ALLOW_PUBLIC" == 1 ]] && AUTH_FLAG="--allow-unauthenticated"

# One instance: chat sessions are kept on the instance's disk, so a second instance would not see them.
# Long timeout: agent answers are streamed over SSE.
# The startup probe loads the graph page, so the instance gets traffic only once the graph is in memory and compressed.
# No liveness probe: a slow tool can hold the event loop for a minute, and the probe would kill a healthy instance.
# The new revision gets no traffic until it passes the checks below.
EXISTS="$(gcloud run services list --region "$REGION" --project "$PROJECT_ID" --filter "metadata.name=$SERVICE" --format 'value(metadata.name)')"
echo "==> Deploying $SERVICE ($CPU CPU, $MEMORY)"
gcloud run deploy "$SERVICE" \
  --image "$IMAGE" \
  --region "$REGION" \
  --project "$PROJECT_ID" \
  --service-account "$SA" \
  "$AUTH_FLAG" \
  ${EXISTS:+--no-traffic} \
  --tag candidate \
  --execution-environment gen2 \
  --cpu "$CPU" \
  --memory "$MEMORY" \
  --min "$MIN_INSTANCES" \
  --max-instances 1 \
  --concurrency 80 \
  --timeout 3600 \
  --cpu-boost \
  --startup-probe "httpGet.path=/graph/kg/,httpGet.port=8080,periodSeconds=10,timeoutSeconds=10,failureThreshold=12" \
  --clear-volumes \
  --clear-volume-mounts \
  --add-volume "name=file-cache,type=in-memory,size-limit=512Mi" \
  --add-volume "name=api-cache,type=cloud-storage,bucket=${CACHE_BUCKET},mount-options=${MOUNT_OPTIONS}" \
  --add-volume-mount "volume=api-cache,mount-path=/app/var/cache" \
  --add-volume-mount "volume=file-cache,mount-path=/mnt/file-cache" \
  --update-env-vars "$ENV_VARS" \
  --set-secrets "$(IFS=,; echo "${SECRETS[*]}")"

URL="$(gcloud run services describe "$SERVICE" --region "$REGION" --project "$PROJECT_ID" --format 'value(status.url)')"
CANDIDATE="${URL/https:\/\//https://candidate---}"

echo "==> Checking $CANDIDATE"
AUTH=()
[[ "$ALLOW_PUBLIC" == 1 ]] || AUTH=(-H "Authorization: Bearer $(gcloud auth print-identity-token)")
for path in / /graph/kg/ /api/agent/info /api/radar/meta; do
  curl -fsS --compressed --retry 5 --retry-all-errors --max-time 60 ${AUTH[@]+"${AUTH[@]}"} -o /dev/null -w "  $path %{http_code} %{size_download} bytes %{time_total}s\n" "$CANDIDATE$path" \
    || { echo "Check failed on $path: traffic stays on the previous revision."; exit 1; }
done

gcloud run services update-traffic "$SERVICE" --to-latest --region "$REGION" --project "$PROJECT_ID" >/dev/null
gcloud run services update-traffic "$SERVICE" --remove-tags candidate --region "$REGION" --project "$PROJECT_ID" >/dev/null
echo "Deployed: $URL"
[[ "$ALLOW_PUBLIC" == 1 ]] || echo "Private. Open it with: gcloud run services proxy $SERVICE --region $REGION --project $PROJECT_ID --port 8090  ->  http://localhost:8090"
