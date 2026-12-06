# Google AI Stack Hub

[![CI](https://github.com/noodlestack/google-ai-hub/actions/workflows/ci.yml/badge.svg)](https://github.com/noodlestack/google-ai-hub/actions/workflows/ci.yml)
[![Release](https://img.shields.io/badge/release-v0.2.1-blue)](https://github.com/noodlestack/google-ai-hub/releases/latest)
[![GitHub stars](https://img.shields.io/github/stars/noodlestack/google-ai-hub?style=social)](https://github.com/noodlestack/google-ai-hub)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/)
[![Node 20+](https://img.shields.io/badge/node-20%2B-brightgreen.svg)](https://nodejs.org/)

**One unified starter hub, CLI, multi-agent orchestrator, and global Antigravity plugin combining all 10 official Google AI & Gemini repositories.**

## What Is This?

Instead of setting up 10 separate SDKs, templates, and agent frameworks from scratch for every new project, **Google AI Stack Hub** gives you a single, tested starting point that wires them together out of the box:

- **Unified `hub` CLI (`src/hub/`)**: Run the autonomous **Gemini 4 Loop Set** (`hub loop`), direct Gemini Interactions API prompts (`hub ask`), extract structured fields from contracts/articles (`hub extract`), generate cited web research reports (`hub research`), launch an ADK web UI (`hub agent-web`), expose an A2A server (`hub a2a-serve`), or scaffold production Google Cloud agents (`hub scaffold`).
- **Gemini 4 Loop Set (`src/hub/loop.py`)**: Execute → verify → revise autonomously on **one stored Interactions thread** (`store=True` + `previous_interaction_id`) using **Neon** (planner/verifier), **Hydrogen** (parallel workers), and **Carbon** (deep-job specialist).
- **ADK + A2A Multi-Agent Orchestrator (`src/agents/orchestrator/`)**: A ready-to-run `google-adk` `root_agent` equipped with autonomous loop, extraction, research, and diagnostics tools, wrapped with `to_a2a()` for Agent-to-Agent interoperability.
- **Firebase Genkit TypeScript App (`apps/genkit-app/`)**: Typed Genkit flows (`workflowPlannerFlow`, `structuredBriefFlow`, `geminiLoopSetFlow`) configured for `@genkit-ai/google-genai` and Zod schemas.
- **Portable Antigravity Plugin (`plugin/google-ai-stack/`)**: Optional global rules & skill bundle so Antigravity automatically defaults to this 10-repo stack across all future projects.

---

## Gemini 4 Loop Set (Execute → Check → Fix → Repeat)

Every complex task can run through an autonomous verify-and-revise team on **one stored thread** (`previous_interaction_id`), so nothing gets lost between steps:

1. **Plan (Neon — `gemini-4-neon`)**: Breaks the task into scoped parallel subtasks and acceptance criteria.
2. **Parallel Workers (Hydrogen — `gemini-4-hydrogen`)**: Executes worker tasks concurrently.
3. **Deep Job (Carbon — `gemini-4-carbon`)**: Handles long-horizon synthesis and heavy lifting across worker outputs.
4. **Verify & Revise (Neon — `gemini-4-neon`)**: Checks every worker and the deep job; if any step fails (e.g. `Worker B ✗`), only failed workers and synthesis are revised until verified (up to `--max-iterations`).
5. **Answer (Neon — `gemini-4-neon`)**: Returns a clean, structured final answer plus full iteration trace.

```bash
uv run hub loop "Design a production RAG API with Terraform, tests, and security checklist"
```

### Try It in 10 Seconds (No API Key Required)

Preview the full 2-round execute -> fail -> revise -> verify loop offline before setting any API key:

```bash
uv run hub loop "Design a production REST API" --demo
uv run hub demo --json
uv run hub eval --json
uv run hub providers --json
uv run hub validate --json
```

```mermaid
flowchart LR
    P["1. Plan<br/>(Neon: gemini-4-neon)"] --> W["2. Parallel Workers<br/>(Hydrogen: gemini-4-hydrogen)"]
    W --> D["3. Deep Job<br/>(Carbon: gemini-4-carbon)"]
    D --> V{"4. Verify<br/>(Neon: gemini-4-neon)"}
    V -- "Worker B Fails" --> W
    V -- "All Pass" --> A["5. Structured Answer<br/>(One Stored Thread)"]
```

---

## The 10-Repo Stack Map

| # | Repository | Capability | Where It Lives in This Hub |
| :--- | :--- | :--- | :--- |
| 01 | [`google/adk-python`](https://github.com/google/adk-python) | Multi-agent Python orchestration & tool-use | `src/agents/orchestrator/agent.py` (`uv run hub agent-web`) |
| 02 | [`google/langextract`](https://github.com/google/langextract) | Source-grounded structured extraction | `src/hub/extractor.py` (`uv run hub extract ...`) |
| 03 | [`google-gemini/gemini-fullstack-langgraph-quickstart`](https://github.com/google-gemini/gemini-fullstack-langgraph-quickstart) | Cited web research UI + grounded search | `scripts/setup-langgraph.ps1` (`uv run hub setup-langgraph`) & `src/hub/researcher.py` |
| 04 | [`google-gemini/gemini-cli`](https://github.com/google-gemini/gemini-cli) | Terminal coding & local CLI automation | Global `gemini` CLI (`npm install -g @google/gemini-cli`) |
| 05 | [`googleapis/python-genai`](https://github.com/googleapis/python-genai) | Official Gemini Python SDK (Interactions API) | `src/hub/config.py` (`uv run hub ask ...`) |
| 06 | [`firebase/genkit`](https://github.com/firebase/genkit) | TypeScript AI flows & Genkit Developer UI | `apps/genkit-app/src/index.ts` |
| 07 | [`google/A2A`](https://github.com/google/A2A) | Open Agent-to-Agent interoperability server | `src/agents/orchestrator/a2a_server.py` (`uv run hub a2a-serve`) |
| 08 | [`GoogleCloudPlatform/generative-ai`](https://github.com/GoogleCloudPlatform/generative-ai) | Enterprise Vertex AI notebooks & examples | `scripts/setup-references.ps1` (`uv run hub clone-refs`) |
| 09 | [`GoogleCloudPlatform/agent-starter-pack`](https://github.com/GoogleCloudPlatform/agent-starter-pack) | Production Google Cloud agent templates | `scripts/new-cloud-agent.ps1` (`uv run hub scaffold <name>`) |
| 10 | [`google-gemini/cookbook`](https://github.com/google-gemini/cookbook) | Official Gemini API recipes & examples | `scripts/setup-references.ps1` (`uv run hub clone-refs`) |

---

## Project Structure

```text
google-ai-hub/
├── .github/workflows/ci.yml         # CI workflow (pytest + hub doctor + Genkit typecheck)
├── pyproject.toml                   # Python 3.12+ project & `hub` CLI entrypoint
├── .env.example                     # Auth template (AI Studio key or Vertex AI)
├── LICENSE                          # MIT License
├── src/
│   ├── hub/
│   │   ├── config.py                # Env bridging, auth detection, Interactions API client
│   │   ├── loop.py                  # Gemini 4 Loop Set (Neon / Hydrogen / Carbon)
│   │   ├── extractor.py             # LangExtract presets (contract, article, entities)
│   │   ├── researcher.py            # Google Search grounding & Deep Research runner
│   │   └── cli.py                   # `hub` Typer CLI
│   └── agents/orchestrator/
│       ├── agent.py                 # ADK `root_agent` + tools
│       └── a2a_server.py            # `to_a2a(root_agent)` ASGI server
├── apps/genkit-app/                 # Firebase Genkit TypeScript flows
├── plugin/google-ai-stack/          # Portable Antigravity plugin (rules + skill)
├── scripts/                         # Setup & plugin installer scripts (.ps1 / .sh)
└── tests/                           # Pytest suite (`uv run pytest -v`)
```

---

## Prerequisites

- [**`uv`**](https://docs.astral.sh/uv/) (Python package & environment manager, manages Python 3.12 automatically)
- **Node.js 20+** and `npm` (for Gemini CLI and Genkit TypeScript app)
- **Git** (optional; used by `setup-langgraph` and `clone-refs`)

---

## Setup Guide (Windows / macOS / Linux)

### 1. Get the Code
Clone from GitHub:
```bash
git clone https://github.com/noodlestack/google-ai-hub.git
cd google-ai-hub
```
Or download `google-ai-hub-github.zip` or the `.whl` package from the [latest GitHub Release](https://github.com/noodlestack/google-ai-hub/releases/latest).

### 2. Install Python Dependencies
```bash
uv sync --python 3.12
```

### 3. Install Genkit TypeScript Dependencies & Gemini CLI
```bash
cd apps/genkit-app
npm install
cd ../..

npm install -g @google/gemini-cli
```

### 4. (Optional) Install the Global Antigravity Plugin
If you use Antigravity and want this 10-repo stack applied globally across all workspaces:

**Windows (PowerShell):**
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install-plugin.ps1
```

**macOS / Linux:**
```bash
bash ./scripts/install-plugin.sh
```

### 5. Authenticate (Choose Any Method That Works)

1. **Google AI Studio API Key (Fastest for SDKs & Apps)**:
   - Get a key at <https://aistudio.google.com/apikey>.
   - Copy `.env.example` to `.env` and set `GEMINI_API_KEY=your_key_here`.
   - `hub` automatically bridges `GEMINI_API_KEY` to `GOOGLE_API_KEY` and `LANGEXTRACT_API_KEY`.
2. **Gemini CLI Google OAuth (Zero API Key for Terminal Coding)**:
   ```bash
   gemini
   ```
   Choose **Sign in with Google** when prompted.
3. **Google Cloud Vertex AI (Production GCP)**:
   - Set `GOOGLE_GENAI_USE_VERTEXAI=true`, `GOOGLE_CLOUD_PROJECT=<your-project-id>`, and `GOOGLE_CLOUD_LOCATION=us-central1` in `.env`, and run `gcloud auth application-default login`.

### 6. Verify Your Setup
```bash
uv run hub doctor
uv run pytest -v
```
For Genkit TypeScript:
```bash
cd apps/genkit-app
npm run typecheck
npx tsx src/index.ts --check
```

---

## Usage Quickstart

```bash
# Autonomous Gemini 4 Loop Set (Plan -> Parallel Workers -> Deep Job -> Verify/Revise -> Answer)
uv run hub loop "Design and verify a multi-agent customer support architecture" --max-iterations 3

# Direct prompt (with optional Google Search + URL Context)
uv run hub ask "Summarize the A2A protocol in 3 bullets" --search

# Structured extraction from a contract, article, or text file
uv run hub extract "Acme Corp signed a $50,000 agreement on May 1, 2026 under Delaware law." --preset contract --out outputs

# Cited web research report (or --deep for Deep Research agent)
uv run hub research "Latest Gemini Interactions API features"

# Launch ADK Web UI (http://localhost:8000) or A2A Server (http://localhost:8080)
uv run hub agent-web
uv run hub a2a-serve

# Scaffold a new production Google Cloud agent via Agent Starter Pack
uv run hub scaffold my-cloud-agent --template adk_a2a --deploy cloud_run

# Clone LangGraph fullstack research UI or official cookbook/generative-ai repos (Windows PowerShell)
uv run hub setup-langgraph
uv run hub clone-refs
```

Launch the Genkit Developer UI:
```bash
cd apps/genkit-app
npm run genkit:ui
```

---

## License

Released under the [MIT License](./LICENSE).

---

## Support & Community

If **Google AI Stack Hub** saves you setup time, please **star this repository** on GitHub, join [Discussions](https://github.com/noodlestack/google-ai-hub/discussions), or read [CONTRIBUTING.md](./CONTRIBUTING.md) to add new workflows and presets.
