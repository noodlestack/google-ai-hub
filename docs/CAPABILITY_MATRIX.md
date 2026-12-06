# Capability Matrix

Inspect live machine-readable capabilities via `uv run hub providers --json`.

Every integration declares its true supported surface (`structured_output`, `streaming`, `tool_calling`, `embeddings`, `agent_protocol`, `vertex_support`, `local_mock`, `stability`) in `src/hub/capabilities.py` without faking parity across providers.
