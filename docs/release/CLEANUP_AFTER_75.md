# Cleanup after PR 75 is merged

Owner task. Nothing here has been closed or deleted: the assistant only read the PR list and
the branch list. Do this only AFTER PR 75 (`freelancing/integration-wave6` into `main`) is
merged. Every block checks that first and stops otherwise.

Built from `gh pr list --state open` and `git branch -r --merged origin/freelancing/integration-wave6` at
`origin/freelancing/integration-wave6` = `d74e0dd795c798789bff8db09c1873f183c52242` (2026-12-22).

## Not obsolete (keep)

| PR | Title | Base | Why it stays |
|---|---|---|---|
| #75 | Release: Freelancing platform specs 01-15 (all waves) | `main` | the release itself |

PRs 76 to 80 are already merged into `freelancing/integration-wave6`, so they ship with PR 75;
they are not open and are not listed below. New PRs opened after this file (numbers above 80)
are not obsolete either: check each one by hand.

## Obsolete once PR 75 is merged (41 open PRs)

Close without merging. Each head branch below is contained in `freelancing/integration-wave6`
(checked with `git branch -r --merged`), so merging PR 75 already delivers its work.

| PR | Title | Base | Reason |
|---|---|---|---|
| #26 | docs: master transformation scope and applicability | `main` | its head commit is already inside PR 75 (merged through the wave chain) |
| #27 | fix(deploy): restart policy on all 7 services | `main` | its head commit is already inside PR 75 (merged through the wave chain) |
| #28 | fix(freelancer): honest settings page (no fake Saved, no dead payout button) | `main` | its head commit is already inside PR 75 (merged through the wave chain) |
| #29 | fix(finance): close unauthenticated funding and unsigned Stripe webhook; AllowAny review | `main` | its head commit is already inside PR 75 (merged through the wave chain) |
| #30 | feat(admin): staff two-step verification screen (/admin-mfa) and login code field | `main` | its head commit is already inside PR 75 (merged through the wave chain) |
| #31 | feat(freelancer): settings are saved (PATCH /freelancer/settings); supersedes PR 28 | `main` | its head commit is already inside PR 75 (merged through the wave chain) |
| #32 | feat(freelancer): real analytics; no more fake zeros on analytics, growth, learning | `main` | its head commit is already inside PR 75 (merged through the wave chain) |
| #33 | fix(p0): accept a milestone once, only by the client; private client requests (Spec 01 tasks 2, 4, 8) | `main` | its head commit is already inside PR 75 (merged through the wave chain) |
| #34 | fix(site): no invented numbers; case studies labelled Example; honest pricing FAQ (Spec 14 tasks 1, 3) | `main` | its head commit is already inside PR 75 (merged through the wave chain) |
| #35 | chore: Django 5.2 LTS + dependency upgrade, repo hygiene, image healthchecks (spec 02) | `main` | its head commit is already inside PR 75 (merged through the wave chain) |
| #36 | fix(p0): ledger uniqueness, single settlement path, webhook store, public views registry, backups (spec 01 tasks 3,5,6,7,9) | `main` | its head commit is already inside PR 75 (merged through the wave chain) |
| #37 | feat(ops): observability, catalog cache, query-count tests, ops docs (spec 13) | `main` | its head commit is already inside PR 75 (merged through the wave chain) |
| #38 | feat: engine runtime (Spec 03): registry, queues, outbox dispatch, FSM, Engines screen | `main` | its head commit is already inside PR 75 (merged through the wave chain) |
| #39 | feat(frontend): route matrix, MoneyAmount, design lint rules, error boundary, i18n parity, axe (spec 14) | `main` | its head commit is already inside PR 75 (merged through the wave chain) |
| #40 | integration: wave 1 (PRs 26, 27, 29-39 merged together, conflicts resolved) | `main` | integration branch of the wave chain; all its commits are inside PR 75 |
| #41 | feat(growth): SEO, referrals, analytics and lifecycle rules (Spec 15) | `freelancing/integration-wave1` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave1` is an integration branch, not `main` |
| #42 | feat(search): search index, hybrid retrieval, ranking versions, recruiter shortlist (Spec 04) | `freelancing/integration-wave1` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave1` is an integration branch, not `main` |
| #43 | feat(payments): Paymob adapter, milestone escrow, auto-release, refunds, payout batches, payment links (spec 06) | `freelancing/integration-wave1` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave1` is an integration branch, not `main` |
| #44 | feat(ai): AI gateway and Dalel engines (Spec 05) | `freelancing/integration-wave1` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave1` is an integration branch, not `main` |
| #45 | feat(realtime): WebSocket messaging, notification engine, files, masking (Spec 07) | `freelancing/integration-wave1` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave1` is an integration branch, not `main` |
| #46 | integration: wave 2 (PRs 41-45 on top of PR 40) | `freelancing/integration-wave1` | integration branch of the wave chain; all its commits are inside PR 75; base `freelancing/integration-wave1` is an integration branch, not `main` |
| #47 | feat(engagement): contracts, milestones delivery and project workspace (spec 08) | `freelancing/integration-wave2` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave2` is an integration branch, not `main` |
| #48 | Spec 10: Freelancer Growth OS (tasks 2 to 11) | `freelancing/integration-wave2` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave2` is an integration branch, not `main` |
| #49 | feat(admin): admin control centre (Spec 12) | `freelancing/integration-wave2` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave2` is an integration branch, not `main` |
| #50 | feat(client): Spec 11 client, business and enterprise experience | `freelancing/integration-wave2` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave2` is an integration branch, not `main` |
| #51 | Spec 09: trust, reputation, verification and disputes (tasks 1-9) | `freelancing/integration-wave2` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave2` is an integration branch, not `main` |
| #52 | integration: wave 3 (PRs 47-51 on top of PR 46) | `freelancing/integration-wave2` | integration branch of the wave chain; all its commits are inside PR 75; base `freelancing/integration-wave2` is an integration branch, not `main` |
| #53 | Gap closing: specs 13 (observability), 14 (design system), 15 (growth) | `freelancing/integration-wave3` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave3` is an integration branch, not `main` |
| #54 | Close audit gaps in specs 01, 02 (no npm part) and 03 | `freelancing/integration-wave3` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave3` is an integration branch, not `main` |
| #55 | Gap closing for specs 04 and 05: 50 eval cases per engine, SQL facets, notifications, gateway stream and embed | `freelancing/integration-wave3` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave3` is an integration branch, not `main` |
| #56 | Gap closing for specs 06, 07, 08 (PDF, FX, refund fee, calls, WhatsApp, billing) | `freelancing/integration-wave3` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave3` is an integration branch, not `main` |
| #57 | Gap closing for specs 09, 10, 11 and 12 | `freelancing/integration-wave3` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave3` is an integration branch, not `main` |
| #58 | integration: wave 4 gap closing (PRs 53-57) | `freelancing/integration-wave3` | integration branch of the wave chain; all its commits are inside PR 75; base `freelancing/integration-wave3` is an integration branch, not `main` |
| #59 | chore(npm): knip, recharts 3, lucide 1, zod 4, gen:api, Lighthouse CI, Sentry, Uppy, LiveKit client | `freelancing/integration-wave4` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave4` is an integration branch, not `main` |
| #60 | Final frontend gaps: spec 13/8, 14/1,3,4,6, 15/1,2,4 | `freelancing/integration-wave4` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave4` is an integration branch, not `main` |
| #61 | Final backend gap closing: consultation payment, digest batch, meeting.recap, access log, query sweep, lifecycle e-mail, Postgres CI tests | `freelancing/integration-wave4` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave4` is an integration branch, not `main` |
| #62 | integration: wave 5 (PRs 59-61: npm upgrades, final backend and frontend gaps) | `freelancing/integration-wave4` | integration branch of the wave chain; all its commits are inside PR 75; base `freelancing/integration-wave4` is an integration branch, not `main` |
| #63 | Final round B: frontend tests and payout accounts UI (01-7.1, 05-10, 06-7, 06-12, 07-5, 11-8) | `freelancing/integration-wave5` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave5` is an integration branch, not `main` |
| #64 | Final backend gaps: PDFs with real text, fee by plan, off-platform invoices, call billing, observability, WhatsApp lifecycle | `freelancing/integration-wave5` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave5` is an integration branch, not `main` |
| #65 | Final frontend A: dnd-kit board, no invented figures, component tests, axe run, code splitting, hire page prices and FAQs | `freelancing/integration-wave5` | its head commit is already inside PR 75 (merged through the wave chain); base `freelancing/integration-wave5` is an integration branch, not `main` |
| #66 | integration: wave 6 (PRs 63-65: last frontend and backend items) | `freelancing/integration-wave5` | integration branch of the wave chain; all its commits are inside PR 75; base `freelancing/integration-wave5` is an integration branch, not `main` |

