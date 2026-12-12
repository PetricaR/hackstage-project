"""One-Brief — Carrefour campaign-visual generator.

One process serves both the JSON API and the built React SPA. Route order matters: the
`/api` routers are registered first, and the catch-all StaticFiles mount goes last, so the
SPA fallback never shadows an API path.
"""

import logging
import re
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import FileResponse, Response

from api import routes_assets, routes_brands, routes_briefs, routes_products
from core.config import settings
from core.db import init_db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# The SPA polls these while background stages run (usePolling, every ~1.2s per open
# workspace), which buries every other line in the console.
_POLLED_PATHS = re.compile(
    r"^/api/(health|briefs/[^/]+/visual|brands/[^/]+/(references|dna))$"
)


class QuietPollingFilter(logging.Filter):
    """Drop uvicorn access-log lines for successful polls of the endpoints above.

    Anything that failed (>= 400) still gets logged, so a broken poll is still visible.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if not isinstance(args, tuple) or len(args) != 5:
            return True
        _, method, path, _, status = args
        try:
            failed = int(status) >= 400
        except (TypeError, ValueError):
            return True
        if method != "GET" or failed:
            return True
        return not _POLLED_PATHS.match(str(path).split("?", 1)[0])


logging.getLogger("uvicorn.access").addFilter(QuietPollingFilter())


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Before the database, before anything: a deployment with no API key must not come up. See
    # `Settings.misconfigured` — it would serve invented prices on stub artwork and report
    # itself healthy, and the only way to find out is to look at the pictures.
    problem = settings.misconfigured
    if problem:
        logger.critical(problem)
        raise RuntimeError(problem)

    await init_db()
    if not settings.gemini_enabled:
        logger.warning(
            "Gemini is not configured — running with stub responses. Every visual this "
            "process produces is placeholder artwork with invented copy. Set GEMINI_API_KEY "
            "in the environment (in a container: there is no .env in the image) for real "
            "generation."
        )
    yield


app = FastAPI(
    title="One-Brief",
    description="Generates Carrefour campaign visuals from a free-text marketing brief.",
    version="0.1.0",
    lifespan=lifespan,
)

# --- API routes first ---
app.include_router(routes_briefs.router, prefix="/api")
app.include_router(routes_brands.router, prefix="/api")
app.include_router(routes_products.router, prefix="/api")
app.include_router(routes_assets.router, prefix="/api")


@app.get("/api/health", tags=["meta"])
async def health() -> dict:
    """What this process is, including whether it is generating anything real.

    `gemini` is the field that matters and `stub` is not a detail: it means every visual this
    process returns is placeholder artwork carrying invented copy. It was already reported here,
    under `status: "ok"` — which is what let a keyless deployment pass the Dockerfile's
    HEALTHCHECK, since that asserts the 200 and nothing else.

    `env` is reported alongside it because the pair is the actual answer. Stub in development is
    the offline mode working as intended; stub in production is a broken deployment, and
    `Settings.misconfigured` stops that one from starting at all — so a process answering here
    on stubs in production is one that was told to, via `USE_STUB_GEMINI`.
    """
    return {
        "status": "ok",
        "env": settings.env,
        "gemini": "live" if settings.gemini_enabled else "stub",
        "text_model": settings.gemini_text_model,
        "image_model": settings.gemini_image_model,
        "touchup_enabled": settings.enable_image_touchup,
    }


# --- CORS for development & local access ---
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=".*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SPAStaticFiles(StaticFiles):
    """StaticFiles that falls back to index.html for unknown paths.

    `html=True` alone only serves index.html for directory paths, so a client-side route
    like /briefs/abc would 404 on a hard refresh. Anything under /api is left alone so a
    genuine API 404 stays a 404 instead of returning the SPA shell.
    """

    async def get_response(self, path: str, scope) -> Response:
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404 and not path.startswith("api"):
                return FileResponse(Path(self.directory) / "index.html")
            raise


# --- SPA last: this is a catch-all, so anything mounted after it is unreachable ---
_static = Path(settings.static_dir)
if _static.is_dir():
    app.mount("/", SPAStaticFiles(directory=_static, html=True), name="static")
else:
    logger.warning(
        "%s/ not found — API only. Build the frontend (npm run build) and copy dist/ here.",
        _static,
    )
