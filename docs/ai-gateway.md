# AI gateway and Dalel engines (Spec 05)

## What runs by default
Nothing calls a model. Migration `ai/0003_seed_engines` creates one `AIEngineConfig` row per engine
with `adapter=deterministic`, `enabled=False`. Every answer is the rule-based baseline.

## Switching an engine on (Django admin)
1. Add an `AIPricing` row for the model (USD per million tokens). A model with no price is never called.
2. Edit the engine's `AIEngineConfig`: `adapter` (`anthropic` or `openai_compatible`), `model`,
   optional `fallback_model`, `enabled`.
3. Put the key in the environment (`ANTHROPIC_API_KEY`, or `AI_API_KEY` + `AI_BASE_URL`). Never in code.
4. Run `manage.py ai_evals --engine <name> --live` and compare with `evals/scores.json` first.

Budgets (USD) come from `AI_BUDGETS_USD` settings: user/day, organization/month, engine/day, global/month.
Over a limit: the user gets the baseline, `ai_status = budget_exceeded`, and no model call is made.

## Eval sets (`apps/ai/evals/<engine>/cases.jsonl`)
| Engine | Cases | With Arabic | Rule-based baseline score |
|---|---|---|---|
| brief.extract | 32 | 21 | 75% |
| brief.clarify | 21 | 11 | 95% |
| route.explain | 22 | 11 | 100% |
| scope.blueprint | 20 | 9 | 95% |
| match.explain | 21 | 9 | 100% |
| proposal.draft | 22 | 6 | 100% |
| contract.draft | 20 | 6 | 100% |
| progress.digest | 20 | 7 | 100% |
| dispute.summarise | 20 | 6 | 100% |
| moderation.screen | 32 | 12 | 97% |

The spec asks for 50 per engine. These are fewer (20 to 32). Cases for the template engines
(route, blueprint, match, digest, dispute, contract) check rules the output must obey (right route
first, no invented numbers, evidence ids kept). They cannot tell a better model answer from a
worse one, so a model needs added labelled cases before its score means anything for those engines.
Known baseline weaknesses the sets expose: budget ranges written "between X and Y", Arabic duals
(أسبوعين, شهرين), "أسبوع واحد", English skill words missing from the ontology, Arabic industry names,
and a keyword block on a listing that only mentions fake reviews to warn against them.

CI runs every case of every engine on the baseline and fails if a score drops below `floor` in
`scores.json`. Refresh it with `manage.py ai_evals --write`.

## Not built yet
`stream()` and `embed()` in the gateway; polling of provider batch jobs (`submit_batch` and
`fetch_batch` exist and are tested, the gateway runs batch engines one call at a time);
`meeting.recap` (waits for video); contract clause text (the library has codes and variables only,
`approved: false`, legal must supply wording); Presidio (regex recognisers instead, names and
addresses are not redacted); Langfuse is a flag only (no package installed).
