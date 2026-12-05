"""Cited web research workflows using Gemini Search Grounding and Deep Research."""

from __future__ import annotations

import time
from typing import Any

from pydantic import BaseModel, Field

from hub.config import generate_text_or_structured, get_default_model, get_genai_client


class ResearchSource(BaseModel):
    """A cited web source supporting the research report."""

    title: str = Field(description="Title or site name of the source.")
    url: str = Field(description="Canonical URL of the source.")
    relevance: str = Field(description="Brief note on what this source supports.")


class ResearchReport(BaseModel):
    """Structured cited research report."""

    topic: str = Field(description="Original research topic or question.")
    executive_summary: str = Field(description="Concise 2-4 sentence summary of findings.")
    key_findings: list[str] = Field(description="Bullet-ready factual findings with context.")
    sources: list[ResearchSource] = Field(description="Verified web sources cited in the report.")
    recommended_actions: list[str] = Field(description="Concrete next steps based on findings.")


def run_research(
    topic: str,
    deep: bool = False,
    model_id: str | None = None,
    poll_interval_sec: int = 10,
    max_wait_sec: int = 600,
) -> dict[str, Any]:
    """Run either fast Search-grounded research or background Deep Research."""
    if not deep:
        prompt = (
            f"Research the following topic using Google Search and URL Context. "
            f"Return a concise, factual, source-grounded report.\n\nTopic: {topic}"
        )
        result = generate_text_or_structured(
            prompt=prompt,
            model_id=model_id or get_default_model(),
            schema=ResearchReport,
            use_search=True,
        )
        return {
            "mode": "fast_search",
            "model": result["model"],
            "report": result["data"] or {"topic": topic, "raw_text": result["text"]},
            "interaction_id": result["interaction_id"],
        }

    client = get_genai_client(api_version="v1beta")
    interaction = client.interactions.create(
        agent="deep-research-preview-04-2026",
        input=f"Conduct comprehensive cited research on: {topic}",
        background=True,
    )

    deadline = time.monotonic() + max_wait_sec
    while time.monotonic() < deadline:
        current = client.interactions.get(interaction.id)
        if current.status == "completed":
            return {
                "mode": "deep_research",
                "model": "deep-research-preview-04-2026",
                "report": {
                    "topic": topic,
                    "markdown": current.output_text or "",
                },
                "interaction_id": current.id,
            }
        if current.status in {"failed", "cancelled"}:
            error_msg = getattr(current, "error", None) or current.status
            raise RuntimeError(f"Deep Research failed: {error_msg}")
        time.sleep(poll_interval_sec)

    raise TimeoutError(f"Deep Research interaction {interaction.id} exceeded {max_wait_sec}s.")
