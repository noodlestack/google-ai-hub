---
name: google-ai-stack-builder
description: >-
  Use this skill whenever building workflows, automations, AI agents, document
  extraction pipelines, cited research tools, Genkit flows, A2A services,
  Gemini CLI automations, or Google Cloud agent deployments using the 10-repo
  Google AI stack and the local google-ai-hub starter project.
---

# Google AI Stack Builder

Orchestrate and extend the 10-repo Google AI stack from the reusable starter hub at `__GOOGLE_AI_HUB_PATH__`.

## Step 1: Diagnose Environment & Auth

Run the hub health check before executing workflows or scaffolding:

```bash
cd "__GOOGLE_AI_HUB_PATH__"
uv run hub doctor
```

Verify which authentication path is active (`GEMINI_API_KEY` / `GOOGLE_API_KEY` for Google AI Studio, or `GOOGLE_GENAI_USE_VERTEXAI=true` + `GOOGLE_CLOUD_PROJECT` for Vertex AI, or `gemini` CLI OAuth). If unconfigured, guide the user to copy `.env.example` to `.env` or run `gemini` to sign in with Google.

## Step 2: Select the Right Tool(s)

Match the user's goal to the stack:

- **Autonomous Gemini 4 Loop Set (Execute → Verify → Revise)**: `hub loop` (`src/hub/loop.py` running Neon planner/verifier -> parallel Hydrogen workers -> Carbon deep-job specialist on one stored `previous_interaction_id` thread).
- **Direct Gemini calls / structured JSON / search grounding**: `hub ask` (`src/hub/config.py` using `google-genai` Interactions API).
- **Contract, report, or article extraction**: `hub extract` (`src/hub/extractor.py` using `langextract`).
- **Cited web research**: `hub research` (`src/hub/researcher.py` using `google_search` + `url_context` or `deep-research-preview-04-2026`), or clone the full-stack UI with `hub setup-langgraph`.
- **Multi-agent orchestration**: `hub agent-web` (`src/agents/orchestrator/agent.py` via `google-adk`).
- **Agent-to-Agent interoperability**: `hub a2a-serve` (`src/agents/orchestrator/a2a_server.py` via `to_a2a` + `uvicorn`).
- **TypeScript / full-stack AI flows**: `apps/genkit-app/` (`genkit` + `@genkit-ai/google-genai`).
- **Terminal coding & local automation**: `gemini` (`@google/gemini-cli`).
- **Production GCP project scaffolding**: `hub scaffold <name>` (wraps `uvx agent-starter-pack create`).
- **Reference cookbooks & notebooks**: `hub clone-refs` (shallow-clones `google-gemini/cookbook` and `GoogleCloudPlatform/generative-ai`).

## Step 3: Extend or Scaffold Cleanly

1. For quick automations or prototypes, add tools to `src/agents/orchestrator/agent.py`, extraction presets to `src/hub/extractor.py`, or Genkit flows to `apps/genkit-app/src/index.ts`.
2. For standalone production services, run `uvx agent-starter-pack create <project_name> -a <adk|adk_a2a|agentic_rag|langgraph|adk_live> -d <cloud_run|agent_engine>`.
3. Always verify changes with `uv run pytest -v` (Python) and `npm run typecheck` (Genkit TypeScript).

## Reference

See [repos-playbook.md](./references/repos-playbook.md) for all 10 GitHub URLs, packages, CLI commands, auth variables, and local file mappings.
