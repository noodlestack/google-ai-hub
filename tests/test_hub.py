"""Unit and integration smoke tests for google-ai-hub."""

from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Any

import pytest
from starlette.applications import Starlette
from typer.testing import CliRunner

from agents.orchestrator.a2a_server import create_a2a_app
from agents.orchestrator.agent import root_agent
from hub.cli import app
from hub.config import detect_auth, get_loop_models, load_hub_env
from hub.extractor import EXTRACTION_PRESETS, get_preset
from hub.loop import (
    DeepJobOutput,
    FinalLoopAnswer,
    GeminiLoopEngine,
    LoopPlan,
    StepCheck,
    VerificationReport,
    WorkerOutput,
    WorkerTask,
)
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


def test_loop_models_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("GEMINI_PLANNER_MODEL", "GEMINI_WORKER_MODEL", "GEMINI_DEEP_MODEL", "GEMINI_VERIFIER_MODEL"):
        monkeypatch.delenv(key, raising=False)
    models = get_loop_models()
    assert models == {
        "planner": "gemini-4-neon",
        "worker": "gemini-4-hydrogen",
        "deep": "gemini-4-carbon",
        "verifier": "gemini-4-neon",
    }


def test_adk_root_agent_and_a2a_app() -> None:
    assert root_agent.name == "google_ai_hub_orchestrator"
    tool_names = {getattr(tool, "__name__", str(tool)) for tool in root_agent.tools}
    assert {
        "run_autonomous_loop",
        "extract_document_data",
        "research_topic",
        "check_stack_status",
    } <= tool_names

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


def _make_plan() -> LoopPlan:
    return LoopPlan(
        goal="Build and verify module",
        worker_tasks=[
            WorkerTask(
                worker_id="Worker A",
                title="Design API",
                instructions="Draft API endpoints.",
                acceptance_criteria=["Endpoints typed"],
            ),
            WorkerTask(
                worker_id="Worker B",
                title="Write Tests",
                instructions="Write integration tests.",
                acceptance_criteria=["Covers edge cases"],
            ),
        ],
        deep_job_brief="Synthesize API and tests into production guide.",
        global_acceptance_criteria=["All workers pass", "Production ready"],
    )


def test_gemini_loop_single_pass_verified() -> None:
    calls: list[dict[str, Any]] = []
    lock = threading.Lock()
    counter = 0

    def mock_runner(
        *,
        prompt: str,
        model_id: str,
        schema: type,
        use_search: bool,
        previous_interaction_id: str | None,
        store: bool,
        system_instruction: str,
    ) -> dict[str, Any]:
        nonlocal counter
        with lock:
            counter += 1
            iid = f"ix-{counter}"
            calls.append(
                {
                    "id": iid,
                    "model": model_id,
                    "schema": schema.__name__,
                    "prev": previous_interaction_id,
                    "store": store,
                    "prompt": prompt,
                }
            )
        if schema is LoopPlan:
            data = _make_plan().model_dump()
        elif schema is WorkerOutput:
            data = WorkerOutput(summary="Done", deliverable="Artifact", confidence=0.95).model_dump()
        elif schema is DeepJobOutput:
            data = DeepJobOutput(
                synthesis="Integrated",
                core_solution="Core solution",
                assumptions_and_risks=["None"],
            ).model_dump()
        elif schema is VerificationReport:
            data = VerificationReport(
                passed=True,
                step_checks=[
                    StepCheck(step_id="Worker A", passed=True, feedback="OK"),
                    StepCheck(step_id="Worker B", passed=True, feedback="OK"),
                    StepCheck(step_id="Deep Job", passed=True, feedback="OK"),
                ],
            ).model_dump()
        elif schema is FinalLoopAnswer:
            data = FinalLoopAnswer(
                executive_summary="Verified in 1 pass.",
                final_answer="Complete solution.",
                deliverables=["Worker A", "Worker B"],
                verification_notes=["All checks passed"],
            ).model_dump()
        else:
            raise AssertionError(f"Unexpected schema {schema}")
        return {"model": model_id, "text": "", "data": data, "interaction_id": iid}

    engine = GeminiLoopEngine(max_iterations=3, runner=mock_runner)
    result = engine.run("Build a typed API")

    assert result.status == "verified"
    assert result.iterations_run == 1
    assert all(c["store"] is True for c in calls)

    by_schema = {c["schema"]: c for c in calls}
    assert by_schema["LoopPlan"]["model"] == "gemini-4-neon"
    assert by_schema["LoopPlan"]["prev"] is None
    assert by_schema["DeepJobOutput"]["model"] == "gemini-4-carbon"
    assert by_schema["VerificationReport"]["model"] == "gemini-4-neon"
    assert by_schema["FinalLoopAnswer"]["model"] == "gemini-4-neon"

    worker_calls = [c for c in calls if c["schema"] == "WorkerOutput"]
    assert len(worker_calls) == 2
    assert all(c["model"] == "gemini-4-hydrogen" for c in worker_calls)
    assert all(c["prev"] == by_schema["LoopPlan"]["id"] for c in worker_calls)
    assert result.thread_id == result.interaction_chain[-1]


