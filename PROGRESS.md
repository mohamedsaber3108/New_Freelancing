# PROGRESS: USAM Freelancing

Last update: 2026-12-15 (autonomous mode). Integration branch: `freelancing/integration-wave3` (PR 52 -> PR 46 -> PR 40 -> main). Nothing is merged to `main`; the live server still runs `698f0ce`.

## Morning summary

_Written at the end of the run._

## Overall

Final independent audit of `freelancing/integration-wave5` (2026-12-15 09:00 UTC): 151 of 184 ✅ (82%), 5 ⛔ waiting on you, 28 🟡 being closed by wave 6. Backend 1808 passed; CI frontend, api-types, secrets green.

## Conversation tasks

| # | Task | Status |
|---|---|---|
| C1 | Site down 2026-12-08 | ✅ fixed live (containers started, DNS updated) |
| C2 | Elastic IP | ⛔ needs you (AWS console) |
| C3 | Restart policy | ✅ code + test of compose (in PR 40) |
| C4 | Master order: applicability + execution | ✅ doc `docs/master-transformation/00_SCOPE_AND_APPLICABILITY.md`; execution = specs below |
| C5 | Staff MFA screen | ✅ (PR 30, in PR 40) |
| C6 | Freelancer settings save | ✅ (PR 31, in PR 40) |
| C7 | AllowAny review + security report | ✅ (PR 29, PR 36 registry test) |
| C8 | Empty analytics pages | ✅ (PR 32) |
| C9 | Deploy commands | ✅ below and `docs/master-transformation/06_DEPLOY_AND_ROLLBACK.md` |
| C10 | USAM Kiro Pack, 15 specs | 🟡 see checklist |
| C11 | Everything live | ⛔ needs you: merge PR 40 to `main` and run the deploy commands |

## Work in progress

| Wave | Scope | State |
|---|---|---|
| 5 | PRs 59-61 merged into integration-wave5 (PR 62) | ✅ |
| 6 | last frontend items (dnd-kit, axe sweep, code splitting, hire-page stats, case-study numbers removed) | 🟡 running |
| 6 | frontend tests and UIs (login-before-checkout, AI dashboard, payout destinations, timers, chat, compare tray) | 🟡 running |
| 6 | backend (plan fees, real-text Arabic PDF, off-platform invoices, per-minute billing, interview rooms, metrics, log collector, Sentry, k6 register, WhatsApp adapter) | 🟡 running |

## Checklist (spec task lines, final audit)


### 01 p0-money-and-access-fixes

| Task | Status | Gap |
|---|---|---|
| 1 | 🟡 | process task (rebase, Local CI, PR); see sub-lines |
| 1.1 | 🟡 | no PR or Local CI run is verifiable from the checkout |
| 1.2 | 🟡 | no PRs/Local CI verifiable; docs branch untested |
| 2 | ✅ |  |
| 2.1 | ✅ |  |
| 2.2 | ✅ |  |
| 3 | ✅ |  |
| 3.1 | ✅ |  |
| 3.2 | ✅ |  |
| 4 | ✅ |  |
| 4.1 | ✅ |  |
| 4.2 | ✅ |  |
| 4.3 | ✅ |  |
| 5 | ✅ |  |
| 5.1 | ✅ |  |
| 5.2 | ✅ |  |
| 5.3 | ✅ |  |
| 6 | ✅ |  |
| 6.1 | ✅ |  |
| 6.2 | ✅ |  |
| 6.3 | ✅ |  |
| 7 | 🟡 | - |
| 7.1 | 🟡 | no test exercises the frontend login-before-checkout flow |
| 7.2 | ✅ |  |
| 8 | ✅ |  |
| 9 | ✅ |  |
| 9.1 | ✅ |  |

### 02 platform-upgrade-and-hygiene

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 1.1 | ✅ |  |
| 1.2 | ✅ |  |
| 1.3 | ✅ |  |
| 2 | ✅ |  |
| 2.1 | ✅ |  |
| 2.2 | ✅ |  |
| 2.3 | ✅ |  |
| 2.4 | ✅ |  |
| 2.5 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | ✅ |  |

