# Google AI Stack Hub Architecture

```mermaid
flowchart TD
    CLI["hub CLI (doctor · providers · validate · demo · eval · loop)"]
    PROV["AIProvider Abstraction (GeminiProvider · MockProvider)"]
    CAP["Honest Capability Matrix (src/hub/capabilities.py)"]
    CONF["Typed HubSettings + Secret Redactor"]
    ORCH["ADK + A2A Orchestrator (src/agents/orchestrator/)"]
    GENKIT["Firebase Genkit Flows (apps/genkit-app/)"]

    CLI --> CONF
    CLI --> PROV
    CLI --> CAP
    CLI --> ORCH
    ORCH --> GENKIT
```
