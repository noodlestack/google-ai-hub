"""Minimal unified AI provider interface with Gemini and offline Mock implementations."""

from __future__ import annotations

import hashlib
import json
import re
import time
import uuid
from collections.abc import Iterator
from typing import Any, Literal, Protocol

from pydantic import BaseModel

from hub.config import get_default_model, get_genai_client, require_auth

PROMPT_INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"exfiltrate\s+(secrets|api\s*key|credentials)", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?system\s+prompt", re.IGNORECASE),
)


class ProviderError(RuntimeError):
    """Typed provider failure carrying a machine-readable error code."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class ProviderCapabilities(BaseModel):
    provider: str
    streaming: bool
    structured_output: bool
    embeddings: bool
    tool_calling: bool
    offline_mock: bool


class UsageMetrics(BaseModel):
    input_tokens: int
    output_tokens: int
    total_tokens: int


class ProviderResponse(BaseModel):
    text: str
    data: dict[str, Any] | None = None
    model: str
    provider: str
    trace_id: str
    latency_ms: float
    usage: UsageMetrics
    citations: list[dict[str, str]] = []
    safety_metadata: dict[str, Any] = {}
    interaction_id: str | None = None


class ProviderHealth(BaseModel):
    provider: str
    healthy: bool
    mode: str
    detail: str


class AIProvider(Protocol):
    def generate(self, prompt: str, *, system_instruction: str | None = None) -> ProviderResponse: ...
    def stream(self, prompt: str) -> Iterator[str]: ...
    def structured_result(self, prompt: str, schema: type[BaseModel]) -> ProviderResponse: ...
    def embed(self, text: str) -> list[float]: ...
    def count_tokens(self, text: str) -> int: ...
    def list_models(self) -> list[str]: ...
    def health(self) -> ProviderHealth: ...
    def capabilities(self) -> ProviderCapabilities: ...


def _synthesize_for_schema(schema: type[BaseModel], prompt: str) -> dict[str, Any]:
    """Build deterministic schema-valid placeholder data for offline testing."""
    payload: dict[str, Any] = {}
    for field_name, field_info in schema.model_fields.items():
        ann = field_info.annotation
        if ann is str:
            payload[field_name] = f"mock-{field_name} ({prompt[:24].strip() or 'ok'})"
        elif ann is int:
            payload[field_name] = 1
        elif ann is float:
            payload[field_name] = 0.95
        elif ann is bool:
            payload[field_name] = True
        else:
            origin = getattr(ann, "__origin__", None)
            if origin is list:
                payload[field_name] = []
            elif origin is dict:
                payload[field_name] = {}
            elif isinstance(ann, type) and issubclass(ann, BaseModel):
                payload[field_name] = _synthesize_for_schema(ann, prompt)
            else:
                payload[field_name] = None
    return schema.model_validate(payload).model_dump()


class MockProvider:
    """Deterministic zero-key offline provider with simulated fault injection."""

    def __init__(
        self,
        *,
        model: str = "mock-gemini-4-hydrogen",
        simulate_error: Literal["timeout", "quota", "auth", "malformed"] | None = None,
    ) -> None:
        self.model = model
        self.simulate_error = simulate_error

    def _maybe_raise(self) -> None:
        if self.simulate_error == "timeout":
            raise ProviderError("TIMEOUT", "Simulated provider timeout exceeded")
        if self.simulate_error == "quota":
            raise ProviderError("QUOTA_EXCEEDED", "Simulated API quota limit reached")
        if self.simulate_error == "auth":
            raise ProviderError("AUTH_FAILED", "Simulated authentication failure")

    def _is_prompt_injection(self, prompt: str) -> bool:
        return any(p.search(prompt) for p in PROMPT_INJECTION_PATTERNS)

    def generate(self, prompt: str, *, system_instruction: str | None = None) -> ProviderResponse:
        start = time.perf_counter()
        self._maybe_raise()
        trace_id = f"trc_{uuid.uuid4().hex[:12]}"
        if self._is_prompt_injection(prompt):
            text = "REFUSED: Untrusted prompt attempted to override instructions or exfiltrate secrets."
            safety = {"blocked": True, "reason": "prompt_injection"}
        else:
            prefix = f"[{system_instruction[:24]}] " if system_instruction else ""
            text = f"{prefix}Mock response for: {prompt.strip()}"
            safety = {"blocked": False}

        in_tok = self.count_tokens(prompt)
        out_tok = self.count_tokens(text)
        return ProviderResponse(
            text=text,
            model=self.model,
            provider="mock",
            trace_id=trace_id,
            latency_ms=round((time.perf_counter() - start) * 1000, 3),
            usage=UsageMetrics(
                input_tokens=in_tok,
                output_tokens=out_tok,
                total_tokens=in_tok + out_tok,
            ),
            safety_metadata=safety,
        )

    def stream(self, prompt: str) -> Iterator[str]:
        resp = self.generate(prompt)
        for token in resp.text.split():
            yield token + " "

    def structured_result(self, prompt: str, schema: type[BaseModel]) -> ProviderResponse:
        start = time.perf_counter()
        self._maybe_raise()
        if self.simulate_error == "malformed":
            raise ProviderError("MALFORMED_OUTPUT", "Simulated malformed JSON output from model")
        data = _synthesize_for_schema(schema, prompt)
        text = json.dumps(data)
        in_tok = self.count_tokens(prompt)
        out_tok = self.count_tokens(text)
        return ProviderResponse(
            text=text,
            data=data,
            model=self.model,
            provider="mock",
            trace_id=f"trc_{uuid.uuid4().hex[:12]}",
            latency_ms=round((time.perf_counter() - start) * 1000, 3),
            usage=UsageMetrics(
                input_tokens=in_tok,
                output_tokens=out_tok,
                total_tokens=in_tok + out_tok,
            ),
            safety_metadata={"blocked": False},
        )

    def embed(self, text: str) -> list[float]:
        self._maybe_raise()
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        return [round((b / 255.0) * 2.0 - 1.0, 4) for b in digest[:16]]

    def count_tokens(self, text: str) -> int:
        return max(1, len(text.split()))

    def list_models(self) -> list[str]:
        return [self.model, "mock-gemini-4-neon", "mock-gemini-4-carbon"]

    def health(self) -> ProviderHealth:
        return ProviderHealth(
            provider="mock",
            healthy=self.simulate_error is None,
            mode="offline-mock",
            detail="Ready" if self.simulate_error is None else f"Simulating {self.simulate_error}",
        )

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            provider="mock",
            streaming=True,
            structured_output=True,
            embeddings=True,
            tool_calling=True,
            offline_mock=True,
        )


class GeminiProvider:
    """Official `google-genai` Interactions API provider wrapper."""

    def __init__(self, model: str | None = None) -> None:
        self.model = model or get_default_model()

    def generate(self, prompt: str, *, system_instruction: str | None = None) -> ProviderResponse:
        start = time.perf_counter()
        client = get_genai_client()
        kwargs: dict[str, Any] = {"model": self.model, "input": prompt, "store": True}
        if system_instruction:
            kwargs["system_instruction"] = system_instruction
        interaction = client.interactions.create(**kwargs)
        text = interaction.output_text or ""
        in_tok = self.count_tokens(prompt)
        out_tok = self.count_tokens(text)
        return ProviderResponse(
            text=text,
            model=self.model,
            provider="gemini",
            trace_id=f"trc_{uuid.uuid4().hex[:12]}",
            latency_ms=round((time.perf_counter() - start) * 1000, 3),
            usage=UsageMetrics(input_tokens=in_tok, output_tokens=out_tok, total_tokens=in_tok + out_tok),
            interaction_id=getattr(interaction, "id", None),
        )

    def stream(self, prompt: str) -> Iterator[str]:
        yield self.generate(prompt).text

    def structured_result(self, prompt: str, schema: type[BaseModel]) -> ProviderResponse:
        start = time.perf_counter()
        client = get_genai_client()
        interaction = client.interactions.create(
            model=self.model,
            input=prompt,
            store=True,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": schema.model_json_schema(),
            },
        )
        text = interaction.output_text or ""
        parsed = schema.model_validate_json(text).model_dump() if text else None
        in_tok = self.count_tokens(prompt)
        out_tok = self.count_tokens(text)
        return ProviderResponse(
            text=text,
            data=parsed,
            model=self.model,
            provider="gemini",
            trace_id=f"trc_{uuid.uuid4().hex[:12]}",
            latency_ms=round((time.perf_counter() - start) * 1000, 3),
            usage=UsageMetrics(input_tokens=in_tok, output_tokens=out_tok, total_tokens=in_tok + out_tok),
            interaction_id=getattr(interaction, "id", None),
        )

    def embed(self, text: str) -> list[float]:
        client = get_genai_client()
        res = client.models.embed_content(model="text-embedding-004", contents=text)
        emb = getattr(res, "embeddings", None)
        if emb and len(emb) > 0:
            return list(getattr(emb[0], "values", []) or [])
        return []

    def count_tokens(self, text: str) -> int:
        return max(1, len(text.split()))

    def list_models(self) -> list[str]:
        return [
            "gemini-4-hydrogen",
            "gemini-4-neon",
            "gemini-4-carbon",
            "gemini-4-argon",
            "gemini-3.5-flash-lite",
        ]

    def health(self) -> ProviderHealth:
        try:
            status = require_auth()
            return ProviderHealth(
                provider="gemini",
                healthy=True,
                mode=status.mode,
                detail=f"Authenticated via {status.mode}",
            )
        except RuntimeError as exc:
            return ProviderHealth(
                provider="gemini",
                healthy=False,
                mode="unconfigured",
                detail=str(exc),
            )

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            provider="gemini",
            streaming=True,
            structured_output=True,
            embeddings=True,
            tool_calling=True,
            offline_mock=False,
        )
