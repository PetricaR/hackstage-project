# --- Stage 1: build the React SPA ---
# Keep this major version aligned with whatever wrote package-lock.json. npm 11 records
# placeholder entries (no "version" key) for unavailable optional platform deps, and npm 10
# rejects them with a bare `Invalid Version:` — so an older Node here fails `npm ci`.
FROM node:25-slim AS frontend

WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci

COPY frontend/ ./
# vite.config.ts writes to ../backend/static, so redirect the output for this stage.
RUN npm run build -- --outDir dist --emptyOutDir

# --- Stage 2: the backend, serving both the API and the built SPA ---
FROM python:3.12-slim AS runtime

# Pin this to a specific uv release before shipping to production — :latest can change
# under you between builds.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

# Build the venv against the image's own interpreter. Without this, a `.python-version`
# asking for a different minor makes uv download a managed CPython into /root — which the
# non-root runtime user below cannot read, so the venv dies with "No module named
# 'encodings'". Keep this pinned to the base image's Python.
ARG PYTHON=/usr/local/bin/python3.12

WORKDIR /app

# Dependencies first, so a source-only change doesn't reinstall the world.
# No `--mount=type=cache` here: Cloud Build's gcr.io/cloud-builders/docker step runs the
# legacy (non-BuildKit) builder and hard-fails on mount syntax. A cache mount would be dead
# weight there anyway, since every build starts on a fresh VM.
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev --python "$PYTHON"

COPY backend/ ./
COPY --from=frontend /build/dist ./static

RUN uv sync --frozen --no-dev --python "$PYTHON" \
    && mkdir -p /app/storage

# Runs as a non-root user; storage must be writable by it.
RUN useradd --create-home --uid 10001 app && chown -R app:app /app
USER app

EXPOSE 8000

# No secrets are baked in, and none can be: `.dockerignore` excludes `**/.env`, so the image has
# no .env and `GEMINI_API_KEY` has to arrive from the runtime environment. Missing, it is not a
# degraded start — every stage falls back to `services.stub` and the container serves placeholder
# artwork with invented prices — so `ENV=production` makes that a startup failure instead. Both
# variables are therefore required at run time:
#
#   docker run -e ENV=production -e GEMINI_API_KEY=... one-brief
#   gcloud run deploy one-brief --set-secrets GEMINI_API_KEY=gemini-api-key:latest \
#                               --set-env-vars ENV=production
#
# The HEALTHCHECK below cannot stand in for this. It asserts a 200 from /api/health and nothing
# else, and a keyless process answers that endpoint perfectly well — which is exactly how a
# revision generating fabricated campaigns got reported as healthy.

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/api/health').status==200 else 1)"

CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
