# ADR 0001: Provider Abstraction and Offline Mock Mode

## Context
Users and CI pipelines need to validate configuration, structured schemas, and prompt-injection defenses without requiring live API keys or incurring cloud token spend.

## Decision
1. Define a minimal `AIProvider` protocol (`generate`, `stream`, `structured_result`, `embed`, `count_tokens`, `list_models`, `health`, `capabilities`) implemented by both `GeminiProvider` and `MockProvider`.
2. Ship `hub demo --json`, `hub eval --json`, and `hub validate --json` so every core contract is verifiable offline.
