# M8 — Finance completion + Enterprise + Growth/CRM — Completion Report

Status: **COMPLETE & VERIFIED**

## Scope delivered
Two new apps completing the finance lifecycle and the remaining frontend surfaces
(freelancer growth/CRM + platform shared layer), plus recurring billing on Celery. No change
to `src/`.

### New app: `apps/billing` (finance completion — Domain 9 part 2)
- **Models**: `Subscription`, `Retainer` (recurring, with billing cycle + dunning states),
  `Coupon`, `Compensation` (make-good credit/refund), `PayoutBatch`, `BillingInvoiceRun` (audit).
- **Engine** (`engine.py`):
  - `process_payout` — completes the escrow lifecycle: debits `provider_earnings` (settles the
    liability) and credits `escrow` (asset finally leaves platform custody). `process_all_payouts`
    batches every provider with an eligible balance.
  - `charge_subscription` / `charge_retainer` — settle via the finance gateway; advance the next
    bill date; retainer overage (hours over included × rate) is billed and credited to the
    provider's earnings; failure triggers dunning (past_due → cancelled after 3 attempts).
  - `run_billing_cycle` — bills all due subscriptions + retainers.
  - `issue_compensation`, `apply_coupon`.
- **Celery tasks** (`tasks.py`): `usam.billing.run_billing_cycle` (daily) and
  `usam.billing.process_payouts` (weekly), registered in `CELERY_BEAT_SCHEDULE`.

### New app: `apps/platform` (shared layer + growth/CRM — Domains 12, 13)
- **Models**: per-user `PlatformNotification`, `NotificationPreference`, `ProfileSettings`,
  `PrivacySettings`, `AIMemorySettings`, `MatchPreferences`, `SupportTicket`, `Conversation`,
  CRM `Lead` + `ClientRecord`.
- **Projections**: settings get-or-create with sane defaults; read surfaces
  (calendar/documents/data-room/system-status/support) compute empty-but-valid shapes;
  freelancer growth/CRM (overview/opportunities/leads/clients/analytics/growth/learning/
  launchpad/settings/agent) compute from real Provider/Project/Lead/Client data.

### Endpoints (all under `/api/v1/`, authenticated + ownership-scoped)
- platformService: `conversations`, `thread/{id}`, `notifications`, `notification-update`,
  `notification-read-all`, `notification-preferences` (GET+POST), `calendar`, `documents`,
  `data-room`, `support`, `ticket-open`, `profile-settings` (GET+POST), `privacy` (GET+POST),
  `ai-memory` (GET+POST), `memory-forget`, `system-status`.
- freelancerService: `overview`, `opportunities`, `opportunities/action`, `match-preferences`,
  `leads`, `clients`, `analytics`, `growth`, `learning`, `launchpad`, `settings`, `agent`,
  `retainers`.
- GET and save share the same path (differentiated by HTTP method) for prefs/settings/privacy/
  ai-memory, exactly as the frontend expects.

## Verification
- **Migrations**: `billing.0001_initial`, `platform_shared.0001_initial` created + applied;
  `manage.py check` — 0 issues.
- **OpenAPI**: `spectacular` — **0 errors** (POST views annotated with `@extend_schema(request=...)`).
- **Tests**: **128 passed** (109 prior + 19 new): `tests/unit/test_m8_billing.py` (payout escrow
  drawdown, no-payout on zero, batch payout, subscription charge+advance, coupon discount,
  retainer charge + provider credit + cycle reset, full billing cycle, compensation→credit) and
  `tests/integration/test_m8_platform.py` (auth gating, notification prefs GET/POST, profile/
  privacy/ai-memory roundtrip, notifications flow, support ticket, system status, calendar/
  documents/data-room shapes, freelancer overview/growth/settings, leads/clients, agent +
  opportunity action, retainers).
- **Live Celery** (M8 exit criterion): `run_billing_cycle` charged 2 (subscription + retainer);
  retainer credited $3,000 to provider earnings; `process_payouts` drew earnings down to $0
  (escrow asset settled). Subscriptions + retainers bill correctly; payouts process.
- **Frontend**: `git status --short src/` → **0 changes**.

## Decisions / notes
- The ledger remains the single source of truth; billing models track scheduling/lifecycle only.
  Payout completes the escrow lifecycle started at funding (M5) and half-completed at acceptance
  (M7): funding → escrow asset + client_funds liability; acceptance → client_funds → provider_earnings;
  payout → provider_earnings settled + escrow asset drawn down.
- Subscriptions/coupons/referrals/customer-success have **no frontend contract** (confirmed by
  investigation), so they are implemented backend-internally toward the roadmap exit criteria;
  they surface through existing finance projections (e.g. referral credits already appear via
  `/platform/credits`). No net-new frontend-facing endpoints were invented.
- Enterprise SSO/SCIM/vendors/assignments are served by the existing generic
  `/org/sections/{persona}/{key}` (M6) — no separate typed contract exists to build against.
- Real payment-provider integration stays behind the M5 gateway abstraction (deploy/compliance
  dependent); the `MockGateway` keeps the full billing + payout flow correct and testable.
