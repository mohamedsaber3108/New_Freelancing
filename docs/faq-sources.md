# Pricing and FAQ sources

Every claim on `/pricing` (plans in `src/features/marketing/content.ts`, answers in `src/features/marketing/pricing-faqs.ts`, headings in `src/routes/pricing.tsx`) must name a backend source here. A claim without a source is removed. `scripts/gaps-final-frontend.test.mjs` fails when a question or plan line is not listed in this file.

## FAQ answers

| Question | Claim | Source |
| --- | --- | --- |
| When am I charged? | Payment is per milestone; the first is paid at checkout, the rest later | `backend/apps/finance/funding.py` `fund_first_milestone`, `fund_milestone` ("Pay for one milestone") |
| When am I charged? | Funded money is held | `backend/apps/engagement/models.py` `MilestoneState.FUNDED`, `settle_milestone_intent` posts escrow (`backend/apps/finance/funding.py`) |
| When is the money released to the provider? | Release after the client accepts | `backend/apps/engagement/models.py` transition `release` (ACCEPTED to RELEASED) |
| When is the money released to the provider? | Automatic acceptance after a set number of days, default 7, set in the fee schedule | `backend/apps/engagement/milestones.py` module text; `backend/apps/finance/models.py` `FeeSchedule.auto_release_days` |
| When is the money released to the provider? | Asking for changes stops the timer; an open dispute stops auto-release | `backend/apps/engagement/milestones.py`; `backend/apps/engagement/delivery.py` (auto-release engine skips projects with an open dispute) |
| What if scope changes? | Written change orders | `backend/apps/finance/commerce.py` contract draft `change_policy` ("Scope changes handled via written change orders.") |
| Can I cancel a milestone? | Funded milestone not started: client cancels, full refund | `backend/apps/finance/refunds.py` `cancel_before_start`; `Milestone.cancel_refund` |
| Can I cancel a milestone? | After work starts: partial refund by agreement, or a dispute | `backend/apps/finance/refunds.py` `propose_partial_refund`; `Milestone.agree_split`; `backend/apps/trust/disputes.py` `open_dispute` |
| Can I cancel a milestone? | The contract sets the terms; no notice period is stated on the page | The contract draft text is a draft default in `backend/apps/finance/commerce.py`, so the page does not repeat its 7-day notice. Owner decision needed on a fixed policy. |
| What fees will I see? | The quote shows the platform fee and taxes before payment | `backend/apps/finance/commerce.py` (`platform_fee`, `taxes` from the quote on the order); `FeeSchedule` in `backend/apps/finance/models.py` |

## Plans

| Line | Source |
| --- | --- |
| Individual: Free to browse and scope | No charge exists for browsing, matching or scoping: fees are set on the order quote only (`backend/apps/finance/commerce.py`) |
| AI discovery and scoping | `/dalel` is a real route (`docs/route-matrix.md`), `backend/apps/ai/dalel` |
| Escrow-funded milestones | `backend/apps/finance/funding.py`, `backend/apps/finance/ledger.py` |
| Platform fee and taxes shown on the quote before you fund | `backend/apps/finance/commerce.py` |
| Business: On request | No plan price exists in the backend (no plan table; `backend/apps/billing/models.py` has `Subscription` but no plan price). The earlier "$249 per month" had no source and was removed. |
| Private talent pool and saved squads | `/business/private-talent` and `/client/squad` are real routes (`docs/route-matrix.md`) |
| Approval chains for spend | `/business/approvals` is a real route (`docs/route-matrix.md`) |
| Enterprise: On request, negotiated | No source for a price. "Negotiated commercial terms" is the absence of a list price. |
| Procurement workflows | `/enterprise/procurement` is a real route (`docs/route-matrix.md`) |

## Removed because no source was found

- "5% platform fee" and "3% platform fee" per plan: the backend has one platform fee, `FeeSchedule.platform_fee_pct` (default 10), and no per-plan percentage (`backend/apps/finance/fees.py` module text records this as an open owner question).
- "$249 per month" Business price.
- "Proof of work on every acceptance", "Delivery analytics and QA gates" (the `/business/analytics` route is mock), "Dedicated delivery assurance", "SSO, audit trails and data controls" (`/enterprise/sso` is a support request page, SSO is not built), "Vendor ... workflows" (`/enterprise/vendors` is mock).
- "Fees apply when work is accepted": the fee is part of the order total paid at funding.

BLOCKED-OWNER: plan prices, per-plan fee percentages and a fixed cancellation notice period. Until the owner decides, the page says "On request".
