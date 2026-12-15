# Security review: every AllowAny view (Freelancing backend)

Date: 2026-12-12. Base: origin/main `698f0ce`. Method: AST scan of `backend/apps` for classes with `permission_classes = [AllowAny]` (46 views), then read of each money, auth and AI view. Default throttle: anon 60/min, user 1000/min (`config/settings/base.py`).
Labels: [V] read in code and tested today. [U] not checked.

## Fixed in this PR

| # | Finding | Severity | Fix | Test |
|---|---|---|---|---|
| S1 | `POST /engagement/fund` was open to anyone. It took the amount and currency from the request, so a caller could mark any order funded for 1 unit, get a paid invoice and a project, and fund the same order again and again | High | Login required. Price and currency come from the order. Unknown, foreign or bad ids return 404. A second call returns 409. Row lock and one transaction | `test_fund_hardening.py` (8 tests) |
| S2 | `POST /webhooks/stripe` trusted an unsigned body when `STRIPE_WEBHOOK_SECRET` was empty. With the Stripe gateway on and no secret, anyone could mark a payment as paid | High | Returns 503 unless the dev flag `STRIPE_WEBHOOK_ALLOW_UNSIGNED` is true (default false) | 2 tests |

Behaviour change: a logged-out buyer now gets an error at the last funding step and must sign in first. The checkout page does not ask them to sign in yet (follow-up: redirect to login).

## Still open (not fixed here)

| # | Finding | Severity | Suggested fix |
|---|---|---|---|
| S3 | `POST /engagement/checkout` and `/engagement/contract` are public. They store totals sent by the client. The fund step now ignores them, but an order can still show a wrong total to the user | Medium | Require login. Rebuild totals from the stored quote |
| S4 | `/engagement/quote` is public and unthrottled beyond the anon default. Pure calculation, no stored data | Low | Keep. Add a scope throttle |
| S5 | Public AI-like views without their own throttle: discovery `analyze`, `reply`, `route`, `blueprint`, `matches`, engagement `interview`, `proposal` | Medium | Add a scope throttle. Add an input size limit. Needed before any paid LLM key is set |
| S6 | `TokenRefreshView`, `GoogleAuthView`, `VerifyEmailView`, `ResendVerificationView` have no own scope. `ResendVerificationView` can send mail to any address, 60 per minute per IP | Medium | Scope `auth_reset` for resend and verify |
| S7 | `MfaEnrolStartView` and `MfaEnrolConfirmView` are AllowAny by design (staff enrol before they have a token). They need the password and an enrol code, and use the `mfa_enrol` scope (5/min) | Accepted | None. Keep the audit entries |
| S8 | Read-only public catalogs (marketplace 7, talent 9, legal 3, discovery search 3) | Accepted | Public by design. Check that no email, phone or private field is in the serializers [U] |
| S9 | Anonymous throttle keys on the client IP. Correct only if `NUM_PROXIES` matches the proxy count. Compose default is 0 | Medium | Owner sets `NUM_PROXIES=1` in the server `.env` |
| S10 | Payments are still the mock gateway. No real money moves. When Stripe is switched on, S2 and S3 must be closed first | Info | Owner decision |

## Other checks run

| Check | Result |
|---|---|
| bandit `-ll` on `backend/apps` and `backend/config` | no findings |
| pytest, full backend | 550 passed, 2 skipped (PostgreSQL row locks), 1 expected xfail |
| flake8, black, isort | clean |
| pip-audit, npm audit, gitleaks | not run (not available on this host) |
