# Freelancing closeout checklist

| Field | Value |
|---|---|
| Date | 2026-12-05 |
| Main sha | `db9c0096deb3887776d2b449f73bda8de15d8625` (merge of PR 13, last code change). `origin/main` is now `693312f55bbabd8a0021f5cea0b498de02f4be1e` (merge of PR 21, docs/closeout only, 3 files, checked with `git diff --stat db9c009 origin/main`). |
| Live sha | UNKNOWN. A build is running, but nobody has read its revision. |
| Live evidence | chat-3 public check, 2026-12-05 14:06 UTC: `https://freelancing-platform.usamif.com/health/` gave 200 `{"status":"ready","checks":{"database":"ok"}}`. On 2026-12-04 the home page title was "USAM -- tell us what you need to get done". |
| Not live evidence | The sheet `DEPLOY_NOW_db9c009` was written as a first deploy. No one has said it was run. The repo docs claim an old live sha `0492079f9714d48f7c5957b04b3e88d5fef2c2ea`. It is unverified. It is an ancestor of main (checked with `merge-base --is-ancestor`, exit 0), so it proves nothing about what runs. |

Rule used: Deployed is ❓ for everything until the owner reads the server revision (see REMAINING P1-1). Verified live is ✅ only where chat-3 or the owner ran a check.

"(PRS)" = the repo file `.usam-ops/plan/PRS.md` (git-excluded). The status-folder `PRS.md` is a stale stub.

"[7d]" = requested in the last week. The matrix (order 016) was written 2026-11-28, so all matrix rows are [7d] unless noted. PRs 1 to 13 were merged by 2026-11-27 and their request dates are not in the files I read.

Sources: `git log --first-parent origin/main`, `git branch -r --no-merged origin/main`, status folder `REQUIREMENTS_MATRIX*.md` and `DEPLOY_AUDIT_2026-12-04.md`.

## Features

