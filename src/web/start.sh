#!/usr/bin/env bash
# Start the WBT agent studio locally: backend (wbt_agent, :8090) + Vite dev server (:3010).
#
#   ./start.sh            backend + UI
#   ./start.sh --ui-only  only the Vite dev server (backend already running)
#
# Env overrides: AGENT_UI_PORT=3010, AGENT_API_PROXY_TARGET=http://localhost:8090, WBT_MODEL=gemini-4-neon
set -euo pipefail

UI_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$UI_DIR/../.." && pwd)"
PY="$ROOT/.venv/bin/python"

UI_ONLY=false
for arg in "$@"; do
  case "$arg" in
    --ui-only) UI_ONLY=true ;;
    -h|--help) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $arg (try --help)" >&2; exit 1 ;;
  esac
done

export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
export AGENT_UI_PORT="${AGENT_UI_PORT:-3010}"
export AGENT_API_PROXY_TARGET="${AGENT_API_PROXY_TARGET:-http://localhost:8090}"
BACKEND_PORT="${AGENT_API_PROXY_TARGET##*:}"
BACKEND_PORT="${BACKEND_PORT%%/*}"

command -v npm >/dev/null || { echo "npm not found — install Node.js first." >&2; exit 1; }
[[ -d "$UI_DIR/node_modules" ]] || (cd "$UI_DIR" && npm install)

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
  if curl -fsS -m 3 "http://localhost:$BACKEND_PORT/healthz" 2>/dev/null | grep -q '"service":"wbt-agent"'; then
    echo "==> WBT backend already running on :$BACKEND_PORT — reusing it"
  elif lsof -iTCP:"$BACKEND_PORT" -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Port $BACKEND_PORT is taken by something else. Stop it or set AGENT_API_PROXY_TARGET." >&2
    exit 1
  else
    [[ -x "$PY" ]] || { echo "Backend venv missing: $PY (see src/wbt_agent/requirements.txt or run: make setup)" >&2; exit 1; }
    echo "==> Starting WBT backend on :$BACKEND_PORT"
    (cd "$ROOT" && PYTHONPATH="$ROOT/src" "$PY" -m uvicorn wbt_agent.app:app --host 127.0.0.1 --port "$BACKEND_PORT") &
    BACKEND_PID=$!
    for _ in $(seq 1 60); do
      curl -fsS -m 2 "http://localhost:$BACKEND_PORT/healthz" 2>/dev/null | grep -q wbt-agent && break
      kill -0 "$BACKEND_PID" 2>/dev/null || { echo "Backend exited during startup." >&2; exit 1; }
      sleep 0.5
    done
  fi
fi

echo "==> WBT agent studio on http://localhost:$AGENT_UI_PORT (proxying /api and /graph -> $AGENT_API_PROXY_TARGET)"
cd "$UI_DIR"
npm run dev -- --port "$AGENT_UI_PORT" --strictPort
