# Changelog

All notable changes to **Google AI Stack Hub** are documented in this file.

## [0.2.1] - 2026-12-06

### Added
- Zero-key `hub loop --demo` mode (`build_demo_runner`) demonstrating a 2-round verify-and-revise loop offline.
- Cross-platform Python implementation for `hub setup-langgraph` and `hub clone-refs` (works on Windows, macOS, and Linux).
- Live ASGI HTTP test for the A2A Agent Card endpoint (`GET /.well-known/agent-card.json`) plus CLI `--demo` and portable plugin tests.
- GitHub community files (`CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, issue templates) and Mermaid loop diagram in `README.md`.

## [0.2.0] - 2026-12-06

### Added
- **Gemini 4 Loop Set** (`src/hub/loop.py` + `uv run hub loop`): Plan (`gemini-4-neon`) -> Parallel Workers (`gemini-4-hydrogen`) -> Deep Job (`gemini-4-carbon`) -> Verify & Revise (`gemini-4-neon`) -> Final Answer on one stored Interactions API thread (`store=True`, `previous_interaction_id`).
- `run_autonomous_loop` tool on ADK `root_agent` and `geminiLoopSetFlow` in `apps/genkit-app`.

## [0.1.0] - 2026-12-05

### Added
- Initial release uniting all 10 official Google AI & Gemini repositories with `hub` CLI, ADK + A2A orchestrator, LangExtract presets, Research runner, Genkit TypeScript app, and portable Antigravity plugin.
