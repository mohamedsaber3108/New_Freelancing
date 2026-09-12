# M9 — AI Layer — Completion Report (FINAL MILESTONE)

Status: **COMPLETE & VERIFIED**

## Scope delivered
The AI layer (blueprint Domain 14), implemented under the locked decision: **AI enhances the
deterministic engines, it is never the sole source of truth.** No change to `src/`.

### New app: `apps/ai`
- **Provider abstraction** (`providers.py`) — same pattern as the payment gateway:
  - `DeterministicProvider` (DEFAULT) — rule-based, offline, always available, **no external key
    required**. Keeps the whole platform correct and testable without any API dependency.
  - `LLMProvider` — used only when `AI_PROVIDER=llm` and `AI_API_KEY` is set; on ANY failure
    (missing key, network, timeout) it falls back to the deterministic result, so callers always
    get a valid answer.
  - `get_provider()` selects the configured provider; `refine()` improves prose while preserving
    the deterministic value as the source of truth.
- **Models** (`models.py`): `AIConversation`, `AIMessage` (stateful per-user assistant history).
- **Engines** (`engines.py`): `reply` (persists user+assistant turns, grounded deterministic
  answer refined by the provider), `messages` (history), `suggestions` (AISuggestion[] generated
  from REAL user context — at-risk projects, missing pricing, thin review history, open
  opportunities; empty-but-valid when there is nothing to suggest).
- **Refinement hooks** (`refine.py`): `refine_brief`, `refine_match_reasons`,
  `refine_pricing_rationale` — add AI prose (`_aiSummary`/`_aiNarrative`/`_aiRationale`) while
  leaving every structured field (scores, amounts, reasons, IDs) untouched.

### Endpoints (all under `/api/v1/`, authenticated + per-user)
- aiService: `GET /ai/messages`, `GET /ai/suggestions`, `POST /ai/reply` (AIMessage shape).
- `/freelancer/agent` (M8 stub) now delegates to the AI reply engine.

### Wiring
- Registered `apps.ai` in `LOCAL_APPS`; urls included after platform.
- Settings `AI_PROVIDER` (default `deterministic`) + `AI_API_KEY` (default empty).
- Emits `ai.reply` events + audit records; per-user scoped.

## Verification
- **Migrations**: `ai.0001_initial` created + applied; `manage.py check` — 0 issues.
- **OpenAPI**: `spectacular` — **0 errors**.
- **Tests**: **140 passed** (128 prior + 12 new): `tests/unit/test_m9_ai.py` (provider selection,
  deterministic context use, LLM-without-key fallback, refine preserves fallback + structured
  fields) and `tests/integration/test_m9_ai.py` (auth gating, reply persists 2-turn history,
  suggestions grounded in context, empty-valid for non-providers, freelancer agent via AI layer).
- **Live HTTP** (no API key configured): `/ai/reply` returned a grounded pricing answer,
  `/ai/messages` showed the 2-turn history, `/ai/suggestions` correctly returned empty for a
  non-provider, `/freelancer/agent` returned an assistant message with `actions`.
- **Frontend**: `git status --short src/` → **0 changes**.

## Decisions / notes
- The deterministic provider is the default so the production build has zero external AI
  dependency and is fully reproducible; a real LLM is a drop-in via env with automatic fallback.
- Suggestions and replies are grounded in real platform data — the AI never fabricates records;
  it surfaces concrete next actions computed from the user's actual state.
