# Default Google AI Stack (Global Rule)

Apply this Google AI stack by default to every workflow, automation, script, or software project unless the user explicitly specifies a different provider or framework.

## 10-Repo Routing Matrix

Choose the matching tool(s) from the official Google AI stack:

| Need / Capability | Official Repo | Package / CLI / Entry |
| :--- | :--- | :--- |
| Multi-agent Python orchestration & tool-use | `google/adk-python` | `google-adk`, `adk web`, `adk run` |
| Structured extraction from contracts, PDFs, reports, articles | `google/langextract` | `langextract` (`lx.extract`) |
| Web research & cited reports (fullstack UI / grounded research) | `google-gemini/gemini-fullstack-langgraph-quickstart` | LangGraph app or Gemini `google_search` + `url_context` / `deep-research-preview-04-2026` |
| Terminal coding & local CLI automation | `google-gemini/gemini-cli` | `@google/gemini-cli` (`gemini`) |
| Direct Gemini API calls, streaming, structured output | `googleapis/python-genai` / JS | `google-genai` (`client.interactions.create`), `@google/genai` |
| Fast AI app framework & typed flows (TS/JS/Python) | `firebase/genkit` | `genkit`, `@genkit-ai/google-genai` |
| Cross-agent interoperability & remote agent serving | `google/A2A` | `a2a-sdk`, `google.adk.a2a.utils.agent_to_a2a.to_a2a` |
| GCP notebooks & enterprise Vertex AI examples | `GoogleCloudPlatform/generative-ai` | Reference notebooks & recipes |
| Production Google Cloud agent templates & CI/CD | `GoogleCloudPlatform/agent-starter-pack` | `uvx agent-starter-pack create` |
| Gemini API patterns & recipes | `google-gemini/cookbook` | Reference recipes & cookbooks |

## Current Models & SDK Standards

- **Default model**: `gemini-4-hydrogen` (use `gemini-4-neon`, `gemini-4-carbon`, or `gemini-4-argon` for deep reasoning/coding; `gemini-3.5-flash-lite` for high-throughput low-cost tasks; `deep-research-preview-04-2026` for Deep Research on `v1beta`).
- **Gemini 4 Loop Set triad** (for multi-step execute -> verify -> revise workflows on a single stored `previous_interaction_id` thread):
  - **Neon (`gemini-4-neon`)**: Planner, Verifier, and Final Answer synthesizer
  - **Hydrogen (`gemini-4-hydrogen`)**: Parallel Workers
  - **Carbon (`gemini-4-carbon`)**: Deep-Job Specialist
- **Never use legacy/deprecated models or SDKs**: Never use `gemini-2.5-*`, `gemini-2.0-*`, `gemini-1.5-*`, `google-generativeai`, or `@google/generative-ai`.
- **Interactions API first**: Prefer `google-genai` (`from google import genai`) and `client.interactions.create(..., store=True, previous_interaction_id=...)` with `response_format` when supported; check the `gemini-api-dev` skill or `gemini_search_docs` MCP before writing Gemini API code.

## Authentication & Environment Rules

- Auto-detect credentials at runtime in priority order without hardcoding secrets:
  1. **Google AI Studio API Key**: `GEMINI_API_KEY` or `GOOGLE_API_KEY` (bridge to `LANGEXTRACT_API_KEY` when using `langextract`).
  2. **Vertex AI**: `GOOGLE_GENAI_USE_VERTEXAI=true` + `GOOGLE_CLOUD_PROJECT` + `GOOGLE_CLOUD_LOCATION` (with ADC).
  3. **Terminal OAuth**: `gemini` CLI signed in via Google account.
- On Windows, prefer `uv` (`uv run --python 3.12` / `uvx`) for Python projects rather than the Windows Store `python` stub.

## Reusable Starter Hub

- A ready-to-run hub combining all 10 repos lives at `__GOOGLE_AI_HUB_PATH__`.
- When scaffolding, automating, extracting documents, researching, or building agents with this stack, activate and follow the `google-ai-stack-builder` skill.
