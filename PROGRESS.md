# PROGRESS: USAM Freelancing

Last update: 2026-12-15 (autonomous mode). Integration branch: `freelancing/integration-wave3` (PR 52 -> PR 46 -> PR 40 -> main). Nothing is merged to `main`; the live server still runs `698f0ce`.

## Morning summary

_Written at the end of the run._

## Overall

Last independent audit of `freelancing/integration-wave6` head `cb6c402` (2026-12-15): 170 of 184 ✅ (92%), 6 ⛔ waiting only on you, 8 🟡 in wave 8. Backend 1876 passed, 6 skipped, 1 xfailed; all 7 GitHub checks green.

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
| 6-7 | PRs 63-65, 67 merged into integration-wave6 (PR 66) | ✅ |
| 8 | OG image per entity, Lighthouse budget, axe incl. mobile | 🟡 running |
| 8 | tests for proposals panel and risk flags UI | 🟡 running |
| 8 | Pydantic schemas, realtime presence fan-out + local load run | 🟡 running |

## Checklist (spec task lines, last audit)


### 01 P0 money and access fixes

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
| 9 | ✅ |  |
| 9.1 | ✅ |  |

### 02 Platform upgrade and hygiene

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

### 03 Engine runtime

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
| 1 | ⛔ | docker-compose.yml still uses postgres:16-alpine (comment says switching to pgvector/pg16 is a planned step, deploy/RUNBOOK.md). Code side (migration, fallback) is complete; only the owner's live-db move is missing. |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | 🟡 | Model download at image build is off by default (arg false); tests use a hashing encoder / fake downloader, real model never loaded. |
| 6 | ✅ |  |
| 7 | ✅ |  |
| 8 | ✅ |  |
| 9 | ✅ |  |
| 10 | ✅ |  |
| 11 | ✅ |  |
| 12 | ⛔ | Perf test SKIPPED: needs a real PostgreSQL server at production host size. p95 < 600 ms never measured. |
| 13 | ✅ |  |

### 05 ai-gateway-and-dalel-agents

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | 🟡 | Schemas are a home-made Field-tree validator, not Pydantic (schema.py says "Upgrade to pydantic"; pydantic is in requirements/base.txt). |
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
| 13 | ⛔ | Not run: needs a Paymob test-mode account and keys, a public HTTPS staging URL and owner decisions D2/D3. Doc says "not run". |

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
| 12 | 🟡 | Target 500 sockets / 50 msg/s / p95 <300 ms NOT met: 500 sockets got 0 deliveries (run 6); presence N-squared on subscribe is documented but not fixed; no staging run (staging host missing) |

### 08 contracts-milestones-workspace

| Task | Status | Gap |
|---|---|---|
| 1 | 🟡 | UI src/features/org/proposals-panel.tsx exists but no test (frontend or e2e) touches it |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | ✅ |  |
| 6 | ✅ |  |
| 7 | ✅ |  |
| 8 | ✅ |  |
| 9 | 🟡 | Engines tested; UI flags (src/features/workspace/insight-tabs.tsx) have no test |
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

### 10 freelancer-growth-os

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
| 10 | ⛔ | Code complete and tested. Outside party: owner must set Pro monthly/annual price and turn on FREELANCER_PRO_ENABLED (no price seeded by design) |
| 11 | ✅ |  |

### 11 client-business-experience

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

### 12 admin-control-center

| Task | Status | Gap |
|---|---|---|
| 1 | ⛔ | Code complete and tested. Setting is off by default (STAFF_MFA_REQUIRED=False). Outside party: owner must set MFA_ENCRYPTION_KEY, have all staff enrol, then switch it on (docs/staff-mfa-rollout.md) |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | ✅ |  |
| 6 | ✅ |  |
| 7 | ✅ |  |
| 8 | ✅ |  |
| 9 | ✅ |  |

### 13 Observability, performance and capacity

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
| 10 | ⛔ | staging run and measured RPS not done ("None recorded"). Outside party: owner staging host with k6 installed |

### 14 Frontend honesty, design system, accessibility and RTL

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | ✅ |  |
| 6 | 🟡 | I did not re-run Playwright (needs dev server); only the author's recorded result exists. Desktop only, WCAG 2.0 A/AA tags only |
| 7 | 🟡 | Budgets not met per docs/lighthouse-plan.md: LCP ~3.1-3.2 s on / (budget 2.5 s), script ~1.1 MB raw / ~350 KB gzip per route (budget 200 KB), CLS 0.113 on /talent (budget 0.1). Gate is report-only |
| 8 | ✅ |  |
| 9 | ✅ |  |

### 15 Growth, SEO and analytics

| Task | Status | Gap |
|---|---|---|
| 1 | 🟡 | No generated OG image (satori/resvg per entity, S3 cache, per design.md): seo.py `_provider_image` says "no image service and no generated image"; only an uploaded avatar, else empty. SSR only for detail routes, not list |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | ✅ |  |
| 6 | ✅ |  |
| 7 | ✅ |  |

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
| S3 bucket for backups | `deploy/backup.sh` | bucket name + IAM role, apply `deploy/backup-lifecycle.json`, install `usam-backup.timer` |
| Payout hold length | payout destination change | `PAYOUT_DESTINATION_CHANGE_COOLDOWN_HOURS` (code default 24) |
| Sentry DSN | backend + frontend errors | `SENTRY_DSN`, `VITE_SENTRY_DSN` |
| Grafana alert channel | observability profile | email / Telegram contact |
| Referral reward amount + switch | spec 15 referrals | amount, currency, `REFERRALS_ENABLED` |
| PostHog host + key | analytics forwarder | values; off until set |
| Freelancer Pro prices + switch | spec 10 | monthly/annual price, `FREELANCER_PRO_ENABLED` |
| Staff MFA on | spec 12 | `MFA_ENCRYPTION_KEY`, enrol staff, then `STAFF_MFA_REQUIRED=true` |
| Embedding model host room | spec 04 semantic search | about 1 GB disk + 1 GB RAM, then build with `PRELOAD_EMBEDDING_MODEL=true` |
| Privacy retention job | admin, engine schedules | enable `usam-privacy-retention` when ready (it deletes data) |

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
