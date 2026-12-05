"""Unit and integration smoke tests for google-ai-hub."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from starlette.applications import Starlette
from typer.testing import CliRunner

from agents.orchestrator.a2a_server import create_a2a_app
from agents.orchestrator.agent import root_agent
from hub.cli import app
from hub.config import detect_auth, load_hub_env
from hub.extractor import EXTRACTION_PRESETS, get_preset
from hub.researcher import ResearchReport


def test_package_imports() -> None:
    import a2a  # noqa: F401
    import google.adk  # noqa: F401
    from google import genai  # noqa: F401
    import langextract  # noqa: F401


def test_auth_detection_unconfigured(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for key in (
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "LANGEXTRACT_API_KEY",
        "GOOGLE_GENAI_USE_VERTEXAI",
        "GOOGLE_CLOUD_PROJECT",
    ):
        monkeypatch.delenv(key, raising=False)

    load_hub_env(env_path=tmp_path / ".env.missing")
    status = detect_auth(load_env=False)
    assert status.mode == "unconfigured"
    assert status.api_key_present is False
    assert status.vertex_configured is False


def test_auth_detection_and_env_bridging(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for key in (
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "LANGEXTRACT_API_KEY",
        "GOOGLE_GENAI_USE_VERTEXAI",
        "GOOGLE_CLOUD_PROJECT",
    ):
        monkeypatch.delenv(key, raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text("GEMINI_API_KEY=test-key-value\nGEMINI_MODEL=gemini-4-hydrogen\n", encoding="utf-8")

    load_hub_env(env_path=env_file)
    assert os.environ["GEMINI_API_KEY"] == "test-key-value"
    assert os.environ["GOOGLE_API_KEY"] == "test-key-value"
    assert os.environ["LANGEXTRACT_API_KEY"] == "test-key-value"

    status = detect_auth(load_env=False)
    assert status.mode == "api_key"
    assert status.api_key_present is True
    assert status.model == "gemini-4-hydrogen"


def test_auth_detection_vertex_ai(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "LANGEXTRACT_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "true")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "demo-gcp-project")

    status = detect_auth(load_env=False)
    assert status.mode == "vertex_ai"
    assert status.vertex_configured is True
    assert status.vertex_project == "demo-gcp-project"


def test_adk_root_agent_and_a2a_app() -> None:
    assert root_agent.name == "google_ai_hub_orchestrator"
    tool_names = {getattr(tool, "__name__", str(tool)) for tool in root_agent.tools}
    assert {"extract_document_data", "research_topic", "check_stack_status"} <= tool_names

    a2a_app = create_a2a_app(host="localhost", port=8080)
    assert isinstance(a2a_app, Starlette)


def test_extractor_presets_and_research_schema() -> None:
    assert {"contract", "article", "entities"} <= set(EXTRACTION_PRESETS)
    preset = get_preset("contract")
    assert len(preset.examples) >= 1
    with pytest.raises(ValueError):
        get_preset("unknown-preset")

    report = ResearchReport.model_validate(
        {
            "topic": "Gemini Stack",
            "executive_summary": "Summary text.",
            "key_findings": ["Finding 1"],
            "sources": [
                {
                    "title": "Google AI",
                    "url": "https://ai.google.dev",
                    "relevance": "Official docs",
                }
            ],
            "recommended_actions": ["Run hub doctor"],
        }
    )
    assert report.topic == "Gemini Stack"
    assert len(report.sources) == 1


def test_cli_doctor() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "Google AI Stack Hub" in result.stdout
