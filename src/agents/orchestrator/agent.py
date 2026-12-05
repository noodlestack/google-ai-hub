"""Google ADK root agent wired to Hub extraction, research, and diagnostics tools."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from google.adk.agents.llm_agent import Agent

from hub.config import detect_auth, get_default_model, load_hub_env
from hub.extractor import extract_structured
from hub.researcher import run_research

load_hub_env()


def extract_document_data(text: str, preset: str = "contract") -> dict[str, Any]:
    """Extract structured entities from contracts, articles, or general documents via LangExtract."""
    return extract_structured(text=text, preset=preset)


def research_topic(topic: str, deep: bool = False) -> dict[str, Any]:
    """Research a topic on the web with Gemini Search grounding or Deep Research."""
    return run_research(topic=topic, deep=deep)


def check_stack_status() -> dict[str, Any]:
    """Inspect active Gemini authentication mode and installed Google AI stack tools."""
    return asdict(detect_auth())


root_agent = Agent(
    model=get_default_model(),
    name="google_ai_hub_orchestrator",
    description=(
        "Unified Google AI Stack orchestrator for structured extraction (LangExtract), "
        "cited web research (Gemini Search / Deep Research), and workflow automation."
    ),
    instruction=(
        "You are the Google AI Hub Orchestrator. Use `check_stack_status` to verify "
        "environment readiness, `extract_document_data` for contracts/articles/entities, "
        "and `research_topic` for cited web research."
    ),
    tools=[extract_document_data, research_topic, check_stack_status],
)
