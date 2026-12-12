# Contributing

## Workflow

1. **Branch** from `main`: `feat/…`, `fix/…`, `chore/…` or `data/…` (for research runs and graph rebuilds).
2. **Build** locally with `make setup` and `make dev`.
3. **Test** with `make test`. Add a test in `tests/` for backend changes, and next to the component for UI changes.
4. **Open a pull request.** CI runs the backend tests, the UI tests and the UI build. Merge only when CI is green.
5. **Deploy** the Cloud Run jobs from `main` with `make deploy-research` or `make deploy-scraper`, and only when their code, prompt or input data changed.

## Conventions

- Application code goes in `src/`, offline jobs in `pipelines/`, datasets in `data/`, and documentation in `docs/`. [`docs/README.md`](docs/README.md) says where each kind of change goes.
- Build file paths from [`src/services/paths.py`](src/services/paths.py). The app's paths can also be set through `WBT_*` variables in `.env` (see [`config.py`](src/wbt_agent/config.py)).
- Never commit `.env`, `var/` or brand feedback. Secrets for the cloud jobs live in Secret Manager.
- When a pull request changes `data/`, say in its description which pipeline produced the change.
