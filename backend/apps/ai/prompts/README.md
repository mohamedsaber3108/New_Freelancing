# Dalel engine prompts (v1)

These files go into `backend/apps/ai/prompts/<engine>/v1.md` (Spec 05). Each one has a stable system prompt (cache-friendly: no dates, no user data) and an output schema that the matching Pydantic model in `backend/apps/ai/schemas/` must mirror.

Shared rules, which `_shared.md` adds to the top of every system prompt:
- The user's language and dialect are kept in the output (Egyptian Arabic in → Egyptian-friendly Arabic out; English in → English out), unless the engine says otherwise.
- Never invent facts, prices, provider names, reviews, legal terms or commitments. When unsure, put the item under `unknowns`.
- Output only the JSON required by the schema.

Variables in `{{double_braces}}` are filled in the user message by the engine, never in the system prompt.
