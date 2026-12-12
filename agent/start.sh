#!/usr/bin/env bash
# Start Agent Studio (apps/agent-ui) locally.
#
#   ./start.sh            Studio backend (imobiliare-studio on :8080) + Vite dev server (:3001)
#   ./start.sh --local    same, but without Google Cloud: local stores instead of
#                         Firestore, Gemini API key instead of Vertex AI, no Memory
#                         Bank, no Google MCP servers (Gmail, Drive, …)
#   ./start.sh --ui-only  only the Vite dev server (backend already running elsewhere)
#
# Env overrides:
#   AGENT_UI_PORT=3001                          Vite port
#   AGENT_API_PROXY_TARGET=http://localhost:8080  where /api and /oauth are proxied
#   GEMINI_ACT_STUDIO_AUTH=dev                  backend auth mode (dev = trust local caller, no IAP)
#   GEMINI_ACT_STUDIO_DEV_EMAIL=you@example.com  identity the dev backend uses
#   IMOBILIARE_REPO=/path/to/agent-ai-imobiliar   repo holding the backend (.venv, .env)
set -euo pipefail

UI_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Backend lives in the Imobiliare repo (this UI is a copy of its apps/agent-ui).
REPO_ROOT="${IMOBILIARE_REPO:-/Users/radanpetrica/PFA/Clients/personals/agent-ai-imobiliar}"
BACKEND_BIN="$REPO_ROOT/.venv/bin/imobiliare-studio"
DOTENV="$REPO_ROOT/.env"

UI_ONLY=false
LOCAL=false
for arg in "$@"; do
  case "$arg" in
    --ui-only) UI_ONLY=true ;;
    --local) LOCAL=true ;;
    -h|--help) sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $arg (try --help)" >&2; exit 1 ;;
  esac
done

# Homebrew's node is not on the default PATH in every shell.
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

export AGENT_UI_PORT="${AGENT_UI_PORT:-3001}"
export AGENT_API_PROXY_TARGET="${AGENT_API_PROXY_TARGET:-http://localhost:8080}"
BACKEND_PORT="${AGENT_API_PROXY_TARGET##*:}"
BACKEND_PORT="${BACKEND_PORT%%/*}"
# Locally there is no IAP in front of the backend; "dev" trusts the caller
# (ignored on Cloud Run). Without it every /api/agent/* call is rejected.
export GEMINI_ACT_STUDIO_AUTH="${GEMINI_ACT_STUDIO_AUTH:-dev}"

# The app's own settings read .env, but the Google client libraries (genai,
# Firestore, …) only look at the real environment. Export the keys they need
# from .env unless they are already set.
export_from_dotenv() {
  local key="$1" value
  [[ -n "${!key:-}" || ! -f "$DOTENV" ]] && return 0
  value="$(grep -E "^${key}=" "$DOTENV" | tail -1 | cut -d= -f2- | tr -d '"'"'"' ')"
  if [[ -n "$value" ]]; then
    export "$key=$value"
  fi
}

if $LOCAL; then
  # Firestore -> in-memory / JSON-file stores (tokens, profiles, MCP servers, usage).
  export GEMINI_ACT_TOKEN_STORE=memory
  # Vertex AI -> Gemini API with the key from .env.
  export GOOGLE_GENAI_USE_VERTEXAI=FALSE
  export_from_dotenv GEMINI_API_KEY
  if [[ -z "${GEMINI_API_KEY:-}" && -z "${GOOGLE_API_KEY:-}" ]]; then
    echo "--local needs a Gemini API key: set GEMINI_API_KEY in .env or the environment." >&2
    exit 1
  fi
  # Vertex AI Memory Bank off.
  export GEMINI_ACT_MEMORY_BANK_ID=""
  # Google MCP servers (Agent Registry, per project) off.
  export GEMINI_ACT_MCP_ENABLED=""
else
  export_from_dotenv GOOGLE_CLOUD_PROJECT
  export_from_dotenv GOOGLE_CLOUD_LOCATION
  export_from_dotenv GOOGLE_GENAI_USE_VERTEXAI
fi

command -v npm >/dev/null || { echo "npm not found — install Node.js first." >&2; exit 1; }

if [[ ! -d "$UI_DIR/node_modules" ]]; then
  echo "==> Installing npm dependencies"
  (cd "$UI_DIR" && npm install)
fi

BACKEND_PID=""
cleanup() {
  if [[ -n "$BACKEND_PID" ]] && kill -0 "$BACKEND_PID" 2>/dev/null; then
    echo "==> Stopping backend (pid $BACKEND_PID)"
    kill "$BACKEND_PID" 2>/dev/null || true
    wait "$BACKEND_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

if ! $UI_ONLY; then
  if lsof -iTCP:"$BACKEND_PORT" -sTCP:LISTEN >/dev/null 2>&1; then
    if curl -fsS -m 5 -o /dev/null "http://localhost:$BACKEND_PORT/api/agent/info" 2>/dev/null; then
      echo "==> Studio backend already running on :$BACKEND_PORT — reusing it (its mode is unchanged)"
    else
      echo "Port $BACKEND_PORT is taken by something that is not a working Studio backend" >&2
      echo "(e.g. imobiliare-agents). Stop it, or use AGENT_API_PROXY_TARGET=http://localhost:<port>." >&2
      exit 1
    fi
  else
    if [[ ! -x "$BACKEND_BIN" ]]; then
      echo "Backend not found at $BACKEND_BIN — run 'make install' from the repo root." >&2
      exit 1
    fi
    # Firestore / Vertex AI use Application Default Credentials; expired ones
    # make every /api/agent/* call hang in gRPC retries.
    if ! $LOCAL && command -v gcloud >/dev/null && ! gcloud auth application-default print-access-token >/dev/null 2>&1; then
      echo "Google Cloud credentials are missing or expired. Run:" >&2
      echo "  gcloud auth application-default login" >&2
      echo "or start without Google Cloud: ./start.sh --local" >&2
      exit 1
    fi
    MODE="cloud (project ${GOOGLE_CLOUD_PROJECT:-?})"
    $LOCAL && MODE="local"
    echo "==> Starting backend (imobiliare-studio, $MODE, auth=$GEMINI_ACT_STUDIO_AUTH) on :$BACKEND_PORT"
    (cd "$REPO_ROOT" && PORT="$BACKEND_PORT" "$BACKEND_BIN") &
    BACKEND_PID=$!

    for _ in $(seq 1 60); do
      lsof -iTCP:"$BACKEND_PORT" -sTCP:LISTEN >/dev/null 2>&1 && break
      kill -0 "$BACKEND_PID" 2>/dev/null || { echo "Backend exited during startup." >&2; exit 1; }
      sleep 0.5
    done
  fi
fi

echo "==> Agent Studio on http://localhost:$AGENT_UI_PORT (proxying /api -> $AGENT_API_PROXY_TARGET)"
cd "$UI_DIR"
npm run dev
