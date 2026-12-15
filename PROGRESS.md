# PROGRESS: USAM Freelancing

Last update: 2026-12-15 (autonomous mode). Integration branch: `freelancing/integration-wave3` (PR 52 -> PR 46 -> PR 40 -> main). Nothing is merged to `main`; the live server still runs `698f0ce`.

## Morning summary

_Written at the end of the run._

## Overall

101 of 184 spec task lines ✅ (55%). Rule for ✅: code exists, a test covers it, the test passes. Independent audit: `docs/master-transformation/STATUS.md`.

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
| 4 | close every 🟡/❌ line of specs 01-15 (5 agents) | 🟡 running |
| 5 | npm upgrades: knip, recharts 3, lucide 1, zod 4, OpenAPI types, Lighthouse CI, Uppy client | ❌ after wave 4 |

## Checklist (spec task lines)


### 01 p0-money-and-access-fixes

| Task | Status | Gap |
|---|---|---|
| 1 | 🟡 | see 1.1, 1.2 |
| 1.1 | 🟡 | no PR / Local CI run is verifiable from the checkout; merged into an integration branch, not main |
| 1.2 | 🟡 | no PRs/CI verifiable; restart policy and docs branch have no test (docs branch merged) |
| 2 | 🟡 |  |
| 2.1 | 🟡 | no dedicated unit tests for authz.py (no test imports it directly); visible_projects only tested indirectly |
| 2.2 | ✅ |  |
| 3 | ✅ |  |
| 3.1 | ✅ |  |
| 3.2 | ✅ |  |
| 4 | 🟡 |  |
| 4.1 | 🟡 | no genuinely concurrent accept test (no threads, no transaction=True in that file); only engine-called-twice sequential |
| 4.2 | ✅ |  |
| 4.3 | ✅ |  |
| 5 | ✅ |  |
| 5.1 | ✅ |  |
| 5.2 | ✅ |  |
| 5.3 | ✅ |  |
| 6 | 🟡 |  |
| 6.1 | ✅ |  |
| 6.2 | 🟡 | not a Celery task on `critical`: apps/finance/webhooks.py header says processed inline ("shortcut") |
| 6.3 | ✅ |  |
| 7 | ✅ |  |
| 7.1 | ✅ |  |
| 7.2 | ✅ |  |
| 8 | 🟡 | no test for it |
| 9 | ✅ |  |
| 9.1 | ✅ |  |

### 02 platform-upgrade-and-hygiene