def test_gemini_loop_revises_failed_worker_until_verified() -> None:
    calls: list[dict[str, Any]] = []
    lock = threading.Lock()
    counter = 0
    verify_round = 0

    def mock_runner(
        *,
        prompt: str,
        model_id: str,
        schema: type,
        use_search: bool,
        previous_interaction_id: str | None,
        store: bool,
        system_instruction: str,
    ) -> dict[str, Any]:
        nonlocal counter, verify_round
        with lock:
            counter += 1
            iid = f"ix-{counter}"
            calls.append(
                {
                    "id": iid,
                    "model": model_id,
                    "schema": schema.__name__,
                    "prev": previous_interaction_id,
                    "prompt": prompt,
                }
            )
            if schema is VerificationReport:
                verify_round += 1
                current_round = verify_round
            else:
                current_round = verify_round

        if schema is LoopPlan:
            data = _make_plan().model_dump()
        elif schema is WorkerOutput:
            data = WorkerOutput(summary="Worker output", deliverable="Revised artifact", confidence=0.9).model_dump()
        elif schema is DeepJobOutput:
            data = DeepJobOutput(
                synthesis="Synthesis",
                core_solution="Deep core",
                assumptions_and_risks=[],
            ).model_dump()
        elif schema is VerificationReport:
            if current_round == 1:
                data = VerificationReport(
                    passed=False,
                    step_checks=[
                        StepCheck(step_id="Worker A", passed=True, feedback="Good"),
                        StepCheck(step_id="Worker B", passed=False, feedback="Add negative test cases"),
                        StepCheck(step_id="Deep Job", passed=True, feedback="Good"),
                    ],
                    failed_worker_ids=["Worker B"],
                    needs_deep_job_revision=False,
                    revision_instructions="Worker B must add negative test cases.",
                ).model_dump()
            else:
                data = VerificationReport(
                    passed=True,
                    step_checks=[
                        StepCheck(step_id="Worker A", passed=True, feedback="Good"),
                        StepCheck(step_id="Worker B", passed=True, feedback="Fixed"),
                        StepCheck(step_id="Deep Job", passed=True, feedback="Good"),
                    ],
                ).model_dump()
        elif schema is FinalLoopAnswer:
            data = FinalLoopAnswer(
                executive_summary="Verified after 1 revision.",
                final_answer="Final verified answer.",
                deliverables=["API", "Tests"],
                verification_notes=["Worker B revised on round 2"],
            ).model_dump()
        else:
            raise AssertionError(f"Unexpected schema {schema}")
        return {"model": model_id, "text": "", "data": data, "interaction_id": iid}

    engine = GeminiLoopEngine(max_iterations=3, runner=mock_runner)
    result = engine.run("Build API and test suite")

    assert result.status == "verified"
    assert result.iterations_run == 2
    assert result.trace[0].workers_executed == ["Worker A", "Worker B"]
    assert result.trace[1].workers_executed == ["Worker B"]
    assert result.worker_results["Worker A"].attempt == 1
    assert result.worker_results["Worker B"].attempt == 2
    assert len(result.interaction_chain) == 6  # plan + deep1 + verify1 + deep2 + verify2 + answer


