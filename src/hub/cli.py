"""Typer CLI entrypoint (`hub`) for the 10-repo Google AI Stack Hub."""

from __future__ import annotations

import importlib.metadata
import json
import subprocess
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from hub.config import PROJECT_ROOT, detect_auth, generate_text_or_structured, load_hub_env
from hub.extractor import extract_structured
from hub.researcher import run_research

app = typer.Typer(help="Unified CLI for the 10-repo Google AI Stack Hub.")
console = Console()


def _pkg_version(name: str) -> str:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return "missing"


@app.command()
def doctor() -> None:
    """Check auth configuration, Python SDKs, Genkit app, and CLI tools."""
    status = detect_auth()

    table = Table(title="Google AI Stack Hub — Doctor")
    table.add_column("Component", style="cyan")
    table.add_column("Status", style="green")
    table.add_column("Details")

    auth_badge = {
        "api_key": "[green]API Key Ready[/green]",
        "vertex_ai": "[green]Vertex AI Ready[/green]",
        "unconfigured": "[yellow]Not Configured[/yellow]",
    }[status.mode]
    table.add_row("Auth Mode", auth_badge, f"Default model: {status.model}")
    table.add_row("google-genai", _pkg_version("google-genai"), "Interactions & Gemini API")
    table.add_row("google-adk", _pkg_version("google-adk"), "ADK multi-agent orchestrator")
    table.add_row("langextract", _pkg_version("langextract"), "Structured document extraction")
    table.add_row("a2a-sdk", _pkg_version("a2a-sdk"), "Agent-to-Agent protocol")
    table.add_row(
        "gemini CLI",
        "[green]installed[/green]" if status.has_gemini_cli else "[yellow]missing[/yellow]",
        "Terminal agent (`gemini`)",
    )
    table.add_row(
        "uvx",
        "[green]available[/green]" if status.has_uvx else "[yellow]missing[/yellow]",
        "Runs `agent-starter-pack`",
    )
    table.add_row(
        "gcloud",
        "[green]installed[/green]" if status.has_gcloud else "[dim]optional (not installed)[/dim]",
        "Needed only for GCP / Vertex AI deploy",
    )
    genkit_pkg = PROJECT_ROOT / "apps" / "genkit-app" / "node_modules"
    table.add_row(
        "Genkit TS App",
        "[green]ready[/green]" if genkit_pkg.exists() else "[yellow]run npm install[/yellow]",
        str(PROJECT_ROOT / "apps" / "genkit-app"),
    )

    console.print(table)

    if status.mode == "unconfigured":
        console.print(
            Panel(
                "Choose any auth method that works for you:\n"
                "1. [bold]Fastest SDK Key[/bold]: Copy `.env.example` to `.env` and set `GEMINI_API_KEY` "
                "(https://aistudio.google.com/apikey)\n"
                "2. [bold]Terminal OAuth[/bold]: Run `gemini` and choose 'Sign in with Google'\n"
                "3. [bold]Vertex AI[/bold]: Set `GOOGLE_GENAI_USE_VERTEXAI=true` and `GOOGLE_CLOUD_PROJECT` in `.env`",
                title="Authentication Setup",
                border_style="yellow",
            )
        )


@app.command()
def ask(
    prompt: str = typer.Argument(..., help="Prompt to send to Gemini."),
    search: bool = typer.Option(False, "--search", help="Enable Google Search + URL Context."),
    model: Optional[str] = typer.Option(None, "--model", help="Override Gemini model ID."),
) -> None:
    """Send a prompt to Gemini using the `google-genai` Interactions API."""
    result = generate_text_or_structured(prompt=prompt, model_id=model, use_search=search)
    console.print(result["text"])


@app.command()
def extract(
    source: str = typer.Argument(..., help="Raw text or path to a UTF-8 text file."),
    preset: str = typer.Option("contract", "--preset", help="Preset: contract, article, or entities."),
    model: Optional[str] = typer.Option(None, "--model", help="Override Gemini model ID."),
    out: Optional[Path] = typer.Option(None, "--out", help="Directory to save JSON/JSONL/HTML outputs."),
) -> None:
    """Extract structured, source-grounded fields using LangExtract."""
    candidate = Path(source)
    text = candidate.read_text(encoding="utf-8") if candidate.exists() and candidate.is_file() else source
    payload = extract_structured(text=text, preset=preset, model_id=model, output_dir=out)
    console.print_json(json.dumps(payload))


@app.command()
def research(
    topic: str = typer.Argument(..., help="Topic to research with web citations."),
    deep: bool = typer.Option(False, "--deep", help="Use Deep Research agent (v1beta background task)."),
    model: Optional[str] = typer.Option(None, "--model", help="Override Gemini model ID."),
    out: Optional[Path] = typer.Option(None, "--out", help="Optional JSON file path to save report."),
) -> None:
    """Run cited web research using Gemini Search Grounding or Deep Research."""
    payload = run_research(topic=topic, deep=deep, model_id=model)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    console.print_json(json.dumps(payload))


@app.command("agent-web")
def agent_web(
    port: int = typer.Option(8000, "--port", help="Port for `adk web`."),
) -> None:
    """Launch the ADK developer web UI for `src/agents`."""
    load_hub_env()
    agents_dir = PROJECT_ROOT / "src" / "agents"
    subprocess.run(["adk", "web", str(agents_dir), "--port", str(port)], check=True)


@app.command("a2a-serve")
def a2a_serve(
    host: str = typer.Option("0.0.0.0", "--host", help="Bind host."),
    port: int = typer.Option(8080, "--port", help="Bind port."),
) -> None:
    """Serve the ADK orchestrator over the Agent-to-Agent (A2A) protocol."""
    load_hub_env()
    from agents.orchestrator.a2a_server import serve

    serve(host=host, port=port)


@app.command()
def scaffold(
    project_name: str = typer.Argument(..., help="Name/directory for the new cloud agent project."),
    template: str = typer.Option(
        "adk",
        "--template",
        help="Template: adk, adk_a2a, agentic_rag, langgraph, adk_live, adk_java.",
    ),
    deploy: str = typer.Option("cloud_run", "--deploy", help="Target: cloud_run or agent_engine."),
    region: str = typer.Option("us-central1", "--region", help="GCP region."),
    output_dir: Optional[Path] = typer.Option(None, "--out", help="Parent output directory."),
) -> None:
    """Scaffold a production Google Cloud agent using `uvx agent-starter-pack create`."""
    cmd = [
        "uvx",
        "agent-starter-pack",
        "create",
        project_name,
        "-a",
        template,
        "-d",
        deploy,
        "--region",
        region,
    ]
    if output_dir is not None:
        cmd.extend(["-o", str(output_dir)])
    subprocess.run(cmd, check=True)


@app.command("setup-langgraph")
def setup_langgraph() -> None:
    """Clone and configure `gemini-fullstack-langgraph-quickstart` into `apps/langgraph-research`."""
    script = PROJECT_ROOT / "scripts" / "setup-langgraph.ps1"
    subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", str(script)], check=True)


@app.command("clone-refs")
def clone_refs() -> None:
    """Shallow-clone `google-gemini/cookbook` and `GoogleCloudPlatform/generative-ai` into `references/`."""
    script = PROJECT_ROOT / "scripts" / "setup-references.ps1"
    subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", str(script)], check=True)


if __name__ == "__main__":
    sys.exit(app())
