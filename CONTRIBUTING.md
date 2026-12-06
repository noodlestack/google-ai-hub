# Contributing to Google AI Stack Hub

Thank you for helping make **Google AI Stack Hub** better!

## Local Development Setup

```bash
git clone https://github.com/noodlestack/google-ai-hub.git
cd google-ai-hub
uv sync --python 3.12
```

For the Genkit TypeScript app:

```bash
cd apps/genkit-app
npm install
cd ../..
```

## Verification Before Opening a Pull Request

Run all checks locally (none require a live API key):

```bash
uv run pytest -v
uv run hub doctor
uv run hub loop "Verify contribution" --demo
cd apps/genkit-app && npm run typecheck && npx tsx src/index.ts --check
```

## Guidelines

- Keep `GEMINI_API_KEY`, `.env` files, and personal local paths out of commits.
- Use current Gemini models (`gemini-4-neon`, `gemini-4-hydrogen`, `gemini-4-carbon`, `gemini-3.5-flash-lite`) and the `google-genai` Interactions API.
- Add or update unit tests in `tests/test_hub.py` for any new CLI commands, extraction presets, or loop behaviors.