### 03 engine-runtime

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | ✅ |  |
| 5.1 | ✅ |  |
| 5.2 | ✅ |  |
| 5.3 | ✅ |  |
| 5.4 | ✅ |  |
| 6 | ✅ |  |
| 7 | ✅ |  |
| 8 | ✅ |  |

### 04 Search and matching engine

| Task | Status | Gap |
|---|---|---|
| 1 | 🟡 | docker-compose.yml `db` still `postgres:16-alpine` (deliberate, comment points to deploy/RUNBOOK.md); image not switched to pgvector/pgvector:pg16; migration never run against real Postgres |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | 🟡 | Model download in image build is off by default and the Dockerfile step was written without building an image (comment says so); real SentenceTransformer encoder never run, only a missing-package test |
| 6 | ⛔ | A PostgreSQL+pgvector server: ::test_postgres_hybrid_retrieval_end_to_end and test_search_gaps.py::test_postgres_facets_equal_the_python_counts are SKIPPED (need Postgres); only SQL shape and the SQLi |
| 7 | ✅ |  |
| 8 | ✅ |  |
| 9 | ✅ |  |
| 10 | ✅ |  |
| 11 | ✅ |  |
| 12 | ⛔ | Production-size PostgreSQL server: ::test_postgres_first_page_p95_under_600ms_with_10k_providers_and_30k_services SKIPPED; p95 < 600 ms never measured |
| 13 | ✅ |  |

### 05 AI gateway and Dalel agents

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | ✅ |  |
| 6 | ✅ |  |
| 6.1 | ✅ |  |
| 6.2 | ✅ |  |
| 6.3 | ✅ |  |
| 6.4 | ✅ |  |
| 6.5 | ✅ |  |
| 6.6 | ✅ |  |
| 6.7 | ✅ |  |
| 6.8 | ✅ |  |
| 7 | ✅ |  |
| 8 | ✅ |  |
| 9 | ✅ |  |
| 10 | 🟡 | The frontend page has no test of any kind (no script or e2e references it) |
| 11 | ✅ |  |

