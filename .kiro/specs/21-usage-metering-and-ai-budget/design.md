# Design: Usage metering and ai budget

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- Model `plans.UsagePeriod` (user, unit, period_start, granted, carried, used, reserved) and append-only `UsageEvent`. Same lock pattern as `ai/budget.py`.
- Add a `plan:<user>` monthly scope to `budget.scopes`. Keep `AICall` as the source for cost.
- The settings `AI_BUDGETS_USD.user_daily=0.5` stays as a burst guard.
- Keep prompts under 20k tokens, and use prompt caching for the stable system part. The recommended model has a higher price tier above 100k tokens.
- Free text answers and structured answers both pass through the gateway. No engine may call a provider directly.