## Close the obsolete PRs (owner, from any machine with `gh` signed in)

```bash
if [ "$(gh pr view 75 --repo mohamedsaber3108/New_Freelancing --json state -q .state)" = "MERGED" ]; then
  for n in 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 46 47 48 49 50 51 52 53 54 55 56 57 58 59 60 61 62 63 64 65 66; do
    gh pr close "$n" --repo mohamedsaber3108/New_Freelancing --comment "Closed without merging: this work shipped in #75."
  done
else
  echo "STOP: PR 75 is not merged yet. Nothing was closed."
fi
```

## Remote branches to delete after the merge (93 branches)

Every branch below is already contained in `freelancing/integration-wave6`. Kept: `main`,
`freelancing/integration-wave6` (see the last block) and the head branches of open PRs 75+.
Branches of PRs opened after this file was written are not in this list.

- `closeout/2026-12-05`
- `closeout/2026-12-05-pass2`
- `docs/technical-report`
- `docs/technical-report-v2`
- `feat/usam-agents-p0`
- `freelancing/chore-ci-secrets`
- `freelancing/chore-deploy-restore`
- `freelancing/chore-npm-upgrades`
- `freelancing/chore-platform-upgrade`
- `freelancing/docs-final-audit-log`
- `freelancing/docs-final-status`
- `freelancing/docs-master-transformation`
- `freelancing/docs-release-status`
- `freelancing/feat-admin-control`
- `freelancing/feat-admin-overview`
- `freelancing/feat-admin-shell`
- `freelancing/feat-admin-users`
- `freelancing/feat-agents-p0`
- `freelancing/feat-ai-gateway`
- `freelancing/feat-clamav-scanner`
- `freelancing/feat-client-experience`
- `freelancing/feat-contract-version-apply`
- `freelancing/feat-contracts-workspace`
- `freelancing/feat-embedding-cpu`
- `freelancing/feat-engine-runtime`
- `freelancing/feat-finance-gaps`
- `freelancing/feat-freelancer-analytics`
- `freelancing/feat-freelancer-growth`
- `freelancing/feat-freelancer-settings-save`
- `freelancing/feat-frontend-honesty-ds`
- `freelancing/feat-messages-table`
- `freelancing/feat-moderation-queues`
- `freelancing/feat-mpgs-gateway`
- `freelancing/feat-observability`
- `freelancing/feat-payments-egypt`
- `freelancing/feat-pgvector-db`
- `freelancing/feat-platform-gaps`
- `freelancing/feat-proposals`
- `freelancing/feat-realtime`
- `freelancing/feat-search`
- `freelancing/feat-search-engine`
- `freelancing/feat-seo-growth`
- `freelancing/feat-staff-mfa`
- `freelancing/feat-staff-mfa-screen`
- `freelancing/feat-staffapi`
- `freelancing/feat-trust-disputes`
- `freelancing/feat-ui01-motion-fonts`
- `freelancing/fix-a11y-axe`
- `freelancing/fix-auth-hardening`
- `freelancing/fix-back-navigation`
- `freelancing/fix-final-audit-gaps`
- `freelancing/fix-final-backend`
- `freelancing/fix-final-frontend-a`
- `freelancing/fix-final-frontend-b`
- `freelancing/fix-final-frontend-c`
- `freelancing/fix-gaps-01-03`
- `freelancing/fix-gaps-04-05`
- `freelancing/fix-gaps-06-08`
- `freelancing/fix-gaps-09-12`
- `freelancing/fix-gaps-13-15`
- `freelancing/fix-gaps-final-backend`
- `freelancing/fix-gaps-final-frontend`
- `freelancing/fix-honest-claims`
- `freelancing/fix-kombu-pin`
- `freelancing/fix-last-backend`
- `freelancing/fix-last-frontend`
- `freelancing/fix-last-ui-tests`
- `freelancing/fix-ledger-readonly`
- `freelancing/fix-legal-perm-wildcard`
- `freelancing/fix-lighthouse-budget`
- `freelancing/fix-lighthouse-gate`
- `freelancing/fix-milestone-refresh-race`
- `freelancing/fix-money-endpoints`
- `freelancing/fix-no-mock-prod`
- `freelancing/fix-nplus-engagement`
- `freelancing/fix-nplus-marketplace`
- `freelancing/fix-p0-milestone-and-idor`
- `freelancing/fix-p0-money-rest`
- `freelancing/fix-postgres-full`
- `freelancing/fix-restart-policy`
- `freelancing/fix-rtl-a11y`
- `freelancing/fix-settings-honest`
- `freelancing/fix-wallet-refund-readonly`
- `freelancing/integration-final`
- `freelancing/integration-wave1`
- `freelancing/integration-wave2`
- `freelancing/integration-wave3`
- `freelancing/integration-wave4`
- `freelancing/integration-wave5`
- `freelancing/integration-wave8`
- `freelancing/test-axe-full-sweep`
- `freelancing/test-query-count-coverage`
- `freelancing/verify-axe-full`