### 06 Payments, escrow and payouts (Egypt)

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | ✅ |  |
| 6 | 🟡 | Warranty part done. Fee by plan (Individual 5%, Business 3%) is NOT implemented: no plan model or per-plan percentage; fees.py states this as a shortcut pending owner question Q6 |
| 7 | 🟡 | Backend (destinations, safety rules, weekly batch, bank-file maker/checker) done; no frontend for adding/changing payout destinations (grep of src finds only api.gen.ts); no provider payout API (bank- |
| 8 | ✅ |  |
| 9 | ✅ |  |
| 10 | ✅ |  |
| 11 | ✅ |  |
| 12 | 🟡 | Checkout, return page and timer helper are tested at source level; no test of the milestone timer action buttons or of the real-balances screen; payout destination UI missing (see 7) |
| 13 | ⛔ | A Paymob test-mode account, its keys (secret, public, HMAC, API, integration ids) and a public HTTPS staging URL; nothing was run against Paymob |

### 07 Real-time messaging, notifications, files and calls

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | 🟡 | no test renders or drives the chat UI: typing indicator, read receipts, edit/delete UI and optimistic send are covered only by source-text matching; backend side is tested |
| 6 | ✅ |  |
| 7 | ✅ |  |
| 8 | ✅ |  |
| 9 | ✅ |  |
| 10 | ✅ |  |
| 11 | ⛔ | outside party: a LiveKit server/project with URL + API key/secret, an S3 bucket for Egress, a transcription provider (none ships; recap waits at needs_transcript), and counsel-approved recording conse |
| 12 | ⛔ | outside party: a staging host with Redis layer, Celery worker, Postgres, test users. Local result does not meet target (500 sockets never received; 250 sockets at 10 msg/s p95 7 s). Presence N-squared |

### 08 Proposals, contracts, milestones and workspace

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | 🟡 | WeasyPrint is not used or installed; PDFs come from a small Pillow writer; Arabic pages are raster images (text not selectable/searchable); no Arabic-capable font on host makes /pdf answer 503 |
| 6 | ✅ |  |
| 7 | 🟡 | dnd-kit is not installed; the board uses native HTML drag and drop (scripts/task-board.test.mjs asserts this on purpose) |
| 8 | ✅ |  |
| 9 | ✅ |  |
| 10 | ✅ |  |

### 09 Trust, reputation, verification and disputes

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | ✅ |  |
| 6 | ✅ |  |
| 7 | ✅ |  |
| 8 | ✅ |  |
| 9 | ✅ |  |

### 10 Freelancer Growth OS

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | ✅ |  |
| 6 | ✅ |  |
| 7 | ✅ |  |
| 8 | ✅ |  |
| 9 | 🟡 | no endpoint for a freelancer to create an invoice for an off-platform client (FreelancerInvoicesView is GET list only; only payment links can be created); invoice list has only a query-count test |
| 10 | ✅ |  |
| 11 | ✅ |  |

### 11 Client, Business and Enterprise experience

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | 🟡 | per-minute billing uses minutes typed by the user when finishing (1-480), not measured from a call (Spec 07 duration); UI text still says payment "not switched on" (gaps-11.test.mjs asserts it) althou |
| 6 | ✅ |  |
| 7 | ✅ |  |
| 8 | 🟡 | interview scheduling stores a pasted link only ("calendar slot and a link field, no video"); no call room is created (Req 3.2); compare tray has no render test |
| 9 | ✅ |  |
| 10 | ✅ |  |

### 12 Admin control center

| Task | Status | Gap |
|---|---|---|
| 1 | 🟡 | enforcement is code-complete but `STAFF_MFA_REQUIRED` still defaults to False (backend/config/settings/base.py:275, docker-compose.yml:70 default false); not turned on; a startup warning is tested ins |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | ✅ |  |
| 6 | ✅ |  |
| 7 | ✅ |  |
| 8 | ✅ |  |
| 9 | ✅ |  |

### 13 observability-performance-capacity

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | 🟡 | Missing metrics: WebSocket connections, Celery task latency per queue, DB query count per request. Burn-rate alert assumes 99.5% SLO, not read from 00_ANALYSIS/06 s5.1. Alert delivery channels left to |
| 5 | 🟡 | Shipping to CloudWatch/Loki is off by default; no collector config in repo (docs/ops/log-shipping.md only); 14-day retention not configured |
| 6 | 🟡 | No test for the backend Sentry init; Dockerfile.frontend/docker-compose do not pass VITE_GIT_SHA (frontend release falls back to git/unknown); needs DSN from owner |
| 7 | ✅ |  |
| 8 | ✅ |  |
| 9 | ✅ |  |
| 10 | 🟡 | No register scenario; no staging run; capacity doc says "not measured yet", no RPS figure. Pre-release run is not wired into deploy |

### 14 frontend-honesty-design-system

| Task | Status | Gap |
|---|---|---|
| 1 | 🟡 | Case studies kept invented figures (src/features/marketing/content.ts: "Live in 41 days, 1,240 orders", "cut first-response time by 71%") and only carry an "Example" badge, not removed. Endpoint is `/ |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | 🟡 | Only money formatting has tests; no test for the other components. Migration incomplete: ~20 files still use raw `<table>`/`<Table>`, AiRefined used in 1 file, Timeline in 2, OfflineBanner in 1, PageS |
| 5 | ✅ |  |
| 6 | 🟡 | Playwright sweep not run in this audit (needs dev server/browser; instructions forbid build); no evidence of a passing run. helper is a smoke check (wcag2a/aa tags) |
| 7 | 🟡 | docs/lighthouse-plan.md baseline: LCP 3.6-17.3 s, script ~1.5 MB per route, all routes fail budget; job is report-only. No code-splitting of editor/charts shown; no test |
| 8 | ✅ |  |
| 9 | ✅ |  |

### 15 growth-seo-analytics

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | 🟡 | Req 2.2 content missing: src/routes/hire.$skill.$city.tsx comment says "Price statistics and help-centre FAQs are not shown yet"; only provider cards |
| 5 | ✅ |  |
| 6 | ✅ |  |
| 7 | 🟡 | WhatsApp channel is a stub (lifecycle.py line 15 "BLOCKED-OWNER"): no sender, no test of it; needs a WhatsApp Business provider account/templates plus an adapter (adapter code also not written) |

## Needs from me

| What | Where it is used | What to provide |
|---|---|---|
| AWS snapshot of every volume | before any deploy | create in EC2 console |
| Elastic IP + DNS A record | site stays up after stop/start | allocate, associate, set `freelancing-platform` A record, TTL 300 |
| TLS certificate check | HTTPS | run the check in the deploy commands; renew if under 14 days |
| Merge PR 40 into `main` | going live | press Merge on GitHub (after PR 52 -> 46 -> 40) |
| Deploy key on the server `~/.ssh/freelancing_deploy` | server git checkout | read-only GitHub deploy key |
| `MFA_ENCRYPTION_KEY` | staff two-step | generate on the server (command in deploy section) |
| Payment provider and merchant account (Paymob) | spec 06, `PAYMENT_GATEWAY` | decision + sandbox keys; stays `mock` until then |
| Fees and plan prices (Q6) | spec 06 fee schedule, spec 10 Pro plan | the numbers; code uses current values 10% / 2.9% / 15% and no plan prices |
| Legal text for contract clauses, escrow wording, erasure rule | spec 08 signing (refused until approved), legal pages | counsel-approved text in Django admin |
| AI key and monthly budget | spec 05 engines (all rule-based now) | key name `AI_API_KEY` / provider choice, budget number |
| Email sending (SES) | spec 07 notifications | SES domain verify + `EMAIL_BACKEND` settings |
| LiveKit account (video calls) | spec 07 task 11 | URL + key names `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` |
| WhatsApp Cloud API | spec 07 task 8 | business account + templates |
| Staging host for load tests | spec 07 task 12, spec 13 task 10 | a second small host or approval to run on live at night |
| S3 bucket for backups | `deploy/backup.sh` | bucket name + IAM role |

## Decisions I made

| Decision | Why | Undo |
|---|---|---|
| Integration branches (PR 40, 46, 52) instead of 25 separate merges | conflicts solved once, tested together | merge spec PRs one by one instead |
| Django 5.2.20 LTS (not 6.x) | 5.1 left support; 6.x needs more changes | pin back in requirements |
| db image stays `postgres:16-alpine` for the first release | avoids collation check / REINDEX on live data | switch to `pgvector/pgvector:pg16` later (RUNBOOK) |
| Every new provider and feature flag OFF by default | nothing changes for users until you switch it on | admin console Flags screen |
| Paymob adapter as the Egypt gateway default (mock still default) | Stripe does not serve Egyptian entities | set `PAYMENT_GATEWAY` |
| Contract signing refused until clauses are approved | placeholders are not legal text | approve clauses in admin |
| Refunds and dispute money need two staff (maker/checker) | money safety | raise `DISPUTE_CHECKER_MIN_AMOUNT` |
| Payout list removed from `/freelancer/earnings` | it showed other users' payouts | none (security fix) |
| Case studies labelled "Example"; invented homepage numbers removed | no fake claims | none |
| Logged-out buyers sign in before contract/checkout/fund | money endpoints need an owner | none |
| Release 7-day rule for every new package | supply-chain safety | none |

## Deploy commands

See `docs/master-transformation/06_DEPLOY_AND_ROLLBACK.md` (full, tested offline). Summary will be copied here at the end.
