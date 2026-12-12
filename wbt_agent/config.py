"""Paths and settings. Everything is overridable from the environment or the project .env."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # `services.kg_postprocess` lives at the project root
    sys.path.insert(0, str(ROOT))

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

GRAPH_PAGE = Path(os.environ.get("WBT_GRAPH_PAGE", ROOT / "graph3/data/wbt/kg_bq/index.html"))
KG_PATH = Path(os.environ.get("WBT_KG_PATH", ROOT / "graph3/data/wbt/kg_bq/kg_graph.json"))
SOCIAL_CSV = ROOT / "graph/data/wbt/wbt_talent_social.csv"
CAMPAIGNS_DIR = Path(os.environ.get("WBT_CAMPAIGNS_DIR", ROOT / "data_campaigns"))
SESSIONS_DIR = Path(os.environ.get("WBT_SESSIONS_DIR", ROOT / "data_sessions"))
EXPORTS_DIR = SESSIONS_DIR / "exports"
UI_DIST = Path(os.environ.get("WBT_UI_DIST", ROOT / "agent/dist"))
PROMPT_PATH = ROOT / "prompts/wbt_agent.md"
LOCAL_USER = "local"