Run from a clone of the repo, and only after the "Close the obsolete PRs" block: deleting a
branch that is still the base of an open PR makes GitHub close that PR on its own. Each branch is
deleted only if it is inside `origin/main`, so a branch with work that is not on `main` is skipped
and printed. If PR 75 was merged with "Squash" or "Rebase" instead of a merge commit, no branch is
inside `main` and every line prints SKIPPED: then stop and ask before deleting anything.

```bash
if [ "$(gh pr view 75 --repo mohamedsaber3108/New_Freelancing --json state -q .state)" = "MERGED" ]; then
  git fetch origin --prune
  for b in \
    closeout/2026-12-05 \
    closeout/2026-12-05-pass2 \
    docs/technical-report \
    docs/technical-report-v2 \
    feat/usam-agents-p0 \
    freelancing/chore-ci-secrets \
    freelancing/chore-deploy-restore \
    freelancing/chore-npm-upgrades \
    freelancing/chore-platform-upgrade \
    freelancing/docs-final-audit-log \
    freelancing/docs-final-status \
    freelancing/docs-master-transformation \
    freelancing/docs-release-status \
    freelancing/feat-admin-control \
    freelancing/feat-admin-overview \
    freelancing/feat-admin-shell \
    freelancing/feat-admin-users \
    freelancing/feat-agents-p0 \
    freelancing/feat-ai-gateway \
    freelancing/feat-clamav-scanner \
    freelancing/feat-client-experience \
    freelancing/feat-contract-version-apply \
    freelancing/feat-contracts-workspace \
    freelancing/feat-embedding-cpu \
    freelancing/feat-engine-runtime \
    freelancing/feat-finance-gaps \
    freelancing/feat-freelancer-analytics \
    freelancing/feat-freelancer-growth \
    freelancing/feat-freelancer-settings-save \
    freelancing/feat-frontend-honesty-ds \
    freelancing/feat-messages-table \
    freelancing/feat-moderation-queues \
    freelancing/feat-mpgs-gateway \
    freelancing/feat-observability \
    freelancing/feat-payments-egypt \
    freelancing/feat-pgvector-db \
    freelancing/feat-platform-gaps \
    freelancing/feat-proposals \
    freelancing/feat-realtime \
    freelancing/feat-search \
    freelancing/feat-search-engine \
    freelancing/feat-seo-growth \
    freelancing/feat-staff-mfa \
    freelancing/feat-staff-mfa-screen \
    freelancing/feat-staffapi \
    freelancing/feat-trust-disputes \
    freelancing/feat-ui01-motion-fonts \
    freelancing/fix-a11y-axe \
    freelancing/fix-auth-hardening \
    freelancing/fix-back-navigation \
    freelancing/fix-final-audit-gaps \
    freelancing/fix-final-backend \
    freelancing/fix-final-frontend-a \
    freelancing/fix-final-frontend-b \
    freelancing/fix-final-frontend-c \
    freelancing/fix-gaps-01-03 \
    freelancing/fix-gaps-04-05 \
    freelancing/fix-gaps-06-08 \
    freelancing/fix-gaps-09-12 \
    freelancing/fix-gaps-13-15 \
    freelancing/fix-gaps-final-backend \
    freelancing/fix-gaps-final-frontend \
    freelancing/fix-honest-claims \
    freelancing/fix-kombu-pin \
    freelancing/fix-last-backend \
    freelancing/fix-last-frontend \
    freelancing/fix-last-ui-tests \
    freelancing/fix-ledger-readonly \
    freelancing/fix-legal-perm-wildcard \
    freelancing/fix-lighthouse-budget \
    freelancing/fix-lighthouse-gate \
    freelancing/fix-milestone-refresh-race \
    freelancing/fix-money-endpoints \
    freelancing/fix-no-mock-prod \
    freelancing/fix-nplus-engagement \
    freelancing/fix-nplus-marketplace \
    freelancing/fix-p0-milestone-and-idor \
    freelancing/fix-p0-money-rest \
    freelancing/fix-postgres-full \
    freelancing/fix-restart-policy \
    freelancing/fix-rtl-a11y \
    freelancing/fix-settings-honest \
    freelancing/fix-wallet-refund-readonly \
    freelancing/integration-final \
    freelancing/integration-wave1 \
    freelancing/integration-wave2 \
    freelancing/integration-wave3 \
    freelancing/integration-wave4 \
    freelancing/integration-wave5 \
    freelancing/integration-wave8 \
    freelancing/test-axe-full-sweep \
    freelancing/test-query-count-coverage \
    freelancing/verify-axe-full \
    ; do
    if git merge-base --is-ancestor "origin/$b" origin/main; then
      git push origin --delete "$b"
    else
      echo "SKIPPED (not inside main): $b"
    fi
  done
else
  echo "STOP: PR 75 is not merged yet. Nothing was deleted."
fi
```

Last, only if GitHub did not delete it on merge and no open PR uses it as base or head:

```bash
git fetch origin --prune
if git merge-base --is-ancestor origin/freelancing/integration-wave6 origin/main; then
  git push origin --delete freelancing/integration-wave6
else
  echo "SKIPPED: freelancing/integration-wave6 has commits that are not on main"
fi
```

## Not verified

- Nothing was closed or deleted by the assistant.
- The lists are a snapshot of 2026-12-22. Re-run `gh pr list --state open` before closing.
- Branch protection or a GitHub auto-delete setting may already remove some branches; the
  delete command then prints an error for that branch and goes on.
