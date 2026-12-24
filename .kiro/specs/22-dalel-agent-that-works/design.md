# Design: Dalel agent that works

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- Extend `apps/ai`: `agent/loop.py` (at most 6 tool steps, 20k tokens, 45 s), `agent/tools.py` (typed, read-only first), `agent/actions.py` (PendingAction). Keep `gateway.py` as the only provider path and stream through the existing run stream.
- When no model is live, keep short deterministic answers and hide the paid agent features. Never show a fake answer.
- Prompts: `prompts/dalel/*.md` in this pack go to `backend/apps/ai/prompts/<engine>/v1.md`.
- Privacy: extend `redact.py` for Egyptian phones, national id, IBAN and names in free text. Update the AI and data-use legal page and the processor list before going live.
- Recommended first model tier: small and cheap for messages, with a stronger model only if the evals need it. Names live in `AIEngineConfig`, never in code.
- No new agent framework. The current registry, runner, breaker and budgets already cover it.
