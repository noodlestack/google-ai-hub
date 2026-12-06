"""Google ADK root agent wired to Hub extraction, research, loop execution, and diagnostics tools."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from google.adk.agents.llm_agent import Agent

from hub.config import detect_auth, get_loop_models, load_hub_env
from hub.extractor import extract_structured
from hub.loop import run_gemini_loop
from hub.researcher import run_research

load_hub_env()


def extract_document_data(text: str, preset: str = "contract") -> dict[str, Any]:
    """Extract structured entities from contracts, articles, or general documents via LangExtract."""
    return extract_structured(text=text, preset=preset)


def research_topic(topic: str, deep: bool = False) -> dict[str, Any]:
    """Research a topic on the web with Gemini Search grounding or Deep Research."""
    return run_research(topic=topic, deep=deep)


def run_autonomous_loop(
    task: str,
    max_iterations: int = 3,
    use_search: bool = False,
) -> dict[str, Any]:
    """Execute the Gemini 4 Loop Set (Neon plan/verify -> parallel Hydrogen workers -> Carbon deep job)."""
    return run_gemini_loop(task=task, max_iterations=max_iterations, use_search=use_search)


def check_stack_status() -> dict[str, Any]:
    """Inspect active Gemini authentication mode and installed Google AI stack tools."""
    return asdict(detect_auth())


root_agent = Agent(
    model=get_loop_models()["planner"],
    name="google_ai_hub_orchestrator",
    description=(
        "Unified Google AI Stack orchestrator supporting the Gemini 4 Loop Set "
        "(Neon planner/verifier, parallel Hydrogen workers, Carbon deep-job specialist), "
        "LangExtract extraction, and Search/Deep Research."
    ),
    instruction=(
        "You are the Google AI Hub Orchestrator (Neon). Use `check_stack_status` to verify "
        "environment readiness, `run_autonomous_loop` for complex multi-step tasks needing "
        "plan -> parallel build -> deep synthesis -> verify/revise loops, "
        "`extract_document_data` for contracts/articles/entities, and `research_topic` for cited web research."
    ),
    tools=[run_autonomous_loop, extract_document_data, research_topic, check_stack_status],
)
