# Freelancing: what remains (2026-12-05)

Code main is `db9c009` (origin/main `693312f` adds only these docs). Live sha is unknown. Public facts 2026-12-05: `/health/` gave 200 at 14:06 UTC (chat-3); TLS certificate expires 2026-12-17 (chat-3). Nothing here is built by this closeout. Size: S < 1h, M, L.

## 1. Deploy and verify (P1)

| Item | Kind | Priority | Size | What it needs |
|---|---|---|---|---|
| P1-1 Read the server revision (what sha is live) | not deployed | P1 | S | Owner runs the commands in VERIFY_COMMANDS.md section 2 and sends the output. Until then Deployed is ❓ for every row. |
| P1-2 TLS certificate expires 2026-12-17 | blocked | P1 | S | Owner checks the cert for `freelancing-platform.usamif.com` and its renewal (VERIFY_COMMANDS.md section 3). Source: QUESTIONS.md:34, audit item 12. |
| P1-3 Decide the deploy path: running build vs `DEPLOY_NOW_db9c009` | owner decision | P1 | S | The sheet was written as a first deploy and stops an old stack in `/home/ubuntu/usam`. A build is already live. Check it against the running build first (P1-1). |
| P1-4 Restore proof: `deploy/restore-test.sh` | not deployed | P1 | M | Not in the sheet. Never run on a real database. |
| P1-5 Domain, DNS and TLS checks in the sheet | not built | P1 | S | The sheet has no domain. Its health check is only `127.0.0.1`. Add the public checks (VERIFY_COMMANDS.md section 3). |
| P1-6 Disk snapshot of every volume before any deploy | owner decision | P1 | S | Media volume exists only in the snapshot. |
| P1-7 Owner prerequisites by name (16, audit section 3) | blocked | P1 | M | Names: `MFA_ENCRYPTION_KEY`, `SECRET_KEY`, `POSTGRES_PASSWORD`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `NUM_PROXIES`, `STAFF_MFA_REQUIRED=false`, deploy key `~/.ssh/freelancing_deploy`, old-state backup, EBS snapshots, DNS, TLS, volume `usam_pgdata`, mail settings, `PAYMENT_GATEWAY` and Stripe names empty, `AI_API_KEY` decision. |
| P1-8 Merged PRs 1 to 13 are not proven live | not deployed | P1 | M | After P1-1: `git merge-base --is-ancestor <merge sha> <live sha>` for each merge in CHECKLIST.md. Then run the live checks. |
| P1-9 Six migrations (accounts 0003, 0004; engagement 0002; marketplace 0002; platform_shared 0003, 0004) | not deployed | P1 | S | `showmigrations` on the server (VERIFY_COMMANDS.md section 2). Message copy count before and after. |

## 2. Not merged: 7 branches (kept, not deleted)

| Item | Kind | Priority | Size | What it needs |
|---|---|---|---|---|
| `freelancing/fix-legal-perm-wildcard` (`4eb6001`) | not merged | P1 | S | Security fix: closes a CanModerate gap. Needs a PR, review, green local CI. |
| `freelancing/fix-back-navigation` (`9db224c`) | not merged | P2 | S | PR and review. Back button cause was never reproduced in a browser. |
| `freelancing/feat-staffapi` (`d3aceda`) | not merged | P2 | M | Base of the admin stack. Merge first, in order. |
| `freelancing/feat-admin-shell` (`2b3a3a3`) | not merged | P2 | M | Needs feat-staffapi. Superseded by feat-admin-users as a merge unit. |
| `freelancing/feat-admin-overview` (`69a27ea`) | not merged | P2 | M | Needs the shell. Superseded by feat-admin-users as a merge unit. |
| `freelancing/feat-admin-users` (`7e63bfe`) | not merged | P2 | L | Holds all 7 admin commits. Merge it, or the 4 branches one by one, not both. Needs rebase check against main and a local CI run. |
| `freelancing/feat-ui01-motion-fonts` (`114fc8e`) | not merged | P3 | M | Part 1 only. The rest of FUX-02 is open. |

Whether PRs 14 to 20 are still open on GitHub was not read (no network).

## 3. Not built (matrix rows "not started", 101 in all)

