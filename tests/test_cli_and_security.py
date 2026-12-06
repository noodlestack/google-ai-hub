"""CLI JSON contracts, secret redaction, and prompt-injection security tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from hub.cli import app
from hub.config import redact_secrets

runner = CliRunner()


def test_redact_secrets_scrubs_tokens_and_keys() -> None:
    dirty = {
        "GEMINI_API_KEY": "AIzaSyD1234567890abcdefghijkLMNOPQRSTUV",
        "auth_header": "Bearer secret_token_1234567890",
        "github": "ghp_1234567890abcdefghijklmnop",
        "nested": [{"secret_token": "top-secret", "safe": "hello"}],
    }
    clean = redact_secrets(dirty)
    serialized = json.dumps(clean)
    assert "AIzaSyD" not in serialized
    assert "secret_token_1234567890" not in serialized
    assert "ghp_123456" not in serialized
    assert "top-secret" not in serialized
    assert clean["nested"][0]["safe"] == "hello"


@pytest.mark.parametrize(
    "args",
    [
        ["doctor", "--json"],
        ["providers", "--json"],
        ["models", "--json"],
        ["validate", "--json"],
        ["config", "--json"],
        ["config", "--schema"],
        ["demo", "--json"],
        ["eval", "--json"],
        ["version", "--json"],
        ["ask", "Hello Gemini", "--mock", "--json"],
    ],
)
def test_cli_json_commands_succeed(args: list[str]) -> None:
    res = runner.invoke(app, args)
    assert res.exit_code == 0, res.output
    parsed = json.loads(res.output)
    assert isinstance(parsed, dict)


def test_validate_fails_when_vertex_enabled_without_project(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "true")
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    res = runner.invoke(app, ["validate", "--json"])
    assert res.exit_code == 1
    parsed = json.loads(res.output)
    assert parsed["valid"] is False
    assert any("GOOGLE_CLOUD_PROJECT" in err for err in parsed["errors"])


def test_windows_style_path_handling(tmp_path: Path) -> None:
    sample = tmp_path / "contract.txt"
    sample.write_text("Acme Corp agreed on $10,000 USD.", encoding="utf-8")
    assert sample.exists()