| Task | Status | Gap |
|---|---|---|
| 1 | 🟡 |  |
| 1.1 | 🟡 | no test asserts the version; full suite not run by this audit (rule: targeted only); no -W error::DeprecationWarning evidence |
| 1.2 | 🟡 | auth/admin tests not run here for this task; no proof of "full suite green per package" |
| 1.3 | 🟡 | not in .github/workflows (no `--deploy` step in backend-ci.yml); no test; not run |
| 2 | 🟡 |  |
| 2.1 | 🟡 | no build/test run (frontend read-only audit) |
| 2.2 | ❌ | everything |
| 2.3 | ❌ | upgrade to 3.x |
| 2.4 | ❌ | upgrade to 1.x |
| 2.5 | ❌ | upgrade to 4.x |
| 3 | ❌ | script, generated file, CI freshness check |
| 4 | 🟡 | src/components/marketing/footer.tsx lines ~88-96 still render Twitter/LinkedIn/GitHub links with href="#"; root still has other .md reports (COOKIE_TRACKING_TECHNOLOGY_REGISTER.md, |
| 5 | 🟡 | no test asserts `sha` in /health/ (test_health.py has no sha assertion); base images pinned by tag, not digest |

### 03 engine-runtime

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | 🟡 | no test asserts routes/acks_late/prefetch/compose; `config/celery.py` itself has no routes (set in settings); only test_register_rejects_bad_queue_and_money_off_critical (money eng |
| 3 | ✅ |  |
| 4 | 🟡 | test checks only 2 rows; "progress monitor hourly" seeded as risk_scan every 3h (hour */3); reconciliation seeded 02:30 not 04:00; retention seeded disabled; unfold admin visibilit |
| 5 | ✅ |  |
| 5.1 | ✅ |  |
| 5.2 | ✅ |  |
| 5.3 | ✅ |  |
| 5.4 | ✅ |  |
| 6 | 🟡 | outbox publisher (usam.core.publish_outbox) is a plain task, not a registered engine; only one ported task is tested; finance/core scheduled tasks (auto_release_scan, reconcile_dai |
| 7 | 🟡 | screen has no test; no 15s polling found in engines-page.tsx (no refetchInterval) |
| 8 | ✅ |  |

### 04 search-and-matching-engine

| Task | Status | Gap |
|---|---|---|
| 1 | 🟡 | Postgres image NOT switched: docker-compose.yml and .github/workflows/backend-ci.yml still use postgres:16-alpine (commit 80c5cec keeps it deliberately). Migration tests run on SQL |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | 🟡 | No model download at image build (Dockerfile has none; docs/search-embeddings.md only plans it). embeddings.health() exists but nothing calls it (not wired to any health endpoint). |
| 6 | 🟡 | The real PostgreSQL end-to-end test is SKIPPED (needs PG). Facet counts are still computed in Python from items (apps/discovery/search.py::_facets), not SQL GROUP BY, and there is  |
| 7 | ✅ |  |
| 8 | ✅ |  |
| 9 | ✅ |  |
| 10 | ✅ |  |
| 11 | 🟡 | Code exists and is wired; no frontend unit or e2e test covers it (e2e/ has none for these) |
| 12 | 🟡 | The p95 < 600 ms test (test_postgres_first_page_p95_under_600ms_with_10k_providers_and_30k_services) is SKIPPED: needs PostgreSQL on prod host size. Target never measured |
| 13 | ✅ |  |

### 05 ai-gateway-and-dalel-agents

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | ✅ |  |
| 6 | 🟡 | Parent of 6.1-6.8; every engine's eval set is <50 cases; meeting.recap has no engine |
| 6.1 | 🟡 | Eval sets 32 and 21, spec needs >=50 each |
| 6.2 | 🟡 | Eval sets 22 and 20 (<50) |
| 6.3 | 🟡 | Eval set 21 (<50) |
| 6.4 | 🟡 | Eval set 22 (<50) |
| 6.5 | 🟡 | Eval set 20 (<50); batch API use for the digest not shown by a test |
| 6.6 | 🟡 | Eval set 32 (<50) |
| 6.7 | 🟡 | Eval set 20 (<50) |
| 6.8 | 🟡 | contract.draft eval 20 (<50). meeting.recap: only a prompt file, no engine, schema, baseline, tests or eval set (comment in dalel/contract.py says it waits for spec 07) |
| 7 | ✅ |  |
| 8 | 🟡 | Only proves that enabling the flag without the package does not break calls. No test that a Langfuse trace is sent or that PII is kept out of it |
| 9 | 🟡 | No frontend test covers it |
| 10 | ✅ |  |
| 11 | ✅ |  |

### 06 payments-escrow-egypt

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | 🟡 | Gateway is chosen by settings PAYMENT_GATEWAY (gateways.get_gateway); PaymentProviderConfig model is only registered in admin and never read by code. HMAC fixtures are hand-built,  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | ✅ |  |
| 6 | ✅ |  |
| 7 | ✅ |  |
| 8 | ✅ |  |
| 9 | ✅ |  |
| 10 | 🟡 | No PDF generated: invoices are printable HTML (no PDF library installed, stated in invoices.py). Statements are CSV only, no PDF |
| 11 | ✅ |  |
| 12 | 🟡 | Pieces exist; no frontend test covers checkout, return page, timer actions or balances; "real balances" not verified against the API by a test |
| 13 | 🟡 | The doc itself says "Status: not run". No Paymob account was available; the sandbox end-to-end was never executed |

### 07 realtime-messaging-notifications

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | 🟡 | Frontend code read only; the node test was not run (brief: frontend by reading). No passing run observed. |
| 5 | 🟡 | No virtualised list (no virtual/windowing code in messaging.tsx, no library in package.json). No frontend test of the chat UI. |
| 6 | ✅ |  |
| 7 | ✅ |  |
| 8 | 🟡 | `send` is a stub: it never calls the Cloud API even when the flag is on ("not implemented yet"). |
| 9 | ✅ |  |
| 10 | 🟡 | Uppy not integrated (no @uppy packages). Not wired into deliverables or portfolio UI (only the message composer). |
| 11 | ❌ | No CallRoom model, token endpoint, call UI, recording or recap hook. |
| 12 | 🟡 | The 500-socket / 50 msg/s staging run was not done; no results recorded. Only a 20-socket local smoke run is quoted. |

### 08 contracts-milestones-workspace

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | ✅ |  |
| 5 | 🟡 | No PDF: WeasyPrint not installed, `pdf` is null, no stored immutable PDF file, hash is over content not over a PDF. |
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
| 1 Merge analytics + settings-save | ✅ |  |
| 2 Profile completeness engine + dashboard card | ✅ |  |
| 3 Portfolio importers + SSRF protection | ✅ |  |
| 4 Index open requests; feed endpoint + UI | ✅ |  |
| 5 Saved searches + alerts engine | ✅ |  |
| 6 Monthly proposal quota + entitlement checks | ✅ |  |
| 7 Proposal assistant UI using proposal.draft | 🟡 | No test exercises the UI or its save-as-draft flow; no frontend tests exist for it |
| 8 Pricing stats engine + UI with sample size | ✅ |  |
| 9 CRM, invoices/payment links, earnings exports, capacity on real APIs | ✅ |  |
| 10 Freelancer Pro plan + boosts labelled "Promoted" | 🟡 | Pro off by default (FREELANCER_PRO_ENABLED=False), no price seeded (test_no_price_rows_are_seeded), no checkout wiring seen; "custom_profile_url" is only an entitlement name, no fe |
| 11 Junior Launchpad + exploration share flag + metrics | 🟡 | Exploration share default 0.0 (off); mentor/peer review of first proposal not built (state returns mentor: None) |

### 11 Client, Business and Enterprise experience

| Task | Status | Gap |
|---|---|---|
| 1 Real intake from home hero + anonymous claim on register | ✅ |  |
| 2 Route selection UI with price bands | ✅ |  |
| 3 Quick Services filter + delivery-time badges | ✅ |  |
| 4 Solution price-band estimates engine + UI | 🟡 | No UI: nothing in src calls buying/estimate-requests |
| 5 Consultation booking + metering + recap | 🟡 | Existing UI src/routes/consultation.tsx calls /consultations/bookings; no UI for slots, metering or recap seen |
| 6 Squad Builder + team contract | 🟡 | Test says team request is saved "without contract": no team contract/single invoice split; no UI |
| 7 Contests (design only) | ✅ |  |
| 8 Compare tray v2, interview scheduling, rehire/retainer shortcuts | 🟡 | No interview scheduling/call room (only engagement/interview question kit); no rehire/retainer shortcut; no test |
| 9 Approval policies, budgets, private pool, spend analytics, consolidated invoice | ✅ |  |
| 10 Enterprise pages to honest "on request" | 🟡 | No test exercises the pages |

### 12 Admin control center

| Task | Status | Gap |
|---|---|---|
| 1 Enforce staff MFA; @sensitive; audit before/after | 🟡 | STAFF_MFA_REQUIRED defaults False (settings/base.py:257, docker-compose default false); enforcement exists but is not on |
| 2 Moderation queue | 🟡 | Services only; profiles, reviews, flagged messages absent; no reason templates seen |
| 3 Finance console + maker/checker | ✅ |  |
| 4 Users detail with risk and actions | ✅ |  |
| 5 Feature flags UI (waffle) | ✅ |  |
| 6 Config screen with validation and audit | ✅ |  |
| 7 Audit viewer + export | ✅ |  |
| 8 Help centre CMS + homepage metrics from real data | ✅ |  |
| 9 Support inbox with SLA | ✅ |  |

### 13 observability-performance-capacity

| Task | Status | Gap |
|---|---|---|
| 1 | ✅ |  |
| 2 | ✅ |  |
| 3 | ✅ |  |
| 4 | 🟡 | No django-prometheus, no /metrics, no exporters, no dashboards, no alert rules in code or compose |
| 5 | 🟡 | No user-id hash, route or latency fields; no shipping to CloudWatch/Loki; no 14-day retention |
| 6 | 🟡 | No `release=` (git SHA) set; no frontend Sentry (no @sentry in package.json/src); no test |
| 7 | 🟡 | No pgbouncer service, no Postgres tuning, no pg_stat_statements, no weekly report; no test |
| 8 | 🟡 | No SSR cache headers (deploy/nginx.conf has no Cache-Control/expires rules for HTML or assets); Cloudflare cache rules only in owner checklist |
| 9 | 🟡 | Only 6 list endpoints covered; no sweep over all list endpoints |
| 10 | 🟡 | Scenarios for search, register/login, proposal send, fund, chat missing; no staging run; no capacity doc (docs/perf absent) |

### 14 frontend-honesty-design-system

| Task | Status | Gap |
|---|---|---|
| 1 | 🟡 | No numeric claims left on homepage, but no test covers the relabel/removal; no frontend code calls homepage-metrics (src has no consumer) |
| 2 | 🟡 | Nothing tests that nav actually hides mock routes (visibility.ts has no test); mock-build-guard.test.mjs (4 passed) covers build guard only |
| 3 | 🟡 | Answers are generic, no fee numbers by design; no test; not verified against backend fee/refund policy text |
| 4 | 🟡 | No shared PageSkeleton, OfflineBanner, StatusPill, Timeline (StatusPill and DataTable duplicated in src/features/freelancer/kit.tsx and src/features/org/kit.tsx); no breakdown tool |
| 5 | ✅ |  |
| 6 | 🟡 | Only 3 public pages, not every public and OS route; Playwright not run by me (read-only code check) so pass status unverified |
| 7 | 🟡 | No @lhci/cli, no lighthouserc, no CI job, no budgets, no React.lazy of heavy components (grep finds none) |
| 8 | 🟡 | Error boundary reports to reportLovableError, no Sentry capture (no Sentry in repo); stale times per resource type only partly (9 staleTime usages); optimistic updates for chat, ta |
| 9 | ✅ |  |

### 15 growth-seo-analytics

| Task | Status | Gap |
|---|---|---|
| 1 | 🟡 | No Open Graph image (no og:image in catalog-head.ts or seo.py); SSR rendering is by loader, not tested end to end; scripts/seo.test.mjs covers JSON-LD and robots only, not catalogH |
| 2 | 🟡 | No FAQPage builder; AggregateRating deliberately never emitted (test "no review or rating markup is ever produced"), so verified-review rating is not built |
| 3 | ✅ |  |
| 4 | 🟡 | Only skill x city; no service category x industry pages; page shows provider cards only, price stats and help-centre FAQs not shown (per docs/growth-seo.md and a code comment) |
| 5 | ✅ |  |
| 6 | 🟡 | "Contract signed" event not tracked (documented); no frontend PostHog / consent-gated browser SDK (backend forwarder only); growth-page.tsx not exercised by any frontend test |
| 7 | 🟡 | No WhatsApp channel; email messages only stay `queued` (no sender wired, depends on spec 07); no unsubscribe link/endpoint (unsubscribe = withdraw opt-in elsewhere); all rules seed |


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
