# 10-Repo Google AI Stack Playbook

Reference map connecting all 10 official Google AI repositories to packages, commands, and local hub paths under `__GOOGLE_AI_HUB_PATH__`.

| # | Repository | URL | Package / CLI | Local Hub Path / Command |
| :--- | :--- | :--- | :--- | :--- |
| 01 | `google/adk-python` | https://github.com/google/adk-python | `google-adk` | `src/agents/orchestrator/agent.py`, `uv run hub agent-web` |
| 02 | `google/langextract` | https://github.com/google/langextract | `langextract` | `src/hub/extractor.py`, `uv run hub extract` |
| 03 | `google-gemini/gemini-fullstack-langgraph-quickstart` | https://github.com/google-gemini/gemini-fullstack-langgraph-quickstart | Git template + LangGraph | `scripts/setup-langgraph.ps1`, `uv run hub setup-langgraph` (plus `src/hub/researcher.py`) |
| 04 | `google-gemini/gemini-cli` | https://github.com/google-gemini/gemini-cli | `@google/gemini-cli` (`gemini`) | Global CLI: `gemini` (or `npx @google/gemini-cli`) |
| 05 | `googleapis/python-genai` | https://github.com/googleapis/python-genai | `google-genai` | `src/hub/config.py`, `src/hub/researcher.py`, `uv run hub ask` |
| 06 | `firebase/genkit` | https://github.com/firebase/genkit | `genkit`, `@genkit-ai/google-genai` | `apps/genkit-app/src/index.ts` |
| 07 | `google/A2A` | https://github.com/google/A2A | `a2a-sdk`, `google-adk[a2a]` | `src/agents/orchestrator/a2a_server.py`, `uv run hub a2a-serve` |
| 08 | `GoogleCloudPlatform/generative-ai` | https://github.com/GoogleCloudPlatform/generative-ai | Reference notebooks | `scripts/setup-references.ps1`, `uv run hub clone-refs` |
| 09 | `GoogleCloudPlatform/agent-starter-pack` | https://github.com/GoogleCloudPlatform/agent-starter-pack | `uvx agent-starter-pack` | `scripts/new-cloud-agent.ps1`, `uv run hub scaffold <name>` |
| 10 | `google-gemini/cookbook` | https://github.com/google-gemini/cookbook | Reference recipes | `scripts/setup-references.ps1`, `uv run hub clone-refs` |

## Authentication Options

1. **Google AI Studio API Key (fastest for SDKs)**:
   - Obtain key from https://aistudio.google.com/apikey
   - Copy `.env.example` -> `.env` and set `GEMINI_API_KEY=...`
   - `hub.config.load_hub_env()` bridges `GEMINI_API_KEY` to `GOOGLE_API_KEY` and `LANGEXTRACT_API_KEY`.
2. **Gemini CLI Google OAuth (zero API key for terminal work)**:
   - Run `gemini` and choose **Sign in with Google**.
3. **Google Cloud Vertex AI (production)**:
   - Set `GOOGLE_GENAI_USE_VERTEXAI=true`, `GOOGLE_CLOUD_PROJECT=<id>`, `GOOGLE_CLOUD_LOCATION=us-central1`, and configure Application Default Credentials (`gcloud auth application-default login`).

## Starter Snippets

### Python (`google-genai` Interactions API)

```python
from google import genai

client = genai.Client()
interaction = client.interactions.create(
    model="gemini-4-hydrogen",
    input="Summarize the key risks in this architecture.",
)
print(interaction.output_text)
```

### LangExtract (`langextract`)

```python
import langextract as lx

result = lx.extract(
    text_or_documents=text,
    prompt_description="Extract parties, obligations, and dates verbatim.",
    examples=[...],
    model_id="gemini-4-hydrogen",
)
```

### ADK + A2A (`google-adk[a2a]`)

```python
from google.adk.agents.llm_agent import Agent
from google.adk.a2a.utils.agent_to_a2a import to_a2a

app = to_a2a(root_agent)
```