| Item | Kind | Priority | Size | What it needs |
|---|---|---|---|---|
| Admin: roles screen, audit viewer, sensitive-action guard, MFA enrol screen (ADM-02..05) | not built | P2 | L | Staff API from the admin stack first. |
| Admin: moderation queues, dispute desk (ADM-08, 09) | not built | P2 | L | |
| Admin: feature registry, CMS, finance console (read-only), inbox, health centre, analytics, settings, privacy requests, reports, win-back drafts | not built | P3 | L | |
| Staff MFA enrolment screen (backend only today) | not built | P2 | M | Needed before `STAFF_MFA_REQUIRED=true`. |
| Proposals: accept or decline, UI (NEW-02, 03) | not built | P2 | M | |
| Contracts, workspace, disputes, reviews, earnings, availability (NEW-11, 13..15, 21, 22) | not built | P3 | L | |
| Full-text search index (NEW-08) | not built | P3 | M | |
| Shared components (SHC-01, 03, 05, 07..10, 13, 17, 18) | not built | P3 | L | |
| Frontend polish: landing, motion, colours, tour, RTL sweep, SEO, honest empty states (FUX-02..06, 08, 11, 13..18, 21..23) | not built | P2 | L | Remove fake claims (FUX-11) first. |
| AI upgrades (AI-03, 04, 06..18, 27, 28) | not built | P3 | L | LLM stays off. |
| Security (SEC-05..09, 11, 17, 18, 21): backups off-host, AllowAny review, git sha in health, alerts | not built | P2 | L | SEC-09 helps P1-1: it puts the sha in the health endpoint. |
| Testing: Playwright and axe never run, route matrix, permission tests (TST-03..07, 11..13, 15) | not built | P2 | L | One or two pages at a time (memory). |
| Follow-ups: moderation owner notification, recovery codes (Q-MFA02) | not built | P3 | M | |

## 4. Owner decisions (blocked)

| Item | Kind | Priority | Size | What it needs |
|---|---|---|---|---|
| Real payments, payouts, fees, plans, coupons (NEW-16..18, ADM-15, 17, SEC-15, TST-08) | owner decision | P2 | L | Provider, legal entity, credentials. `PAYMENT_GATEWAY` stays `mock`. |
| Legal: publish policies, "escrow" wording, erasure keeps email (SEC-13, SEC-14) | owner decision | P2 | M | Counsel. |
| GitHub Actions runner outage (TST-02) | owner decision | P2 | S | Private-repo minutes or spending limit. Local CI is the gate meanwhile. |
| SSO, skill graph, cross-product flows (SHC-12, 14, 16, NEW-25, AI-24) | owner decision | P3 | L | Cognito vs Keycloak, repo ownership (SEC-16). |
| KYC, ads, WhatsApp or SMS, lead pipeline (NEW-19, 20, SHC-11, ADM-24) | owner decision | P3 | M | Paid provider or licence choice. |
| Seeded real supply (NEW-10) | owner decision | P3 | L | Ops work and pricing choice. |
| Own AI models, LLM structured brief, AI key (AI-05, 22, 29) | owner decision | P3 | L | Spend and key. |
| Error tracking, watchdog host, private admin ingress, staging (SEC-10, 12, 20, TST-09) | owner decision | P3 | M | Cost, host, accounts. |
| Repo ownership and AWS ownership (SEC-16) | owner decision | P2 | S | Account action. |

## Counts

| Group | Items |
|---|---|
| P1 deploy and verify | 9 |
| Not merged (branches) | 7 |
| Not built (groups) | 13 |
| Owner decisions (groups) | 9 |
| Total items listed | 38 |

## Frozen work in flight (owner freeze)

Read from GitHub (read-only) while writing this: no open pull requests, and no unmerged branch with work. Every `freelancing/*` branch is merged through PRs 1 to 23. `feat/usam-agents-p0` is behind main with 0 commits ahead (superseded by PR 1). Section 2 above is out of date: the 7 branches listed there were merged as PRs 14 to 20.

- PR 20 parallel race tests (`feat-admin-users`, merged): they skip on SQLite CI. Left: run them once on PostgreSQL.
- Staff MFA enrolment screen: the back end is built, enforcement is off (`STAFF_MFA_REQUIRED` false). Left: build the enrolment screen, then turn enforcement on.
- Built, not yet enabled: payments (Stripe gateway, `PAYMENT_GATEWAY` stays mock) and the language-model provider (`AI_PROVIDER` stays deterministic). Left: owner decision and keys.
- `freelancing/fix-kombu-pin` (PR 23): merged, kombu pinned to 5.6.2. Done, nothing left.
- `docs/technical-report` (PR 24, merged) and `docs/technical-report-v2` (this branch, unpushed): the report v2 awaits chat-3 to publish.
