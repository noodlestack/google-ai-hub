"""Expose the ADK orchestrator agent over the A2A protocol using `to_a2a`."""

from __future__ import annotations

import os

os.environ.setdefault("OTEL_INSTRUMENTATION_A2A_SDK_ENABLED", "false")

from google.adk.a2a.utils.agent_to_a2a import to_a2a
from starlette.applications import Starlette

from agents.orchestrator.agent import root_agent


def create_a2a_app(host: str = "localhost", port: int = 8080) -> Starlette:
    """Wrap `root_agent` as an A2A-compliant ASGI application."""
    return to_a2a(root_agent, host=host, port=port)


def serve(host: str = "0.0.0.0", port: int = 8080) -> None:
    """Serve the A2A agent endpoint with uvicorn."""
    import uvicorn

    public_host = "localhost" if host == "0.0.0.0" else host
    app = create_a2a_app(host=public_host, port=port)
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    serve()