def test_gemini_loop_max_iterations_cap() -> None:
    counter = 0
    lock = threading.Lock()

    def always_fail_runner(
        *,
        prompt: str,
        model_id: str,
        schema: type,
        use_search: bool,
        previous_interaction_id: str | None,
        store: bool,
        system_instruction: str,
    ) -> dict[str, Any]:
        nonlocal counter
        with lock:
            counter += 1
            iid = f"ix-{counter}"
        if schema is LoopPlan:
            data = _make_plan().model_dump()
        elif schema is WorkerOutput:
            data = WorkerOutput(summary="Draft", deliverable="Draft", confidence=0.5).model_dump()
        elif schema is DeepJobOutput:
            data = DeepJobOutput(synthesis="S", core_solution="C", assumptions_and_risks=[]).model_dump()
        elif schema is VerificationReport:
            data = VerificationReport(
                passed=False,
                step_checks=[StepCheck(step_id="Worker B", passed=False, feedback="Still incomplete")],
                failed_worker_ids=["Worker B"],
                revision_instructions="Fix Worker B",
            ).model_dump()
        elif schema is FinalLoopAnswer:
            data = FinalLoopAnswer(
                executive_summary="Stopped at cap.",
                final_answer="Best effort output.",
                deliverables=[],
                verification_notes=["Reached max iterations"],
            ).model_dump()
        else:
            raise AssertionError(f"Unexpected schema {schema}")
        return {"model": model_id, "text": "", "data": data, "interaction_id": iid}

    engine = GeminiLoopEngine(max_iterations=2, runner=always_fail_runner)
    result = engine.run("Unfinished task")
    assert result.status == "max_iterations_reached"
    assert result.iterations_run == 2


def test_cli_doctor_and_loop_help() -> None:
    import re

    ansi_re = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
    runner = CliRunner()
    doctor_res = runner.invoke(app, ["doctor"], env={"NO_COLOR": "1"})
    assert doctor_res.exit_code == 0
    doctor_out = ansi_re.sub("", doctor_res.stdout)
    assert "Google AI Stack Hub" in doctor_out
    assert "Gemini 4 Loop" in doctor_out

    help_res = runner.invoke(app, ["loop", "--help"], env={"NO_COLOR": "1"})
    assert help_res.exit_code == 0
    help_out = ansi_re.sub("", help_res.stdout)
    assert "--max-iterations" in help_out


def test_a2a_agent_card_http_endpoint() -> None:
    from starlette.testclient import TestClient

    a2a_app = create_a2a_app(host="localhost", port=8080)
    with TestClient(a2a_app) as client:
        resp = client.get("/.well-known/agent-card.json")
        assert resp.status_code == 200
        payload = resp.json()
        assert payload["name"] == "google_ai_hub_orchestrator"


def test_cli_loop_demo_mode() -> None:
    import re

    ansi_re = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
    runner = CliRunner()
    res = runner.invoke(app, ["loop", "Test task", "--demo"], env={"NO_COLOR": "1"})
    assert res.exit_code == 0
    clean_out = ansi_re.sub("", res.stdout)
    assert "VERIFIED" in clean_out
    assert "Iterations: 2" in clean_out


def test_portable_plugin_manifest_and_placeholders() -> None:
    import json

    repo_root = Path(__file__).resolve().parents[1]
    manifest = json.loads(
        (repo_root / "plugin" / "google-ai-stack" / "plugin.json").read_text(encoding="utf-8")
    )
    assert manifest["name"] == "google-ai-stack"

    agents_md = (repo_root / "plugin" / "google-ai-stack" / "rules" / "AGENTS.md").read_text(
        encoding="utf-8"
    )
    assert "__GOOGLE_AI_HUB_PATH__" in agents_md
    lower_agents = agents_md.lower()
    assert "c:\\users\\" not in lower_agents
    assert "/users/" not in lower_agents
