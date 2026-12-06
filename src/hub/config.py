"""Environment loading, auth detection, and Gemini API client helpers."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GEMINI_MODEL = "gemini-4-hydrogen"
DEFAULT_PLANNER_MODEL = "gemini-4-neon"
DEFAULT_WORKER_MODEL = "gemini-4-hydrogen"
DEFAULT_DEEP_MODEL = "gemini-4-carbon"


@dataclass(frozen=True)
class AuthStatus:
    """Detected authentication and local tooling state (without exposing secrets)."""

    mode: Literal["api_key", "vertex_ai", "unconfigured"]
    model: str
    api_key_present: bool
    vertex_configured: bool
    vertex_project: str | None
    has_gemini_cli: bool
    has_gcloud: bool
    has_uvx: bool


def load_hub_env(env_path: Path | None = None) -> Path:
    """Load `.env` from the hub root and bridge Gemini API key env vars."""
    target_env = env_path or (PROJECT_ROOT / ".env")
    if target_env.exists():
        load_dotenv(dotenv_path=target_env, override=False)

    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    google_key = os.environ.get("GOOGLE_API_KEY", "").strip()
    langextract_key = os.environ.get("LANGEXTRACT_API_KEY", "").strip()

    primary_key = gemini_key or google_key or langextract_key
    if primary_key:
        if not gemini_key:
            os.environ["GEMINI_API_KEY"] = primary_key
        if not google_key:
            os.environ["GOOGLE_API_KEY"] = primary_key
        if not langextract_key:
            os.environ["LANGEXTRACT_API_KEY"] = primary_key

    return target_env


def get_default_model() -> str:
    """Return the configured default Gemini model ID."""
    load_hub_env()
    return os.environ.get("GEMINI_MODEL", "").strip() or DEFAULT_GEMINI_MODEL


def get_loop_models() -> dict[str, str]:
    """Return the Gemini 4 Loop Set model triad (planner/verifier, worker, deep)."""
    load_hub_env()
    planner = os.environ.get("GEMINI_PLANNER_MODEL", "").strip() or DEFAULT_PLANNER_MODEL
    worker = os.environ.get("GEMINI_WORKER_MODEL", "").strip() or DEFAULT_WORKER_MODEL
    deep = os.environ.get("GEMINI_DEEP_MODEL", "").strip() or DEFAULT_DEEP_MODEL
    verifier = os.environ.get("GEMINI_VERIFIER_MODEL", "").strip() or planner
    return {
        "planner": planner,
        "worker": worker,
        "deep": deep,
        "verifier": verifier,
    }


def detect_auth(load_env: bool = True) -> AuthStatus:
    """Detect active Gemini authentication mode and installed CLI tools."""
    if load_env:
        load_hub_env()

    api_key_present = bool(
        os.environ.get("GEMINI_API_KEY", "").strip()
        or os.environ.get("GOOGLE_API_KEY", "").strip()
        or os.environ.get("LANGEXTRACT_API_KEY", "").strip()
    )
    use_vertex = os.environ.get("GOOGLE_GENAI_USE_VERTEXAI", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    vertex_project = os.environ.get("GOOGLE_CLOUD_PROJECT", "").strip() or None
    vertex_configured = use_vertex and vertex_project is not None

    if api_key_present:
        mode: Literal["api_key", "vertex_ai", "unconfigured"] = "api_key"
    elif vertex_configured:
        mode = "vertex_ai"
    else:
        mode = "unconfigured"

    return AuthStatus(
        mode=mode,
        model=os.environ.get("GEMINI_MODEL", "").strip() or DEFAULT_GEMINI_MODEL,
        api_key_present=api_key_present,
        vertex_configured=vertex_configured,
        vertex_project=vertex_project,
        has_gemini_cli=shutil.which("gemini") is not None,
        has_gcloud=shutil.which("gcloud") is not None,
        has_uvx=shutil.which("uvx") is not None,
    )


def require_auth() -> AuthStatus:
    """Ensure Gemini SDK credentials are configured before making API calls."""
    status = detect_auth()
    if status.mode == "unconfigured":
        raise RuntimeError(
            "Gemini credentials are not configured. "
            "Copy `.env.example` to `.env` and set `GEMINI_API_KEY` (from https://aistudio.google.com/apikey), "
            "or set `GOOGLE_GENAI_USE_VERTEXAI=true` with `GOOGLE_CLOUD_PROJECT`."
        )
    return status


def get_genai_client(api_version: str | None = None) -> genai.Client:
    """Create a configured `google.genai.Client` after verifying credentials."""
    require_auth()
    if api_version:
        return genai.Client(http_options={"api_version": api_version})
    return genai.Client()


def generate_text_or_structured(
    prompt: str,
    model_id: str | None = None,
    schema: type[BaseModel] | None = None,
    use_search: bool = False,
    api_version: str | None = None,
    previous_interaction_id: str | None = None,
    store: bool = True,
    system_instruction: str | None = None,
) -> dict[str, Any]:
    """Run a Gemini request via the Interactions API (with structured output/search support)."""
    client = get_genai_client(api_version=api_version)
    chosen_model = model_id or get_default_model()

    if hasattr(client, "interactions"):
        kwargs: dict[str, Any] = {
            "model": chosen_model,
            "input": prompt,
            "store": store,
        }
        if previous_interaction_id:
            kwargs["previous_interaction_id"] = previous_interaction_id
        if system_instruction:
            kwargs["system_instruction"] = system_instruction
        if use_search:
            kwargs["tools"] = [{"type": "google_search"}, {"type": "url_context"}]
        if schema is not None:
            kwargs["response_format"] = {
                "type": "text",
                "mime_type": "application/json",
                "schema": schema.model_json_schema(),
            }
        interaction = client.interactions.create(**kwargs)
        output_text = interaction.output_text or ""
        parsed = (
            schema.model_validate_json(output_text).model_dump()
            if schema is not None and output_text
            else None
        )
        return {
            "model": chosen_model,
            "text": output_text,
            "data": parsed,
            "interaction_id": getattr(interaction, "id", None),
        }

    config: dict[str, Any] = {}
    if system_instruction:
        config["system_instruction"] = system_instruction
    if use_search:
        config["tools"] = [{"google_search": {}}]
    if schema is not None:
        config["response_mime_type"] = "application/json"
        config["response_schema"] = schema
    response = client.models.generate_content(
        model=chosen_model,
        contents=prompt,
        config=config or None,
    )
    output_text = getattr(response, "text", "") or ""
    parsed = (
        schema.model_validate_json(output_text).model_dump()
        if schema is not None and output_text
        else None
    )
    return {
        "model": chosen_model,
        "text": output_text,
        "data": parsed,
        "interaction_id": None,
    }
