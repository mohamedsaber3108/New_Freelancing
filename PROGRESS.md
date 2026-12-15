# PROGRESS: USAM Freelancing

Last update: 2026-12-15 (autonomous mode). Integration branch: `freelancing/integration-wave3` (PR 52 -> PR 46 -> PR 40 -> main). Nothing is merged to `main`; the live server still runs `698f0ce`.

## Morning summary

_Written at the end of the run._

## Overall

153 of 186 spec task lines ✅ (82%) after wave 4 (2026-12-15 06:55 UTC). Integration branch now `freelancing/integration-wave4` (PR into wave3). Full backend suite 1742 passed, 6 skipped, 1 xfailed; frontend checks clean.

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
| 4 | gaps of specs 01-15 (PRs 53-57) | ✅ merged into integration-wave4 |
| 5 | npm upgrades, Sentry, Lighthouse, Uppy/LiveKit client | 🟡 running |
| 5 | backend gaps: consultation payment, digest batch, meeting.recap, logs, query counts, lifecycle email, Postgres tests in CI | 🟡 running |
| 5 | frontend gaps: SSR cache, metrics, FAQ sources, shared components, axe sweep, OG images, category pages | 🟡 running |

## Checklist (spec task lines)


### 01 p0-money-and-access-fixes

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 1.1 | ✅ |  |
| 1.2 | ✅ |  |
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
| 7 | ✅ |  |
| 7.1 | ✅ |  |
| 7.2 | ✅ |  |
| 8 | ✅ |  |
| 9 | ⛔ | - |
| 9.1 | ⛔ | BLOCKED-OWNER: apply the lifecycle rule to the bucket, install the timer with /etc/usam/backup.env, and run the weekly restore test by hand (it needs the private key, which stays off the server by des |

### 02 platform-upgrade-and-hygiene

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 1.1 | ✅ |  |
| 1.2 | ✅ |  |
| 1.3 | ✅ |  |
| 2 | 🟡 | 2.2, 2.3, 2.4, 2.5 |
| 2.1 | ✅ |  |
| 2.2 | ❌ | knip |
| 2.3 | ❌ | recharts 3 |
| 2.4 | ❌ | lucide-react 1.x |
| 2.5 | ❌ | zod 4 |
| 3 | ❌ | gen:api, api.gen.ts, CI freshness check |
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

### 04 search-and-matching-engine

| Task | Status | Gap |
|---|---|---|
| 1 | ⛔ | BLOCKED-OWNER: docker-compose.yml and .github/workflows/backend-ci.yml still use postgres:16-alpine (owner commit 80c5cec keeps it on purpose). Switching to pgvector/pgvector:pg16 needs the owner's go |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | ⛔ | BLOCKED-OWNER: the real model is not downloaded or installed. The build host had about 3 GB disk free and under 1 GB RAM free; the model is about 470 MB plus torch. The Dockerfile step was written but |
| 6 | 🟡 | The PostgreSQL statements (hybrid retrieval and facets) were never run on a real server here: test_postgres_hybrid_retrieval_end_to_end and test_postgres_facets_equal_the_python_counts are skipped on  |
| 7 | ✅ |  |
| 8 | ✅ |  |
| 9 | ✅ |  |
| 10 | ✅ |  |
| 11 | ✅ |  |
| 12 | ⛔ | BLOCKED-OWNER: p95 under 600 ms was never measured. It needs PostgreSQL on the production host size with 10,000 providers and 30,000 services; the test is skipped on SQLite |
| 13 | ✅ |  |

### 05 ai-gateway-and-dalel-agents

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | ✅ |  |
| 6 | 🟡 | meeting.recap has no engine, schema, baseline, tests or eval set (see 6.8) |
| 6.1 | ✅ |  |
| 6.2 | ✅ |  |
| 6.3 | ✅ |  |
| 6.4 | ✅ |  |
| 6.5 | 🟡 | The daily digest still sends one job per project through the gateway; it does not use the provider batch API (Anthropic submit_batch and fetch_batch exist and are tested, but nothing submits the diges |
| 6.6 | ✅ |  |
| 6.7 | ✅ |  |
| 6.8 | 🟡 | contract.draft is done. meeting.recap is still only a prompt file: the spec says "after Spec 07 video" and that video feature does not exist in this repo. Needs another spec |
| 7 | ✅ |  |
| 8 | ✅ |  |
| 9 | ✅ |  |
| 10 | ✅ |  |
| 11 | ✅ |  |

### 06 payments-escrow-egypt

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
| 10 | ✅ |  |
| 11 | ✅ |  |
| 12 | ✅ |  |
| 13 | ⛔ | Needs a Paymob sandbox account, keys, callback URL. Still "not run". |

### 07 realtime-messaging-notifications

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
| 10 | ✅ |  |
| 11 | ✅ |  |
| 12 | ✅ |  |

### 08 contracts-milestones-workspace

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
| 10 | ✅ |  |

### 09 trust-reputation-disputes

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
| 9 | ✅ |  |
| 10 | ✅ |  |
| 11 | ✅ |  |
| 9 | ✅ |  |

### 11 Client, Business and Enterprise experience

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | 🟡 | Paying upfront is not built: nothing calls `confirm_paid`, so a booking stays "waiting for payment" and cannot be completed. The page says so. Needs a finance settle path for consultations (and, for l |
| 6 | ✅ |  |
| 7 | ✅ |  |
| 8 | ✅ |  |
| 9 | ✅ |  |
| 10 | ✅ |  |
| 1 | ✅ |  |

### 12 Admin control center

| Task | Status | Gap |
|---|---|---|
| 1 | ⛔ | `STAFF_MFA_REQUIRED` still defaults to off, on purpose: turning it on before every staff user has enrolled locks them out. BLOCKED-OWNER: set STAFF_MFA_REQUIRED=true and MFA_ENCRYPTION_KEY once the pa |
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
| 4 | ✅ |  |
| 5 | 🟡 | user-id hash, route, latency fields; log shipping |
| 6 | 🟡 | Frontend Sentry needs @sentry/react (npm): left to the npm agent. No test of the sentry init (needs the sentry package at import time). |
| 7 | ✅ |  |
| 8 | 🟡 | SSR cache headers |
| 9 | 🟡 | sweep of all list endpoints |
| 10 | ⛔ | k6 is not installed here, so no script was run. No staging run, no measured RPS. Needs staging and seeded ids (BLOCKED-OWNER). |

### 14 frontend-honesty-design-system

| Task | Status | Gap |
|---|---|---|
| 1 | 🟡 | No frontend consumer of homepage-metrics (claims were removed instead) |
| 2 | ✅ |  |
| 3 | 🟡 | Other answers still not checked against backend policy text |
| 4 | 🟡 | About 30 call sites that build plain strings (labels, template text) still call money() (now locale-aware). Shared PageSkeleton, OfflineBanner, StatusPill, Timeline not built; StatusPill/DataTable dup |
| 5 | ✅ |  |
| 6 | 🟡 | Playwright was not run (no browser here): axe results unverified. |
| 7 | ❌ | Lighthouse CI needs npm packages: left to the npm agent. |
| 8 | 🟡 | No Sentry capture (needs npm package); stale times per resource not changed. |
| 9 | ✅ |  |

### 15 growth-seo-analytics

| Task | Status | Gap |
|---|---|---|
| 1 | 🟡 | og:image per entity (meta() already sets a default image) |
| 2 | 🟡 | AggregateRating still not emitted (no verified reviews exist); no FAQ on other pages, because no other page shows real Q&A |
| 3 | ✅ |  |
| 4 | 🟡 | service category x industry pages |
| 5 | ✅ |  |
| 6 | ✅ |  |
| 7 | 🟡 | WhatsApp, unsubscribe link, email sender (depends on spec 07) |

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
