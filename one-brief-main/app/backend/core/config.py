from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration, read from environment / .env.

    Model IDs are settings rather than constants on purpose: Google ships new Gemini
    versions often, and swapping one should not require a code change.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Which kind of deployment this is. The only thing it decides is how hard a missing API
    # key fails — see `misconfigured` below. `app/docker-compose.yml` already sets it.
    #
    # A field rather than a bare `os.environ` read because `extra="ignore"` silently discards
    # anything not declared here: `ENV=production` was already being set in both `.env` and
    # compose, and was going nowhere.
    env: str = "development"

    # --- Gemini ---
    # Never has a value in this file and never gets one. In a container there is no `.env` at
    # all (`app/.dockerignore` excludes it), so this arrives from the runtime environment —
    # Cloud Run's secret bindings, or the host's env through compose.
    gemini_api_key: str = ""
    gemini_text_model: str = "gemini-3.6-flash"
    # One image model for every image this app makes: the scene render, the optional
    # touch-up, and the packshot stand-in the sourcing cascade falls back to. There was a
    # second setting for the touch-up, on a different model, and a second setting is a
    # second answer to "what drew this?" — which is the first question asked of any frame
    # that comes out wrong. Probed 2026-07-26: this model takes the `models/` prefix, all of
    # 1K/2K/4K, `thinking_level`, and every aspect ratio in `gemini_image._ASPECT_BY_RATIO`,
    # so nothing downstream had to be given up to consolidate on it.
    gemini_image_model: str = "models/gemini-3.1-flash-image"
    gemini_embedding_model: str = "gemini-embedding-2"
    embedding_dimensions: int = 768

    # The image model's two cost knobs, and between them the largest single lever on how
    # long a composition takes — stage 7 may render up to `MAX_SCENE_ATTEMPTS` times, so
    # whatever one render costs is paid again on every re-render.
    #
    # `2K` is oversampled for every format the studio ships: the largest delivered asset is
    # 1920x1080 and most are 1200 on the long edge, so a 2K frame is downscaled on the way
    # out (`formats.deliver`). `1K` renders at about the delivered size and is the setting
    # to reach for when throughput matters more than the last of the detail.
    #
    # Thinking is what the model spends on getting the typography right, which is exactly
    # what the pre-flight check fails a render for — and a copy defect does not cost the
    # difference between two thinking levels, it costs a whole re-render at 2K plus the
    # vision call that found it. So the expensive setting is the cheap one here, and the
    # place to buy speed back is `gemini_image_size`.
    gemini_image_size: str = "2K"
    gemini_image_thinking_level: str = "high"

    # Every Gemini call gets a deadline. Without one, a request that never returns hangs
    # the background task holding it: the brief sits at "composing" with no error, the
    # frontend polls it forever, and nothing in the system knows anything is wrong. Long
    # enough for a 2K image render, short enough that a stall surfaces as a failure.
    gemini_timeout_seconds: float = 240.0

    # How many times stage 7 may render a layout before keeping the best of them. The
    # ceiling only binds on renders that are actually failing — a layout whose copy is clean
    # and whose score clears `pipeline.SCENE_ACCEPT_SCORE` stops the loop on the spot — so
    # raising it costs nothing on a brief that renders well and buys another correction
    # round on one that does not. Three is about where a defect the model has been told
    # about twice stops being one it can fix.
    scene_max_attempts: int = 3

    # How many of a brief's output formats render at the same time. Each one is a full 2K
    # render and its review, so a brief asking for every format would otherwise open eleven
    # at once against the same rate limit. Three keeps a normal set — square, portrait,
    # story — finishing in about the time one of them takes.
    format_render_concurrency: int = 3

    # How many uploaded reference assets stage 4 analyses at once. No asset depends on any
    # other, so the only thing this trades against is the API's rate limit.
    reference_analysis_concurrency: int = 4

    # When true (or when no API key is present) the app runs against a deterministic
    # stub instead of the real Gemini API, so the whole pipeline is runnable offline.
    use_stub_gemini: bool = False

    # Off by default: the touch-up pass re-renders the whole frame, which forfeits the
    # pixel-exact packshot guarantee that compositing exists to provide.
    enable_image_touchup: bool = False

    # --- Packshot sourcing (services/packshot_sourcing.py) ---
    # Carrefour's own weekly promotion feed: the first and best place to look for a
    # product's packshot, because it is the retailer's own published asset.
    carrefour_promotions_url: str = (
        "https://c4paygcp.carrefour.ro/api/v3/Loyalty2020/promotions/weekly-promotions"
    )
    packshot_fetch_timeout: float = 30.0
    # The feed is one document per week covering every promoted product, so a per-product
    # fetch re-downloads the same megabytes. An hour is far shorter than the week it stands
    # for, and long enough that a whole brief resolves against a single download.
    promotions_cache_ttl: float = 3600.0
    packshot_web_candidates: int = 6
    # The last rung of the cascade produces a depiction of the product rather than a
    # photograph of it. Leave it on to keep the pipeline unblocked, turn it off where a
    # visual must never carry anything but a real packshot.
    enable_packshot_generation: bool = True

    # --- The offer block (services/offer_block.py) ---
    # The price lockup is typeset by the app rather than drawn by the image model. That
    # needs real font files: drop the brand's TTF/OTF in here and name them below. Anything
    # missing falls back to a bundled face, which is legible and internally consistent but
    # is not the brand's.
    brand_font_dir: str = "./fonts"
    brand_font_display: str = "Archivo-Black.ttf"
    brand_font_bold: str = "Archivo-Bold.ttf"
    brand_font_regular: str = "Archivo-Regular.ttf"

    # Off puts the offer block back in the image model's hands — the old behaviour, kept as
    # an escape hatch for a brand whose furniture is not fixed enough to template.
    enable_typeset_offer_block: bool = True

    # --- Storage ---
    database_url: str = "sqlite+aiosqlite:///./one_brief.db"
    storage_dir: str = "./storage"

    # --- Frontend ---
    static_dir: str = "static"

    @property
    def gemini_enabled(self) -> bool:
        return bool(self.gemini_api_key) and not self.use_stub_gemini

    @property
    def is_production(self) -> bool:
        return self.env.strip().lower() in {"production", "prod", "staging"}

    @property
    def misconfigured(self) -> str | None:
        """Why this process must not serve, or None if it may. Read at startup.

        There is exactly one condition, and it is the difference between two things that look
        identical from outside the process: stubs because somebody asked for them, and stubs
        because the key went missing.

        `gemini_enabled` is false either way, and every stage then calls `services.stub` — so a
        deployment with no key produces campaign visuals with invented prices on placeholder
        artwork, returns them through the same API, and reports `status: "ok"` on `/api/health`.
        The Dockerfile's HEALTHCHECK asserts nothing but that 200, so Docker and Cloud Run both
        call the revision healthy. The only signal was one `logger.warning` at startup, in a
        container whose logs nobody reads until something looks wrong — and nothing looks wrong.
        For a tool that typesets prices into advertising, "quietly making it up" is the one
        failure mode that must not be survivable.

        So stubs have to be asked for. `USE_STUB_GEMINI=true` is honoured everywhere, with or
        without a key. A missing key with no such request is a misconfiguration, and in a
        deployment it stops the process: a revision that fails to start is found at deploy time,
        which is where this belongs. In development it is left as a warning, so a fresh checkout
        with no `.env` still runs.
        """
        if self.gemini_api_key or self.use_stub_gemini:
            return None
        if not self.is_production:
            return None
        return (
            f"GEMINI_API_KEY is empty and USE_STUB_GEMINI is false, with ENV={self.env!r}. "
            "Refusing to start: without a key every stage falls back to stub responses, so "
            "this process would serve campaign visuals with invented prices and report itself "
            "healthy while doing it.\n"
            "Set the key in the runtime environment — there is no .env in the image, "
            "`app/.dockerignore` excludes it:\n"
            "  Cloud Run:  gcloud run deploy ... "
            "--set-secrets GEMINI_API_KEY=gemini-api-key:latest\n"
            "  Compose:    export GEMINI_API_KEY=... before `docker compose up`\n"
            "Or set USE_STUB_GEMINI=true to run this deployment on stubs deliberately."
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
