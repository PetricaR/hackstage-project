#!/usr/bin/env bash
#
# one-brief launcher.
#
#   ./start.sh            dev mode  — hot-reload backend + Vite dev server
#   ./start.sh serve      single process — builds the SPA, serves everything on :8000
#   ./start.sh docker     docker compose up --build
#   ./start.sh test       full check: pytest, ruff, tsc, oxlint
#   ./start.sh stop       stop anything this script started
#
# Flags:
#   --open                open the browser once the app is healthy
#   --port N              backend port (default 8000)
#   --frontend-port N     Vite dev-server port (default 5173, dev mode only)
#   --clean               wipe the local database and stored assets first

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

BACKEND_DIR="$PWD/backend"
FRONTEND_DIR="$PWD/frontend"
BACKEND_PORT=8000
FRONTEND_PORT=5173
OPEN_BROWSER=false
CLEAN=false
MODE=""

# --- pretty output ------------------------------------------------------------
if [[ -t 1 ]]; then
  BOLD=$'\033[1m'; DIM=$'\033[2m'; RED=$'\033[31m'; GREEN=$'\033[32m'
  YELLOW=$'\033[33m'; BLUE=$'\033[34m'; RESET=$'\033[0m'
else
  BOLD=''; DIM=''; RED=''; GREEN=''; YELLOW=''; BLUE=''; RESET=''
fi

say()  { printf '%s\n' "${BLUE}▸${RESET} $*"; }
ok()   { printf '%s\n' "${GREEN}✓${RESET} $*"; }
warn() { printf '%s\n' "${YELLOW}!${RESET} $*"; }
die()  { printf '%s\n' "${RED}✗${RESET} $*" >&2; exit 1; }

# --- args ---------------------------------------------------------------------
while [[ $# -gt 0 ]]; do
  case "$1" in
    dev|serve|docker|test|stop) MODE="$1"; shift ;;
    --open)  OPEN_BROWSER=true; shift ;;
    --clean) CLEAN=true; shift ;;
    --port)  BACKEND_PORT="${2:?--port needs a value}"; shift 2 ;;
    --frontend-port) FRONTEND_PORT="${2:?--frontend-port needs a value}"; shift 2 ;;
    -h|--help) sed -n '3,15p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) die "unknown argument: $1  (try --help)" ;;
  esac
done
MODE="${MODE:-dev}"

# --- toolchain ----------------------------------------------------------------
# Homebrew isn't always on PATH in non-login shells (and a stale VIRTUAL_ENV makes uv
# warn on every call), so normalise the environment before doing anything else.
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
unset VIRTUAL_ENV

need() {
  command -v "$1" >/dev/null 2>&1 || die "$1 not found on PATH. $2"
}

# --- process handling ---------------------------------------------------------
PIDS=()