| Feature | Requested | Built | Merged to main | Deployed | Verified live | Notes |
|---|---|---|---|---|---|---|
| PR 1 Dalel agents P0, Arabic brief extraction, proposal draft (AI-01, AI-02) | ✅ | ✅ | ✅ | ❓ | ❓ | Merge `60658d4`. pytest 340 (PRS). Live sha unknown. |
| PR 2 CI and secret scan | ✅ | ✅ | ✅ | ❓ | ❓ | Merge `d4587b0`. Compose needs `POSTGRES_PASSWORD` and `SECRET_KEY`. GitHub Actions runner outage since 2026-11-27 (TST-02). |
| PR 3 Ledger rows read-only | ✅ | ✅ | ✅ | ❓ | ❓ | Merge `cfb933d`. No Local CI file. |
| PR 4 Deploy, rollback and restore scripts | ✅ | ✅ | ✅ | ❓ | ❓ | Merge `f04208e`. `test-deploy.sh` 66 PASS. Never run on a real host. |
| PR 5 Auth hardening: lockout, step-up, throttles | ✅ | ✅ | ✅ | ❓ | ❓ | Merge `bd62247`. Needs `NUM_PROXIES=1`. |
| PR 6 No mock data in a production build | ✅ | ✅ | ✅ | ❓ | ❓ | Merge `cea2806`. Build needs `VITE_USE_REAL_API=true`. |
| PR 7 Messages table (migrations 0003, 0004) | ✅ | ✅ | ✅ | ❓ | ❓ | Merge `a1e93a9`. Copies all chat messages. Check count before and after. |
| PR 8 Moderation queues, service approval | ✅ | ✅ | ✅ | ❓ | ❓ | Merge `bc33a62`. New services stay hidden until staff approve. |
| PR 9 RTL and accessibility, slice 1 | ✅ | ✅ | ✅ | ❓ | ❓ | Merge `4338520`. Not checked in a browser (PRS). |
| PR 10 Wallet and refund rows read-only | ✅ | ✅ | ✅ | ❓ | ❓ | Merge `533a51f`. |
| PR 11 Arabic-aware search | ✅ | ✅ | ✅ | ❓ | ❓ | Merge `c8ba6c6`. Filters in Python, no index yet. |
| PR 12 Staff MFA, backend only (migrations accounts 0003, 0004) | ✅ | ✅ | ✅ | ❓ | ❓ | Merge `ae42c3f`. `MFA_ENCRYPTION_KEY` mandatory. `STAFF_MFA_REQUIRED` must stay false. No enrol screen. |
| PR 13 Proposals slice 1: draft, send, withdraw (migration engagement 0002) | ✅ | ✅ | ✅ | ❓ | ❓ | Merge `db9c009`. pytest 455 passed, 1 xfailed on PR head `87e73dd`, not on the merge commit. |
| Arabic/English base, logo animation (SHC-06, no PR) | ✅ | ✅ | ✅ | ❓ | ❓ | Commits `7b4b05a`, `e11d6ec` are ancestors of main (exit 0). |
| Public site and health endpoint | ✅ | ✅ | ✅ | ❓ | ✅ | `/health/` 200 and database ok at 2026-12-05 14:06 UTC (chat-3). Says nothing about the sha. Home page title seen 2026-12-04. |
| [7d] Staff read-only API, FRL-ADM-01 (FIX23) | ✅ | ✅ | ❌ | ❌ | ❌ | Branch `freelancing/feat-staffapi`, `d3aceda`. Not merged. |
| [7d] Admin console shell, FRL-ADM-02 (ADM-01, ADM-29) | ✅ | ✅ | ❌ | ❌ | ❌ | Branch `freelancing/feat-admin-shell`, `2b3a3a3`. Stacked on staffapi. |
| [7d] Admin overview KPIs, FRL-ADM-03 (ADM-11) | ✅ | ✅ | ❌ | ❌ | ❌ | Branch `freelancing/feat-admin-overview`, `69a27ea`. Stacked. |
| [7d] Admin users and verification queue, FRL-ADM-04 (ADM-12) | ✅ | ✅ | ❌ | ❌ | ❌ | Branch `freelancing/feat-admin-users`, `7e63bfe`. Top of the stack, holds all 7 admin commits. |
| [7d] Motion tokens and self-hosted fonts, UI-01 part 1 (FUX-02, FUX-04, part) | ✅ | ❓ | ❌ | ❌ | ❌ | Branch `freelancing/feat-ui01-motion-fonts`, `114fc8e`. "Part 1" only: the rest of FUX-02 is not built. |
| [7d] Browser Back fix (FUX-01) | ✅ | ✅ | ❌ | ❌ | ❌ | Branch `freelancing/fix-back-navigation`, `9db224c`. Cause was not reproduced in a browser. |
| [7d] Legal permission wildcard fix (HasPlatformPermission) | ✅ | ✅ | ❌ | ❌ | ❌ | Branch `freelancing/fix-legal-perm-wildcard`, `4eb6001` (2 commits ahead of main). |
| [7d] Admin: roles screen, audit viewer, sensitive-action guard, MFA enrol screen (ADM-02..05) | ✅ | ❌ | ❌ | ❌ | ❌ | Matrix "not started". |
| [7d] Admin: other moderation queues, dispute desk (ADM-08, ADM-09) | ✅ | ❌ | ❌ | ❌ | ❌ | Matrix "not started". |
| [7d] Admin: feature registry, CMS, finance console, inbox, health centre, analytics, settings, privacy requests, reports, win-back drafts (ADM-10, 14, 16, 18..21, 23, 25, 28) | ✅ | ❌ | ❌ | ❌ | ❌ | Matrix "not started". |
| [7d] Shared components: tokens, table, tabs, toast, state components, data table, charts, notification inbox, event schema, consent map, PR template (SHC-01, 03, 05, 07..10, 13, 17, 18) | ✅ | ❌ | ❌ | ❌ | ❌ | Matrix "not started". |
| [7d] Frontend: landing redesign, motion pack, brand colours, celebration, guided tour (FUX-03, 05, 06, 08) | ✅ | ❌ | ❌ | ❌ | ❌ | Matrix "not started". |
| [7d] Frontend: remove fake claims, RTL sweep, Arabic meta, honest empty states, footer links, duplicate routes, currency, design references, admin themes, SEO (FUX-11, 13..18, 21..23) | ✅ | ❌ | ❌ | ❌ | ❌ | Matrix "not started". |
| [7d] Proposals: client accept or decline, proposal UI (NEW-02, NEW-03) | ✅ | ❌ | ❌ | ❌ | ❌ | Follow-up of PR 13. |
| [7d] New features: route gaps, inbox queue, full-text search, slot search, contracts, workspace, dispute screens, reviews, earnings, availability, hand-off, report page, invoices, SEO pages, comparison card, fee summary (NEW-04, 06, 08, 09, 11, 13..15, 21, 22, 24, 26, 27, 29..32) | ✅ | ❌ | ❌ | ❌ | ❌ | Matrix "not started". |
| [7d] AI upgrades: golden set, explained fit, AI settings, operator, autonomy gate, PII redaction, usage log, server chats, pricer, scope writer, team composer, delivery monitor, quality gate, freelancer agent, evidence organiser, consented fit (AI-03, 04, 06..18, 27, 28) | ✅ | ❌ | ❌ | ❌ | ❌ | Matrix "not started". LLM stays off. |
| [7d] Security: backup schedule, AllowAny review, admin session limits, MFA on all entrances, git sha in health, alerts, AI input defences, data-flow doc, disclosure page (SEC-05..09, 11, 17, 18, 21) | ✅ | ❌ | ❌ | ❌ | ❌ | Matrix "not started". |
| [7d] Testing: Playwright and axe run, journeys, route matrix, permission tests, smoke tests, performance, restore drill, definition of done, operating checklist (TST-03..07, 11..13, 15) | ✅ | ❌ | ❌ | ❌ | ❌ | Matrix "not started". |
| [7d] Owner-decision features: real payments, payouts, fees and plans, ads, KYC, SSO, WhatsApp, own AI models, error tracking, watchdog, legal text, erasure, private admin ingress, staging (NEW-10, 16..20, 25; ADM-15, 17, 24; SHC-11, 12, 14, 16; AI-05, 22, 24, 29; SEC-10, 12..16, 20; TST-02, 08, 09) | ✅ | ❌ | ❌ | ❌ | ❌ | Blocked on the owner. Money stays stubbed (`PAYMENT_GATEWAY=mock`). |

