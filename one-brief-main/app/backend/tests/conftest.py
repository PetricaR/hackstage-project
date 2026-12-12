import io
import os
import sys
import tempfile
from pathlib import Path

import pytest

# Point the app at throwaway storage/DB and force stub mode BEFORE importing anything
# that reads settings.
_TMP = tempfile.mkdtemp(prefix="one-brief-tests-")
os.environ["USE_STUB_GEMINI"] = "true"
os.environ["GEMINI_API_KEY"] = ""
os.environ["STORAGE_DIR"] = str(Path(_TMP) / "storage")
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{Path(_TMP) / 'test.db'}"
# The pipeline reads the promotions feed for every brief it composes. Emptying the URL
# makes `packshot_sourcing.fetch_feed` a no-op, so no test reaches the live retailer API —
# a suite that hits it is slow, flaky, and asserts against whatever is on promotion today.
# `test_packshot_sourcing` puts it back and patches the transport underneath.
os.environ["CARREFOUR_PROMOTIONS_URL"] = ""

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from httpx import ASGITransport, AsyncClient  # noqa: E402
from PIL import Image  # noqa: E402

from core.db import engine, init_db  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
async def _database():
    await init_db()
    yield
    await engine.dispose()


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as async_client:
        yield async_client


@pytest.fixture
def png_bytes():
    """A small valid PNG for upload tests."""

    def _make(size=(64, 64), color=(200, 30, 40)):
        buf = io.BytesIO()
        Image.new("RGB", size, color).save(buf, format="PNG")
        return buf.getvalue()

    return _make


@pytest.fixture
async def brand(client):
    response = await client.post("/api/brands", json={"name": "Carrefour Test"})
    assert response.status_code == 201
    return response.json()
