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

from hub.config import (
    PROJECT_ROOT,
    detect_auth,
    generate_text_or_structured,
    get_loop_models,
    load_hub_env,
)
from hub.extractor import extract_structured
from hub.loop import run_gemini_loop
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
    loop_models = get_loop_models()
    table.add_row(
        "Gemini 4 Loop",
        "[blue]Neon[/blue] / [green]Hydrogen[/green] / [red]Carbon[/red]",
        f"{loop_models['planner']} | {loop_models['worker']} | {loop_models['deep']}",
    )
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


@app.command()
def loop(
    task: str = typer.Argument(..., help="Task to solve with the Gemini 4 Loop Set."),
    max_iterations: int = typer.Option(3, "--max-iterations", min=1, help="Max verify/revise iterations."),
    max_workers: int = typer.Option(4, "--max-workers", min=1, help="Max parallel Hydrogen workers."),
    search: bool = typer.Option(False, "--search", help="Enable Google Search + URL Context."),
    planner_model: Optional[str] = typer.Option(None, "--planner-model", help="Override Neon planner/verifier model."),
    worker_model: Optional[str] = typer.Option(None, "--worker-model", help="Override Hydrogen worker model."),
    deep_model: Optional[str] = typer.Option(None, "--deep-model", help="Override Carbon deep-job model."),
    demo: bool = typer.Option(False, "--demo", help="Run an offline 2-round simulated loop (no API key required)."),
    out: Optional[Path] = typer.Option(None, "--out", help="Optional JSON file path to save the full loop result."),
) -> None:
    """Run Plan (Neon) -> Parallel Workers (Hydrogen) -> Deep Job (Carbon) -> Verify/Revise on one stored thread."""

    def on_event(event: str, info: dict) -> None:
        if event == "plan_start":
            console.print(f"[bold blue]1. Plan (Neon: {info['model']})[/bold blue] decomposing task...")
        elif event == "plan_done":
            workers = ", ".join(info.get("worker_ids", []))
            console.print(f"   Planned parallel workers: [green]{workers}[/green]")
        elif event == "workers_start":
            workers = ", ".join(info.get("worker_ids", []))
            console.print(
                f"[bold green]2. Parallel Workers (Hydrogen: {info['model']})[/bold green] "
                f"[dim](round {info['iteration']})[/dim]: {workers}"
            )
        elif event == "worker_done":
            console.print(
                f"   [green]{info['worker_id']}[/green] finished attempt {info['attempt']}"
            )
        elif event == "deep_job_start":
            console.print(
                f"[bold red]3. Deep Job (Carbon: {info['model']})[/bold red] "
                f"[dim](round {info['iteration']})[/dim] synthesizing..."
            )
        elif event == "verify_start":
            console.print(
                f"[bold blue]4. Verify (Neon: {info['model']})[/bold blue] "
                f"[dim](round {info['iteration']})[/dim] checking all steps..."
            )
        elif event == "verify_done":
            checks = ", ".join(
                f"{c['step_id']} {'PASS' if c['passed'] else 'FAIL'}"
                for c in info.get("step_checks", [])
            )
            verdict = "[green]VERIFIED[/green]" if info["passed"] else "[yellow]NEEDS REVISION[/yellow]"
            console.print(f"   Result: {verdict} ({checks})")
        elif event == "answer_start":
            console.print(f"[bold blue]5. Answer (Neon: {info['model']})[/bold blue] finalizing output...")

    payload = run_gemini_loop(
        task=task,
        max_iterations=max_iterations,
        max_workers=max_workers,
        use_search=search,
        planner_model=planner_model,
        worker_model=worker_model,
        deep_model=deep_model,
        demo=demo,
        on_event=on_event,
    )
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    answer = payload["answer"]
    console.print(
        Panel(
            f"[bold]{answer['executive_summary']}[/bold]\n\n"
            f"{answer['final_answer']}\n\n"
            f"[dim]Status: {payload['status']} | Iterations: {payload['iterations_run']} | "
            f"Thread ID: {payload['thread_id'] or 'stateless'}[/dim]",
            title="Gemini 4 Loop Set — Final Answer",
            border_style="green" if payload["status"] == "verified" else "yellow",
        )
    )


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


def _clone_repo(repo_url: str, target_dir: Path) -> None:
    if target_dir.exists():
        console.print(f"[dim]Already cloned at {target_dir}[/dim]")
        return
    target_dir.parent.mkdir(parents=True, exist_ok=True)
    console.print(f"Cloning {repo_url} -> {target_dir} ...")
    subprocess.run(["git", "clone", "--depth", "1", repo_url, str(target_dir)], check=True)


@app.command("setup-langgraph")
def setup_langgraph() -> None:
    """Clone and configure `gemini-fullstack-langgraph-quickstart` into `apps/langgraph-research`."""
    target_dir = PROJECT_ROOT / "apps" / "langgraph-research"
    _clone_repo(
        "https://github.com/google-gemini/gemini-fullstack-langgraph-quickstart.git",
        target_dir,
    )

    root_env = PROJECT_ROOT / ".env"
    backend_env = target_dir / "backend" / ".env"
    if root_env.exists() and not backend_env.exists():
        for line in root_env.read_text(encoding="utf-8").splitlines():
            if line.startswith("GEMINI_API_KEY=") and line.split("=", 1)[1].strip():
                backend_env.parent.mkdir(parents=True, exist_ok=True)
                backend_env.write_text(line + "\n", encoding="utf-8")
                console.print(f"[green]Copied GEMINI_API_KEY into {backend_env}[/green]")
                break

    console.print(
        f"Next:\n"
        f"  1. Backend: cd {target_dir / 'backend'} && uv sync && langgraph dev\n"
        f"  2. Frontend: cd {target_dir / 'frontend'} && npm install && npm run dev"
    )


@app.command("clone-refs")
def clone_refs() -> None:
    """Shallow-clone `google-gemini/cookbook` and `GoogleCloudPlatform/generative-ai` into `references/`."""
    refs_dir = PROJECT_ROOT / "references"
    _clone_repo("https://github.com/google-gemini/cookbook.git", refs_dir / "cookbook")
    _clone_repo("https://github.com/GoogleCloudPlatform/generative-ai.git", refs_dir / "generative-ai")


if __name__ == "__main__":
    sys.exit(app())