Matrix rows already merged through a PR (SHC-02, FUX-10, FUX-12, FUX-19, FUX-20) are covered by the PR 6, 8, 9 and 11 rows above. Matrix rows marked rejected (20 rows, for example ADM-13, ADM-22, ADM-27, FUX-07, NEW-12, NEW-23, AI-19, AI-20) are not in the table. They are decisions, not work.

## Counts

| Mark | Rows |
|---|---|
| ✅ built, merged, deployed and verified | 0 |
| ❓ merged, deployed unknown | 15 (rows PR 1 to PR 13, SHC-06, public site and health) |
| Built, not merged | 7 (the 7 unmerged branches) |
| ❌ requested, not built | 12 |
| Total rows | 34 |

## Branches

`git -C /home/ec2-user/projects/New_Freelancing branch -r --no-merged origin/main` at 2026-12-05, main `db9c009` (origin/main `693312f`, same code).

| Branch | Ahead of main | Last commit | State |
|---|---|---|---|
| `origin/freelancing/feat-staffapi` | 2 | `d3aceda` 2026-11-28 23:06 "fix(staffapi): require the mfa token claim, not only enrolment (FIX23)" | Complete. Base of the admin stack. Also holds `1117e77`. |
| `origin/freelancing/feat-admin-shell` | 4 | `2b3a3a3` 2026-11-28 23:37 "fix(admin): PR 17 review: close mobile menu on nav, logical sheet side, admin.access needs is_staff, focus main after nav, tests" | Stacked on feat-staffapi. Complete after review fix. |
| `origin/freelancing/feat-admin-overview` | 6 | `69a27ea` 2026-11-29 00:07 "fix(admin): exact money with currency, none-held escrow, bdi on overview cards (FIX26)" | Stacked on feat-admin-shell. Complete. |
| `origin/freelancing/feat-admin-users` | 7 | `7e63bfe` 2026-11-29 01:43 "FRL-ADM-04: admin users, organisations and verification queue (human decision, audited)" | Top of the stack. Contains all four admin branches above (superset). Merging this one brings all of them. |
| `origin/freelancing/feat-ui01-motion-fonts` | 1 | `114fc8e` 2026-11-28 22:49 "feat(ui): USAM motion tokens, self-hosted Readex Pro and Inter Tight (FRL-UI-01 part 1)" | Unfinished: part 1 only. |
| `origin/freelancing/fix-back-navigation` | 1 | `9db224c` 2026-11-28 22:38 "fix(nav): stop product tour from re-navigating on every page so browser Back works (FUX-01)" | Complete. Not tested in a browser. |
| `origin/freelancing/fix-legal-perm-wildcard` | 2 | `4eb6001` 2026-11-28 23:44 "fix(legal): require active staff by default in HasPlatformPermission (closes CanModerate gap); add tests" | Complete. |

## Pass 2 (2026-12-05): 34 rows checked, 5 fixed

Checked: 13 PR merge shas (all exist, all on `origin/main` first-parent, mapping PR to sha matches `git log --first-parent`), 7 branches (list and "ahead" counts 2, 4, 6, 7, 1, 1, 2 re-run, all correct), SHC-06 commits and `0492079` (ancestors, exit 0), no row marked Deployed or Verified live beyond the chat-3 health check, REMAINING coverage against the matrices, and 3 VERIFY commands against the DEPLOY_NOW sheets (`DEPLOYED_SHA`, `usam-git`, `rollback-db9c009` and `usam-web-1` all match the sheets).

Fixes:
1. CHECKLIST header: "`origin/main` equals it" was wrong. origin/main is `693312f` (docs-only PR 21).
2. CHECKLIST: "(PRS)" now names the repo file `.usam-ops/plan/PRS.md`. The status-folder PRS.md is a stub.
3. CHECKLIST: added a line that the matrix rows SHC-02, FUX-10, FUX-12, FUX-19, FUX-20 are covered by PRs 6, 8, 9, 11.
4. VERIFY_COMMANDS section 1: expected `origin/main` value is `693312f`, not `db9c009`.
5. REMAINING header: states origin/main `693312f` and the 2026-12-05 public facts (health 200, TLS expiry 2026-12-17).

Not fixed, still open: the "101 not started rows" count is approximate (a grep gave 103 lines). Live sha still unproven, so Deployed stays ❓. PRs 14 to 20 not read (no network).

Not checked: whether PRs 14 to 20 are still open on GitHub (no network, no gh), and whether the stacked branches still apply cleanly to main.
