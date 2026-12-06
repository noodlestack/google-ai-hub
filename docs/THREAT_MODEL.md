# Threat Model

| Surface | Threat | Mitigation |
| :--- | :--- | :--- |
| CLI JSON output & logs | Accidental API key or Bearer token leakage | `redact_secrets` scrubs `AIza*`, `ghp_*`, `sk-*`, `Bearer *`, and sensitive keys |
| Untrusted prompts | Prompt injection attempting instruction override | `MockProvider` refusal fixtures & separation of system instructions from input |
| Configuration errors | Vertex AI enabled without `GOOGLE_CLOUD_PROJECT` | `hub validate` exits non-zero before launching servers |
| Telemetry | Unwanted outbound metrics by default | `telemetry_opt_out` defaults to `True`; A2A legacy telemetry disabled by default |
