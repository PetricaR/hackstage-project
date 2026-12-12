"""The root agent: Influence Room strategist with workflow tools and a web-research sub-agent.

`google_search` is a model built-in and cannot sit next to function tools in the same agent,
so it lives in its own sub-agent, exposed to the root agent through AgentTool.
"""
from __future__ import annotations

from datetime import datetime
from functools import lru_cache
from zoneinfo import ZoneInfo

from google.adk import Agent
from google.adk.tools import google_search
from google.adk.tools.agent_tool import AgentTool

from wbt_agent import config
from wbt_agent.tools import WORKFLOW_TOOLS
from wbt_agent.workflow import after_tool, normalize_workflow, progress_line

EET = ZoneInfo("Europe/Bucharest")


def build_instruction(ctx) -> str:
    base = config.PROMPT_PATH.read_text(encoding="utf-8")
    wf = normalize_workflow(ctx.state.get("wbt") if ctx is not None else None)
    now = datetime.now(EET).strftime("%A %d %B %Y, %H:%M")
    # Curly braces in the recap must not be read as ADK state placeholders: this is a callable,
    # whose result ADK uses verbatim.
    return f"{base}\n\n## Context\nAcum: {now} (Europe/Bucharest).\n\n## Starea workflow-ului\n{progress_line(wf)}\n"


def build_web_research_agent() -> Agent:
    return Agent(
        name="web_research",
        model=config.MODEL,
        description=(
            "Caută pe web informații publice și recente despre un brand, o campanie sau un talent: canale active, "
            "campanii recente, presă, parteneriate. Primește o întrebare precisă și răspunde cu fapte și surse."
        ),
        instruction=(
            "Răspunzi în română, concis, doar cu fapte găsite prin google_search, fiecare cu sursa (URL). "
            "Dacă nu găsești ceva, spui că nu ai găsit. Nu speculezi."
        ),
        tools=[google_search],
    )


@lru_cache(maxsize=1)
def get_agent() -> Agent:
    return Agent(
        name=config.APP_NAME,
        model=config.MODEL,
        description="Strategul WBT Influence Room: brief, audit, hartă de influență, talente, strategie, campanie, raport.",
        instruction=build_instruction,
        tools=[*WORKFLOW_TOOLS, AgentTool(agent=build_web_research_agent())],
        after_tool_callback=after_tool,
    )


# `adk web` / `adk run` entry point.
root_agent = get_agent()
