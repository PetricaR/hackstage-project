"""Static-file serving: the SPA must be reachable without shadowing the API."""

from pathlib import Path

import pytest

from core.config import settings


@pytest.fixture
def built_frontend():
    """Skip unless the frontend has been built into backend/static."""
    index = Path(settings.static_dir) / "index.html"
    if not index.is_file():
        pytest.skip("frontend not built — run `npm run build` in ../frontend")
    return index


async def test_api_is_not_shadowed_by_the_spa_mount(client, built_frontend):
    """The catch-all mount is registered last, so /api must still resolve."""
    assert (await client.get("/api/health")).status_code == 200


async def test_unknown_api_path_stays_a_404(client, built_frontend):
    """A genuine API 404 must not return the SPA shell — that would mask bugs."""
    response = await client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert "<!doctype html>" not in response.text.lower()


async def test_spa_route_falls_back_to_index(client, built_frontend):
    """A hard refresh on a client-side route must serve the app, not 404."""
    response = await client.get("/briefs/some-id")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
