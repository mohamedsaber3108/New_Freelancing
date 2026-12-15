# Admin control centre (Spec 12)

Staff screens under `/admin/*`, backed by `apps/staffapi` and a few shared modules.

## Rules every staff write follows

`apps/core/staff_actions.py::sensitive` wraps the handler of every staff write endpoint:

1. active staff user whose platform role holds the named permission;
2. the MFA claim on the token when `STAFF_MFA_REQUIRED` is on;
3. a fresh step-up proof (`X-Step-Up-Token`) when the action moves money or changes config;
4. a written `reason` when the action needs one;
5. one transaction around the handler and one audit row with `before` and `after`. A 4xx answer
   rolls back and writes no row.

A test (`test_every_staff_write_endpoint_is_wrapped_by_sensitive`) walks the URL table and fails
for any staff write endpoint that is not wrapped. Known gap: `StaffDisputeSummaryView` (Spec 09).

`STAFF_MFA_REQUIRED` stays **off by default**. A startup warning (`staffapi.W001` and a log line)
says so, and `/admin/staff-mfa` lists who has not enrolled. The owner sets
`STAFF_MFA_REQUIRED=true` in the server environment once that page shows nobody missing.

## Maker/checker

`MakerChecker` (apps.core) holds a request from one staff user that a different one must decide.
The database refuses `checker == maker`, and only one request can be pending per item.

- Refund: `POST /refunds/<uuid>/execute` now **opens a request** (202). A different staff user
  approves in `/admin/finance` > Approvals (`POST /staff/finance/approvals/<uuid>/decision`);
  the ledger posting runs in that transaction.
- Payout batches: drafted by the maker, approved by a different person (existing rule in
  `apps.billing.batches`), then export and mark-paid, each with step-up and an audit row.

## Feature flags

`apps/core/flags.py` is the list. Three kinds: `switch` (env default plus a django-waffle
`Switch` named `usam.<key>`; the row wins, no row means the env value), `env` (read-only here),
`ai_engine` (`AIEngineConfig.enabled`, only for engines that have a model adapter).
Wired to `flags.is_on`: `search.use_index`, `search.embeddings`,
`realtime.message_notifications`. To make another env flag editable, move its call site to
`flags.is_on` and add it to `FLAGS` with kind `switch`.

## Config

Only the active `FeeSchedule` fields can be changed (limits in `admin_ops.FEE_LIMITS`). A save
makes a new schedule row and retires the old one. AI budgets and ranking weights are shown
read-only. No secret is ever read or returned.

## Support SLA

Targets (hours, first reply / resolution): urgent 1/4, high 4/24, normal 24/72, low 72/168.
Override with `SUPPORT_SLA_HOURS = {"urgent": (1, 4), ...}`. Due times are stored when the
ticket opens. There is no pause clock while waiting for the customer.

## Help centre

`HelpArticle` is a draft until `publish()`, which needs a staff user. A database constraint
refuses a published row with no publisher. `helpcentre.services.create_ai_draft` can only make
drafts. Public API: `GET /help/articles`, `GET /help/articles/<slug>` (published only).
`GET /public/homepage-metrics` returns a count only when it reaches
`HOMEPAGE_METRICS_MIN_SAMPLE` (default 30); below that the number is left out, never replaced.

## Rollback

Migrations: `core 0002`, `platform_shared 0008`, `helpcentre 0001` (all additive). Remove the
`waffle` app only after reverting the three `flags.is_on` call sites. The refund execute change
can be reverted by restoring the old `RefundExecuteView.post`.
