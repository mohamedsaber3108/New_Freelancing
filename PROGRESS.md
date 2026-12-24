# PROGRESS: USAM Freelancing

Last update: 2026-12-23. `main` = `c7858cf` (PR #75, the release PR, is merged). Whether it is deployed was not checked here: the owner runs `DEPLOY.md`, the assistant never deploys.

## Status in one place

The only list of every task is [docs/release/SPEC_STATUS_TABLE.md](docs/release/SPEC_STATUS_TABLE.md): specs 01 to 15, one line per task, with the file and test that prove it and what is still open. The totals below are written by `node scripts/status-table-totals.mjs --write` from that table. `scripts/status-table.test.mjs` fails if this file, `docs/master-transformation/STATUS.md` or the table disagree.

<!-- status-totals:begin -->
| Spec | DONE | PARTIAL | OWNER | NOT STARTED | Total lines |
|---|---|---|---|---|---|
| 01 | 27 | 0 | 0 | 0 | 27 |
| 02 | 13 | 0 | 0 | 0 | 13 |
| 03 | 12 | 0 | 0 | 0 | 12 |
| 04 | 11 | 1 | 1 | 0 | 13 |
| 05 | 19 | 0 | 0 | 0 | 19 |
| 06 | 10 | 3 | 1 | 0 | 14 |
| 07 | 10 | 1 | 1 | 0 | 12 |
| 08 | 10 | 0 | 0 | 0 | 10 |
| 09 | 9 | 0 | 0 | 0 | 9 |
| 10 | 10 | 0 | 1 | 0 | 11 |
| 11 | 10 | 0 | 0 | 0 | 10 |
| 12 | 8 | 0 | 1 | 0 | 9 |
| 13 | 8 | 0 | 2 | 0 | 10 |
| 14 | 8 | 1 | 0 | 0 | 9 |
| 15 | 7 | 0 | 0 | 0 | 7 |
| All | 172 | 6 | 7 | 0 | 185 |

Overall: DONE 172, PARTIAL 6, OWNER 7, NOT STARTED 0, total 185.
<!-- status-totals:end -->

DONE means code and a named test exist on `main`. It does not mean the feature is switched on or live. Passing is taken from CI (Backend CI run 51097056581, Frontend CI run 51097076363, E2E run 51097076362, Docker build run 51086405211; details in `docs/master-transformation/STATUS.md`).

What the table says is still open:

- OWNER lines need the owner: the MPGS test merchant (06.13), the search p95 host (04.12), the staging load run (07.12), Freelancer Pro price (10.10), staff MFA switch (12.1), Sentry DSN (13.6), k6 run (13.10). The steps are in `docs/release/OWNER_ACTIONS.md`.
- PARTIAL lines are code or test work: the bank payout file (06.7), daily MPGS reconciliation (06.9), CSP for the hosted checkout script (06.3b), a browser test of the chat UI (07.5), the real-encoder search run in the container (04.5), shared-component migration (14.4).
- Open PRs that are not on `main` and are not counted as DONE: #87 (hydration fix and e2e hydration guard), #88 (backend CI on every PR), #89 (`deploy.sh` two-pass, `ALLOWED_HOSTS`, sitemap and websocket checks).
- Payments: the default gateway in code is `mock` (`backend/config/settings/base.py:436`). MPGS (Bank of Alexandria) is built and tested, but no real MPGS call was ever made (`docs/payments-mpgs-test.md`, every row NOT RUN). Paymob is an optional adapter.

## Conversation tasks

| # | Task | Status |
|---|---|---|
| C1 | Site down 2026-12-08 | fixed live (containers started, DNS updated) |
| C2 | Elastic IP | needs you (AWS console and DNS, `DEPLOY.md` Step 0 items 3 and 4); not re-checked |
| C3 | Restart policy | done in code and a compose test (`backend/tests/test_p0_gaps.py::test_every_long_running_compose_service_restarts_unless_stopped`) |
| C4 | Master order: applicability and execution | doc `docs/master-transformation/00_SCOPE_AND_APPLICABILITY.md`; execution = the specs in the table |
| C5 | Staff MFA screen | done in code; enforcement stays off until you enrol staff (`docs/staff-mfa-rollout.md`) |
| C6 | Freelancer settings save | done in code |
| C7 | AllowAny review and security report | done in code (public views registry test) |
| C8 | Empty analytics pages | done in code |
| C9 | Deploy commands | `DEPLOY.md` and `docs/master-transformation/06_DEPLOY_AND_ROLLBACK.md` |
| C10 | USAM Kiro Pack, 15 specs | see the table; counts above |
| C11 | Everything live | PR #75 is merged into `main`. Going live is your `DEPLOY.md` run; not checked here |

## Needs from me

The steps for each line are in `docs/release/OWNER_ACTIONS.md`. Names only, never values.

| What | Where it is used | What to provide |
|---|---|---|
| AWS snapshot of every volume | before any deploy | create in the EC2 console |
| Elastic IP and DNS A record | site stays up after stop/start | allocate, associate, set the `freelancing-platform` A record, TTL 300 (`DEPLOY.md` Step 0 items 3 and 4) |
| TLS certificate | HTTPS | read live on 2026-12-16: valid until 2027-03-05; re-run the check in `DEPLOY.md` Step 1 before deploying |
| Deploy key on the server `~/.ssh/freelancing_deploy` | server git checkout | read-only GitHub deploy key |
| MPGS test merchant from Bank of Alexandria | spec 06 task 13, `PAYMENT_GATEWAY=mpgs` | `MPGS_MERCHANT_ID`, `MPGS_API_PASSWORD`, `MPGS_NOTIFICATION_SECRET`, `MPGS_GATEWAY_HOST`, `MPGS_API_VERSION=100`, plus `PAYMENT_RETURN_URL` and `PAYMENT_NOTIFICATION_URL`; stays `mock` until the test rows pass |
| Bank bulk transfer file template | spec 06 task 7 | the bank's columns and account number format; today the payout file is a generic CSV |
| Fees and plan prices (Q6) | spec 06 fee schedule, spec 10 Pro plan | the numbers; code uses 10% / 2.9% / 15% and no plan prices |
| Legal text for contract clauses, escrow wording, erasure rule | spec 08 signing (refused until approved), legal pages | counsel-approved text in Django admin |
| AI key and monthly budget | spec 05 engines (all rule-based now) | `ANTHROPIC_API_KEY` (or `AI_API_KEY` and `AI_BASE_URL`), then the engine rows in admin and the budgets on the admin Config page |
| Email sending (SES) | spec 07 notifications | SES domain verification and `EMAIL_BACKEND` settings |
| LiveKit account (video calls) | spec 07 task 11 | `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` |
| WhatsApp Cloud API | spec 07 task 8, spec 15 task 7 | business account, approved templates, `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID` |
| Staging host for load tests | spec 07 task 12, spec 13 task 10 | a second small host; never run on live |
| S3 bucket for backups | `deploy/backup.sh` | `BACKUP_S3_URI`, `BACKUP_GPG_RECIPIENT` or `BACKUP_AGE_RECIPIENT`, apply `deploy/backup-lifecycle.json`, install `usam-backup.timer` |
| Upload storage and antivirus | spec 07 task 9 | upload bucket (`FILES_BACKEND=s3`, `FILES_S3_BUCKET`), or the `clamav` compose profile (about 1.5 GB RAM per `docker-compose.yml`) with `FILES_SCANNER=apps.files.scanning.ClamScanner` |
| Observability profile | spec 13 | start the compose `observability` profile, pgbouncer (profile `pooling`) if wanted, and set alert channels |
| Search performance host | spec 04 task 12 | production-size PostgreSQL with pgvector; run `seed_search_load` and record p95 |
| KYC provider | spec 09 task 4 | provider credentials or keep the stub |
| Skill-test content | spec 09 task 5 | staff-authored questions in Django admin |
| Langfuse and log destination | specs 05 and 13 | account and key or keep tracing off; Loki and vector destination |
| Payout hold length | payout destination change | `PAYOUT_DESTINATION_CHANGE_COOLDOWN_HOURS` (code default 24) |
| Sentry DSN | backend and frontend errors | `SENTRY_DSN` for the backend. The frontend reads `VITE_SENTRY_DSN` at build time, but `Dockerfile.frontend` and `docker-compose.yml` do not pass it yet, so it needs a small code change first |
| Grafana alert channel | observability profile | email or Telegram contact |
| Cloudflare and uptime monitor | spec 13 owner checklist | `docs/ops/OWNER_CHECKLIST.md` |
| Referral reward amount and switch | spec 15 referrals | amount, currency, `REFERRALS_ENABLED` |
| PostHog host and key | analytics forwarder | `POSTHOG_HOST`, `POSTHOG_PROJECT_KEY`; off until set |
| Freelancer Pro prices and switch | spec 10 | a `FreelancerPlanPrice` row in admin, then `FREELANCER_PRO_ENABLED=true` |
| Staff MFA on | spec 12 | `MFA_ENCRYPTION_KEY`, enrol staff, then `STAFF_MFA_REQUIRED=true` |
| Semantic search on | spec 04 task 5 | see `docs/search-embeddings.md` |
| Privacy retention job | admin, engine schedules | enable `usam-privacy-retention` when ready (it deletes data) |

## Decisions I made

| Decision | Why | Undo |
|---|---|---|
| Integration branches instead of 25 separate merges; released through PR #75 | conflicts solved once, tested together | none, it is merged |
| Django 5.2.20 LTS (not 6.x) | 5.1 left support; 6.x needs more changes | pin back in requirements |
| db image uses `pgvector/pgvector:pg16` | required by spec 04 for vector search; same Postgres major | restore `postgres:16-alpine` and the pre-migration snapshot (see `deploy/RUNBOOK.md`) |
| Every new provider and feature flag OFF by default | nothing changes for users until you switch it on | admin console Flags screen |
| MPGS (Mastercard Gateway of Bank of Alexandria) is the real gateway adapter; the default stays `mock`; Paymob is an optional adapter | the bank is the chosen acquirer; no real call has been made yet | set `PAYMENT_GATEWAY` and the MPGS values (see Needs from me); production refuses to start with `mpgs` and a missing value |
| Contract signing refused until clauses are approved | placeholders are not legal text | approve clauses in admin |
| Refunds and dispute money need two staff (maker/checker) | money safety | raise `DISPUTE_CHECKER_MIN_AMOUNT` |
| Payout list removed from `/freelancer/earnings` | it showed other users' payouts | none (security fix) |
| Case studies labelled "Example"; invented homepage numbers removed | no fake claims | none |
| Logged-out buyers sign in before contract, checkout and fund | money endpoints need an owner | none |
| 7-day rule for every new package | supply-chain safety | none |

## Deploy commands

The owner-run, copy-paste sequence is in `DEPLOY.md` (source detail: `docs/master-transformation/06_DEPLOY_AND_ROLLBACK.md`). It covers: AWS snapshot and Elastic IP, database backup, git checkout and pull, `.env`, build, migrations, restart, verification, staff MFA and rollback. The owner runs every block; the assistant does not deploy.
