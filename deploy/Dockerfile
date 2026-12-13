# WBT Influence Room: API + built UI in one Cloud Run service.
# The build context is assembled by deploy/deploy.sh (src/, prompts/, data/ subset). Never the repo root.

# ── UI: React + Vite → /web/dist ─────────────────────────────────────────────
FROM node:22-slim AS web
WORKDIR /web
COPY src/web/package.json src/web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY src/web/ ./
RUN npm run build

# ── API: FastAPI + Google ADK, serves /api/* and the UI ──────────────────────
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/src \
    WBT_TOKENS_DIR=/app/var/tokens \
    PORT=8080
WORKDIR /app
COPY src/wbt_agent/requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt
COPY src/wbt_agent src/wbt_agent
COPY src/services src/services
COPY prompts prompts
COPY data data
COPY --from=web /web/dist src/web/dist
# Runtime state (sessions, prospects, feedback) lives in var/: ephemeral on Cloud Run.
# The API caches are in var/cache, a Cloud Storage volume mounted by deploy.sh.
RUN mkdir -p var && chown -R nobody:nogroup var
USER nobody
EXPOSE 8080
CMD ["sh", "-c", "exec uvicorn wbt_agent.app:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
