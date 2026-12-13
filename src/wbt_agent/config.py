"""Paths and settings. Everything is overridable from the environment or the project .env."""
from __future__ import annotations

import os
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
if str(SRC) not in sys.path:  # `services` is a sibling package in src/
    sys.path.insert(0, str(SRC))

from services import paths  # noqa: E402

ROOT = paths.ROOT

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:  # pragma: no cover
    pass

# The Gemini API (key), not Vertex AI.
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "FALSE")
if os.environ.get("GEMINI_API_KEY") and not os.environ.get("GOOGLE_API_KEY"):
    os.environ["GOOGLE_API_KEY"] = os.environ["GEMINI_API_KEY"]

APP_NAME = "wbt_influence_room"
MODEL = os.environ.get("WBT_MODEL", "gemini-4-neon")
TOOL_MODEL = os.environ.get("WBT_TOOL_MODEL", MODEL)  # brief refinement / extraction
WEB_MODEL = os.environ.get("WBT_WEB_MODEL", "gemini-3.8-flash")  # Google Search sub-agent: facts and sources, fast
THINKING = os.environ.get("WBT_THINKING", "LOW")  # LOW | MEDIUM | HIGH: more thinking, slower steps
MAX_LLM_CALLS = int(os.environ.get("WBT_MAX_LLM_CALLS", "30"))

GRAPH_PAGE = Path(os.environ.get("WBT_GRAPH_PAGE", paths.GRAPH / "wbt/kg_bq/index.html"))
KG_PATH = Path(os.environ.get("WBT_KG_PATH", paths.GRAPH / "wbt/kg_bq/kg_graph.json"))
SOCIAL_CSV = paths.GRAPH_V1 / "wbt/wbt_talent_social.csv"
CAMPAIGNS_DIR = Path(os.environ.get("WBT_CAMPAIGNS_DIR", paths.CAMPAIGNS))
SESSIONS_DIR = Path(os.environ.get("WBT_SESSIONS_DIR", paths.SESSIONS))
EXPORTS_DIR = SESSIONS_DIR / "exports"
# YouTube radar: API answers cached 7 days, deleted after 30 (YouTube API Services Developer Policies III.E.4).
YT_CACHE_DIR = Path(os.environ.get("WBT_YT_CACHE_DIR", SESSIONS_DIR / "youtube_cache"))
# 0 where the storage itself deletes what is over 30 days old (the Cloud Run bucket): the purge opens every file.
CACHE_PURGE = os.environ.get("WBT_CACHE_PURGE", "1") == "1"
YT_DAILY_UNITS = int(os.environ.get("WBT_YT_DAILY_UNITS", "8000"))  # of the project's 10,000 a day
PROSPECTS_DIR = Path(os.environ.get("WBT_PROSPECTS_DIR", paths.PROSPECTS))  # private: in .gitignore
UI_DIST = Path(os.environ.get("WBT_UI_DIST", paths.SRC / "web/dist"))
PROMPT_PATH = paths.PROMPTS / "wbt_agent.md"
TALENTS_DIR = paths.TALENTS
LOCAL_USER = "local"
# Campaign effectiveness, rosters and discovery read every post in the graph3 tables, not only those in kg_graph.json.
MARKET_DIR = Path(os.environ.get("WBT_MARKET_DIR", paths.GRAPH / "kg"))
# Brand feedback: private, never in git or in the graph.
FEEDBACK_DIR = Path(os.environ.get("WBT_FEEDBACK_DIR", paths.FEEDBACK))
# BigQuery ML estimates (optional: without credentials the local estimate is used).
BQ_PROJECT = os.environ.get("WBT_BQ_PROJECT", "global-records-group-e-dev")
BQ_DATASET = os.environ.get("WBT_BQ_DATASET", "warehouse_dev")
BQ_ENABLED = os.environ.get("WBT_BQ_ENABLED", "0") == "1"
BQ_MAX_BYTES = int(os.environ.get("WBT_BQ_MAX_BYTES", str(200 * 1024 * 1024)))
BQ_CACHE_DIR = Path(os.environ.get("WBT_BQ_CACHE_DIR", SESSIONS_DIR / "bq_cache"))
# Google OAuth (Gmail drafts on the server, Slides in the browser). Local only: the API has no login.
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
OAUTH_REDIRECT = os.environ.get("WBT_OAUTH_REDIRECT", "http://localhost:8090/api/agent/oauth/callback")
TOKENS_DIR = Path(os.environ.get("WBT_TOKENS_DIR", Path.home() / ".wbt_influence_room" / "tokens"))
