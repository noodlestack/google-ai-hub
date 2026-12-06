# Operations Runbook

## Zero-Key Diagnostics & Conformance

```bash
uv run hub doctor --json
uv run hub validate --json
uv run hub providers --json
uv run hub demo --json
uv run hub eval --json
```

## Troubleshooting

- If `hub validate` reports `GOOGLE_GENAI_USE_VERTEXAI=true requires GOOGLE_CLOUD_PROJECT`, set `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION` or switch to `GEMINI_API_KEY`.
- For offline/CI environments, pass `--mock` to `hub ask` or `--demo` to `hub loop`.
