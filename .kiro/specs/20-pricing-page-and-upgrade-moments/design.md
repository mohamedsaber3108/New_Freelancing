# Design: Pricing page and upgrade moments

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- Replace `pricingPlans` in `src/features/marketing/content.ts` for the freelancer tab only. Keep the client content and FAQ.
- Components: `PlanCards`, `PlanTable` (grouped: Dalel, winning work, profile, protection), `IntervalSwitch`, `CurrencyNote`. On mobile the table becomes one plan at a time with a sticky plan switch.
- Use current design tokens and components. Middle card emphasis is a border, not a fake "most popular" label.
- Public endpoint `GET /api/v1/plans/public?country=&currency=`, cached by version, country and currency.
- Events: `pricing_viewed`, `plan_selected`, `checkout_started`, `subscription_started`, `limit_reached`, `upgrade_prompt_shown`, `cancel_reason`, through the existing consent-aware analytics.
