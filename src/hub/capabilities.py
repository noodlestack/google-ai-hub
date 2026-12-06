"""Machine-readable capability matrix for the Google AI Stack Hub."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class CapabilityRow(BaseModel):
    """Capabilities supported honestly by a single integration (no faked semantics)."""

    id: str
    repo: str
    stability: Literal["stable", "preview", "experimental", "local-mock"]
    text_generation: bool = True
    structured_output: bool = False
    streaming: bool = False
    tool_calling: bool = False
    multimodal_input: bool = False
    media_generation: bool = False
    embeddings: bool = False
    code_execution: bool = False
    agent_protocol: bool = False
    multitenancy: bool = False
    vertex_support: bool = False
    gemini_api_support: bool = False
    caching: bool = False
    safety_controls: bool = False
    thinking_controls: bool = False
    session_memory: bool = False
    observability: bool = False
    local_mock: bool = False


CAPABILITY_MATRIX: list[CapabilityRow] = [
    CapabilityRow(
        id="google-genai",
        repo="googleapis/python-genai",
        stability="stable",
        structured_output=True,
        streaming=True,
        tool_calling=True,
        multimodal_input=True,
        media_generation=True,
        embeddings=True,
        code_execution=True,
        vertex_support=True,
        gemini_api_support=True,
        caching=True,
        safety_controls=True,
        thinking_controls=True,
        session_memory=True,
        observability=True,
    ),
    CapabilityRow(
        id="google-adk",
        repo="google/adk-python",
        stability="stable",
        structured_output=True,
        streaming=True,
        tool_calling=True,
        multimodal_input=True,
        agent_protocol=True,
        vertex_support=True,
        gemini_api_support=True,
        session_memory=True,
        observability=True,
    ),
    CapabilityRow(
        id="langextract",
        repo="google/langextract",
        stability="stable",
        structured_output=True,
        vertex_support=True,
        gemini_api_support=True,
        observability=True,
    ),
    CapabilityRow(
        id="a2a-sdk",
        repo="google/A2A",
        stability="stable",
        streaming=True,
        agent_protocol=True,
        multitenancy=True,
        observability=True,
    ),
    CapabilityRow(
        id="genkit",
        repo="firebase/genkit",
        stability="stable",
        structured_output=True,
        streaming=True,
        tool_calling=True,
        multimodal_input=True,
        vertex_support=True,
        gemini_api_support=True,
        observability=True,
    ),
    CapabilityRow(
        id="gemini-cli",
        repo="google-gemini/gemini-cli",
        stability="stable",
        streaming=True,
        tool_calling=True,
        gemini_api_support=True,
        session_memory=True,
    ),
    CapabilityRow(
        id="langgraph",
        repo="google-gemini/gemini-fullstack-langgraph-quickstart",
        stability="preview",
        structured_output=True,
        streaming=True,
        tool_calling=True,
        gemini_api_support=True,
        session_memory=True,
        observability=True,
    ),
    CapabilityRow(
        id="mock",
        repo="noodlestack/google-ai-hub",
        stability="local-mock",
        structured_output=True,
        streaming=True,
        tool_calling=True,
        embeddings=True,
        safety_controls=True,
        observability=True,
        local_mock=True,
    ),
]


def get_capability_matrix() -> list[dict[str, object]]:
    """Return the capability matrix as JSON-serializable dictionaries."""
    return [row.model_dump() for row in CAPABILITY_MATRIX]
