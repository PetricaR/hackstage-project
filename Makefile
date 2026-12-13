# One entry point per lifecycle step. `make help` lists them.
PY      ?= .venv/bin/python
PYENV   := PYTHONPATH=src
WEB     := src/web
export PATH := /opt/homebrew/bin:/usr/local/bin:$(PATH)

.DEFAULT_GOAL := help
.PHONY: help setup dev test test-api test-web lint build graph graph-page research deploy-app deploy-research deploy-scraper

help:  ## List the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-16s %s\n", $$1, $$2}'

# ── Build: environment ───────────────────────────────────────────────────────
setup:  ## Create .venv and install backend + UI dependencies
	test -x $(PY) || python3.12 -m venv .venv
	$(PY) -m pip install -r src/wbt_agent/requirements.txt ruff
	cd $(WEB) && npm install

dev:  ## Run the app locally: API on :8090, UI on http://localhost:3010
	./$(WEB)/start.sh

# ── Test ─────────────────────────────────────────────────────────────────────
test: test-api test-web  ## Run every test suite (no API key needed)

test-api:  ## Backend tests (pytest)
	$(PY) -m pytest

test-web:  ## UI tests (vitest)
	cd $(WEB) && npm test

lint:  ## Lint Python (ruff)
	$(PY) -m ruff check src tests pipelines

build:  ## Build the UI into src/web/dist (served by the API)
	cd $(WEB) && npm run build

# ── Data pipelines ───────────────────────────────────────────────────────────
graph:  ## Rebuild the knowledge graph in data/graph from data/talents + data/campaigns
	$(PY) pipelines/graph/build_kg3.py

graph-page:  ## Re-render only the graph page from the saved JSON
	$(PY) pipelines/graph/build_kg3.py --render-only

research:  ## Deep-research one campaign locally: make research CAMPAIGN=MMB26-COKE-TOUR
	@test -n "$(CAMPAIGN)" || (echo "usage: make research CAMPAIGN=<campaign_id>" && exit 1)
	$(PY) pipelines/campaign_research/run_campaign_research.py --campaign-id $(CAMPAIGN)

# ── Deploy (Google Cloud) ────────────────────────────────────────────────────
deploy-app:  ## Build and deploy the app (API + UI) as the public Cloud Run service wbt-influence-room
	bash deploy/deploy.sh

deploy-research:  ## Build and deploy the campaign-research Cloud Run job
	bash pipelines/campaign_research/cloud_job/deploy.sh

deploy-scraper:  ## Build and deploy the Instagram scraper Cloud Run job
	cd pipelines/scrapers/instagram && bash deploy.sh
