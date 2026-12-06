# Security Policy

## Credential Hygiene

- Never commit `.env` files, Google AI Studio API keys (`GEMINI_API_KEY`, `GOOGLE_API_KEY`), or Google Cloud service account JSON keys.
- Use `.env.example` as a template and store secrets only in local untracked `.env` files or environment variables.
- Do not hardcode credentials in `src/`, `apps/`, `scripts/`, or `plugin/`.

## Reporting a Vulnerability

If you discover a security issue or accidental credential exposure in this repository:

1. Do **not** open a public issue with sensitive details or reproduction secrets.
2. Report it privately via [GitHub Security Advisories](https://github.com/noodlestack/google-ai-hub/security/advisories/new) on `noodlestack/google-ai-hub`.
