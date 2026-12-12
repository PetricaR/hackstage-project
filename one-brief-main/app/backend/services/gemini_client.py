"""Lazily-constructed Gemini client.

Kept behind a function rather than a module-level global so tests can run without an API
key, and so `settings` changes (e.g. stub mode) take effect.
"""

from functools import lru_cache

from google import genai
from google.genai import types

from core.config import settings


@lru_cache
def get_client() -> genai.Client:
    if not settings.gemini_api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Set it in .env, or set USE_STUB_GEMINI=true "
            "to run the pipeline against deterministic stub responses."
        )
    return genai.Client(
        api_key=settings.gemini_api_key,
        # A request with no deadline is not a slow request, it is a stuck pipeline: the
        # background task never returns, the brief stays "composing" forever, and the
        # failure is invisible to everything that could report it.
        http_options=types.HttpOptions(
            timeout=int(settings.gemini_timeout_seconds * 1000)
        ),
    )