cleanup() {
  local pid
  for pid in "${PIDS[@]:-}"; do
    [[ -n "$pid" ]] && kill "$pid" 2>/dev/null || true
  done
  # Give children a moment to exit before the shell does.
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# A single port can have several listeners — uvicorn --reload runs a reloader plus a
# worker — so this always returns a space-separated list, never a lone PID.
port_pids() { lsof -ti "tcp:$1" -sTCP:LISTEN 2>/dev/null | tr '\n' ' ' | sed 's/ $//' || true; }

kill_pids() {
  local pid
  for pid in $1; do kill "$pid" 2>/dev/null || true; done
}

free_port() {
  local port="$1" label="$2" flag="$3" pids reply
  pids="$(port_pids "$port")"
  [[ -z "$pids" ]] && return 0

  warn "port $port ($label) is already in use by PID(s): $pids"

  # Only prompt when there's a terminal to prompt on; otherwise fail loudly rather than
  # silently killing something the user didn't ask us to touch.
  if [[ -t 0 ]]; then
    read -r -p "  kill and continue? [y/N] " reply || reply=n
  else
    reply=n
  fi
  [[ "$reply" =~ ^[Yy]$ ]] ||
    die "port $port is occupied — run './start.sh stop', or pass $flag N"

  kill_pids "$pids"
  for _ in {1..25}; do
    [[ -z "$(port_pids "$port")" ]] && { ok "freed port $port"; return 0; }
    sleep 0.2
  done
  die "could not free port $port (PID(s): $(port_pids "$port"))"
}

wait_for_health() {
  for _ in {1..60}; do
    if [[ -n "$(port_pids "$BACKEND_PORT")" ]]; then return 0; fi
    sleep 0.5
  done
  return 1
}

# --- setup steps --------------------------------------------------------------
ensure_env() {
  if [[ ! -f "$BACKEND_DIR/.env" ]]; then
    cp "$BACKEND_DIR/.env.example" "$BACKEND_DIR/.env"
    warn "created backend/.env from .env.example (stub mode — no Gemini calls)"
  fi
}

ensure_backend() {
  need uv "Install it: brew install uv  —  https://docs.astral.sh/uv/"
  say "syncing backend dependencies"
  (cd "$BACKEND_DIR" && uv sync --quiet)
  ok "backend ready"
}

ensure_frontend() {
  need node "Install it: brew install node"
  need npm "Install it: brew install node"
  if [[ ! -d "$FRONTEND_DIR/node_modules" ]]; then
    say "installing frontend dependencies (first run, this takes a moment)"
    (cd "$FRONTEND_DIR" && npm install --silent)
  fi
  ok "frontend ready"
}

build_frontend() {
  say "building the SPA into backend/static"
  (cd "$FRONTEND_DIR" && npm run build >/dev/null)
  ok "SPA built"
}

do_clean() {
  $CLEAN || return 0
  say "clearing local database and stored assets"
  rm -f "$BACKEND_DIR"/*.db
  rm -rf "$BACKEND_DIR/storage"
  ok "cleaned"
}

gemini_mode() {
  # Report whether real generation is on, so it's never a surprise at demo time.
  if [[ -f "$BACKEND_DIR/.env" ]] && grep -q "USE_STUB_GEMINI=false" "$BACKEND_DIR/.env"; then
    ok "Gemini is live"
  else
    warn "running in ${BOLD}stub mode${RESET} — no Gemini calls."
    printf '  %s\n' "${DIM}Set GEMINI_API_KEY and USE_STUB_GEMINI=false in backend/.env for real generation.${RESET}"
  fi
}

open_browser() {
  $OPEN_BROWSER || return 0
  command -v open >/dev/null 2>&1 && open "$1" || true
}

banner() {
  printf '\n%s\n' "${BOLD}one-brief${RESET} ${DIM}— campaign visual studio${RESET}"
  printf '%s\n\n' "${DIM}mode: $MODE${RESET}"
}

# --- modes --------------------------------------------------------------------
mode_dev() {
  ensure_env; do_clean; ensure_backend; ensure_frontend
  free_port "$BACKEND_PORT" "backend" --port
  free_port "$FRONTEND_PORT" "vite" --frontend-port

  say "starting backend (reload) on :$BACKEND_PORT"
  (cd "$BACKEND_DIR" && exec uv run uvicorn main:app --reload --port "$BACKEND_PORT") &
  PIDS+=($!)

  if ! wait_for_health; then
    die "backend did not become healthy — check the output above"
  fi
  ok "backend healthy"
  gemini_mode

  say "starting Vite dev server on :$FRONTEND_PORT"
  (cd "$FRONTEND_DIR" && exec npm run dev -- --port "$FRONTEND_PORT" --strictPort) &
  PIDS+=($!)

  sleep 2
  printf '\n%s\n' "  ${BOLD}${GREEN}▶ open http://localhost:$FRONTEND_PORT${RESET}"
  printf '%s\n'   "  ${DIM}api docs   http://localhost:$BACKEND_PORT/docs${RESET}"
  printf '%s\n\n' "  ${DIM}Ctrl-C to stop both.${RESET}"

  wait
}

mode_serve() {
  ensure_env; do_clean; ensure_backend; ensure_frontend
  build_frontend
  free_port "$BACKEND_PORT" "backend" --port

  say "starting single process on :$BACKEND_PORT"
  (cd "$BACKEND_DIR" && exec uv run uvicorn main:app --host 0.0.0.0 --port "$BACKEND_PORT") &
  PIDS+=($!)

  if ! wait_for_health; then
    die "backend did not become healthy — check the output above"
  fi
  ok "backend healthy"
  gemini_mode

  printf '\n%s\n' "  ${BOLD}${GREEN}▶ open http://localhost:$BACKEND_PORT${RESET}"
  printf '%s\n'   "  ${DIM}api docs   http://localhost:$BACKEND_PORT/docs${RESET}"
  printf '%s\n\n' "  ${DIM}Ctrl-C to stop.${RESET}"
  open_browser "http://localhost:$BACKEND_PORT"

  wait
}

mode_docker() {
  need docker "Install Docker Desktop, or use ./start.sh serve instead."
  docker info >/dev/null 2>&1 || die "the Docker daemon isn't running — start Docker Desktop."

  # Passed through to the container by docker-compose.yml.
  if [[ -f "$BACKEND_DIR/.env" ]]; then
    set -a; # shellcheck disable=SC1091
    source "$BACKEND_DIR/.env"; set +a
  fi
  export GEMINI_API_KEY="${GEMINI_API_KEY:-}"
  export USE_STUB_GEMINI="${USE_STUB_GEMINI:-true}"

  [[ -z "$GEMINI_API_KEY" ]] && warn "no GEMINI_API_KEY — the container will run in stub mode"

  say "building and starting containers"
  # Ctrl-C should stop the stack, not just detach from the logs.
  trap 'docker compose down' EXIT INT TERM
  docker compose up --build
}

mode_test() {
  ensure_env; ensure_backend; ensure_frontend
  local failed=0

  say "ruff"
  (cd "$BACKEND_DIR" && uv run ruff check .) || failed=1
  say "pytest"
  (cd "$BACKEND_DIR" && uv run pytest -q) || failed=1
  say "tsc + vite build"
  (cd "$FRONTEND_DIR" && npm run build >/dev/null) || failed=1
  say "oxlint"
  (cd "$FRONTEND_DIR" && npx oxlint src) || failed=1

  if (( failed )); then
    die "some checks failed"
  fi
  ok "all checks passed"
}

mode_stop() {
  local stopped=0 pids port
  for port in "$BACKEND_PORT" "$FRONTEND_PORT"; do
    pids="$(port_pids "$port")"
    if [[ -n "$pids" ]]; then
      kill_pids "$pids"
      ok "stopped PID(s) $pids on port $port"
      stopped=1
    fi
  done
  if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
    docker compose down --remove-orphans 2>/dev/null && stopped=1 || true
  fi
  (( stopped )) || say "nothing was running"
}

banner
case "$MODE" in
  dev)    mode_dev ;;
  serve)  mode_serve ;;
  docker) mode_docker ;;
  test)   mode_test ;;
  stop)   mode_stop ;;
esac
