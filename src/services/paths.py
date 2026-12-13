"""Repository layout in one place. Import paths from here instead of building them from __file__.

    src/        application code (wbt_agent, services, web)
    pipelines/  offline jobs that produce data (research, graph build, scrapers)
    data/       versioned datasets (campaigns, talents, graph, graph_old)
    prompts/    prompts for the agent and the research pipeline
    var/        local runtime state, never committed (sessions, prospects, feedback)
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
PROMPTS = ROOT / "prompts"

DATA = ROOT / "data"
CAMPAIGNS = DATA / "campaigns"
TALENTS = DATA / "talents"
GRAPH = DATA / "graph"          # current knowledge graph (v3), built by pipelines/graph
GRAPH_V1 = DATA / "graph_old"   # earlier graph; still the source of wbt_talent_social.csv and the brand seed

VAR = ROOT / "var"
SESSIONS = VAR / "sessions"
PROSPECTS = VAR / "prospects"
FEEDBACK = VAR / "feedback"
