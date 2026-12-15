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

## Digest through the provider batch API
`AI_DIGEST_USE_BATCH=true` (default false) sends the daily progress digests as one provider batch
when `progress.digest` is live on an adapter that supports batches (Anthropic). The jobs wait in
status `batched` with `AIJob.batch_id`; the engine `progress.digest_poll` (queue bulk, beat every
10 minutes) reads finished batches, checks each answer with the same schema and number rule as a
normal call, and writes the AICall rows. A failed item, an invalid answer or a batch older than
26 hours ends with the deterministic digest. If the batch cannot be submitted (no price row,
budget, provider error) the per-project path runs instead. Never run against the real provider.

## meeting.recap (text, no video)
Input is text that a person pastes or uploads (meeting notes or a transcript). Baseline:
`apps/realtime/recap.py` (marked lines such as "Decision:", "Action:"). The engine may write a
better summary and find decisions in unmarked text; an answer with a number that is not in the
text is dropped. Used by `POST /consultations/<ref>/recap` (Spec 11) and
`POST /projects/<id>/meeting-recaps` (Spec 08 handover pack, field `meetingRecaps`). The eval set
has 50 cases; the baseline scores 0.84 because 8 cases use unmarked text only a model can read.

## Not built yet
`stream()` and `embed()` in the gateway; contract clause text (the library has codes and variables only,
`approved: false`, legal must supply wording); Presidio (regex recognisers instead, names and
addresses are not redacted); Langfuse is a flag only (no package installed).
