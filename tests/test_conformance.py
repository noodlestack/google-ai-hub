"""Provider conformance and capability matrix tests for google-ai-hub."""

from __future__ import annotations

import pytest
from pydantic import BaseModel

from hub.capabilities import CAPABILITY_MATRIX, get_capability_matrix
from hub.providers import MockProvider, ProviderError


class _SampleContract(BaseModel):
    party: str
    value: int
    active: bool


def test_capability_matrix_has_all_integrations() -> None:
    ids = {row.id for row in CAPABILITY_MATRIX}
    assert {
        "google-genai",
        "google-adk",
        "langextract",
        "a2a-sdk",
        "genkit",
        "gemini-cli",
        "langgraph",
        "mock",
    } <= ids
    serialized = get_capability_matrix()
    assert len(serialized) == len(CAPABILITY_MATRIX)


def test_mock_provider_conformance_contract() -> None:
    provider = MockProvider()
    caps = provider.capabilities()
    assert caps.offline_mock is True
    assert caps.structured_output is True

    health = provider.health()
    assert health.healthy is True

    gen = provider.generate("Build an ADK tool", system_instruction="Be concise")
    assert gen.trace_id.startswith("trc_")
    assert gen.usage.total_tokens >= gen.usage.input_tokens
    assert "Mock response" in gen.text

    chunks = list(provider.stream("alpha beta gamma"))
    assert len(chunks) >= 3

    structured = provider.structured_result("Extract contract", _SampleContract)
    assert structured.data is not None
    validated = _SampleContract.model_validate(structured.data)
    assert validated.active is True

    vec = provider.embed("google ai hub")
    assert len(vec) == 16
    assert provider.count_tokens("one two three") == 3
    assert "mock-gemini-4-neon" in provider.list_models()


@pytest.mark.parametrize(
    ("fault", "expected_code"),
    [
        ("timeout", "TIMEOUT"),
        ("quota", "QUOTA_EXCEEDED"),
        ("auth", "AUTH_FAILED"),
    ],
)
def test_mock_provider_simulated_faults(fault: str, expected_code: str) -> None:
    provider = MockProvider(simulate_error=fault)  # type: ignore[arg-type]
    assert provider.health().healthy is False
    with pytest.raises(ProviderError) as exc_info:
        provider.generate("test")
    assert exc_info.value.code == expected_code


def test_mock_provider_malformed_structured_fault() -> None:
    provider = MockProvider(simulate_error="malformed")
    with pytest.raises(ProviderError) as exc_info:
        provider.structured_result("test", _SampleContract)
    assert exc_info.value.code == "MALFORMED_OUTPUT"
