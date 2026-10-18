# USAM — Live Website Feature Matrix

**Date:** 2026-10-18 (updated after the gap-closure release)
**Deployed executable SHA:** `0492079f9714d48f7c5957b04b3e88d5fef2c2ea`
**Host:** `https://freelancing-platform.usamif.com` (AWS EC2 / Docker Compose)
**Scope:** user-facing routes/features, repo-vs-live.

> **Release note (2026-10-18):** this release closed the technically-solvable gaps —
> backend-authoritative legal display (Phase 2), per-domain deletion consumers (Phase 13), export
> storage abstraction (Phase 14), operator admin APIs (Phase 15), payout destination-change safety
> (Phase 16), legal-entity config + publication guard (Phase 9), and a Playwright+axe E2E suite
> (Phase 5, authored — browser execution still runs in CI/local). Legal policy pages now render
> from the backend `PolicyVersion`; "display source" below is updated to **backend** accordingly.

Status legend: `LIVE_VERIFIED` (runtime over HTTPS) · `LIVE_SERVER_VERIFIED` (on-host) ·
`LIVE_CODE_ONLY` (wired in deployed code, runtime UX not browser-verified) · `PARTIAL` ·
`LEGAL_REVIEW_REQUIRED` · `EXTERNAL_BLOCKER` · `NOT_LIVE`.

> **Browser-interactive note.** Routes verified as returning HTTP 200 are `LIVE_VERIFIED` for
> reachability. Interactive behaviour (clicks, forms, visual RTL, mobile, a11y) is `LIVE_CODE_ONLY`
> until a human completes the browser checklist — not fabricated here.

## Core product routes

| Feature | Route | In repo | Live route (HTTP) | API connected | In nav | English | Arabic | RTL | Mobile | Final status |
|---|---|---|---|---|---|---|---|---|---|---|
| Home | `/` | ✓ | 200 | n/a | ✓ | ✓ | ✓ | code | code | LIVE_VERIFIED |
| Feature catalog | `/features` | ✓ | 200 | n/a | ✓ | ✓ | ✓ | code | code | LIVE_VERIFIED |
| Explore | `/explore` | ✓ | 200 | real | ✓ | ✓ | ✓ | code | code | LIVE_VERIFIED |
| Dalel (AI) | `/dalel` | ✓ | 200 | real | ✓ | ✓ | ✓ | code | code | LIVE_VERIFIED |
| About | `/about` | ✓ | 200 | n/a | ✓ | ✓ | ✓ | code | code | LIVE_VERIFIED |
| Login | `/login` | ✓ | 200 | real | ✓ | ✓ | ✓ | code | code | LIVE_VERIFIED |
| Register | `/register` | ✓ | 200 | real | ✓ | ✓ | ✓ | code | code | LIVE_VERIFIED |
| Privacy Center | `/settings/privacy` | ✓ | 200 (shell) | real (401-gated) | auth | ✓ | ✓ | code | code | PARTIAL (interactive flows browser-pending) |

## Legal Center routes (display text = **backend** `PolicyVersion` as of this release; static = fallback only)

> As of 2026-10-18 the "Display source" column below is superseded: every policy page now renders
> from the backend published `PolicyVersion` via `useLegalDocument`, with static content as a safe
> fallback. Content **wording** remains `LEGAL_REVIEW_REQUIRED` per `LIVE_LEGAL_INTEGRATION_MATRIX.md`.

| Policy | Route | Live (HTTP) | Legal Center link | Footer link | Display source | Final status |
|---|---|---|---|---|---|---|
| Legal Center hub | `/legal` | 200 | — | ✓ | static hub | LIVE_VERIFIED |
| Terms of Service | `/legal/terms` | 200 | ✓ | ✓ | static | LEGAL_REVIEW_REQUIRED |
| Privacy Notice | `/legal/privacy` | 200 | ✓ | ✓ | static | LEGAL_REVIEW_REQUIRED |
| Cookie Policy | `/legal/cookies` | 200 | ✓ | ✓ | static | LEGAL_REVIEW_REQUIRED |
| Acceptable Use | `/legal/acceptable-use` | 200 | ✓ | — | static | LEGAL_REVIEW_REQUIRED |
| Community/Content | `/legal/community` | 200 | ✓ | — | static | LEGAL_REVIEW_REQUIRED |
| AI & Data Use | `/legal/ai-data-use` | 200 | ✓ | ✓ | static | LEGAL_REVIEW_REQUIRED |
| Data Rights | `/legal/data-rights` | 200 | ✓ | ✓ | static | LEGAL_REVIEW_REQUIRED |
| Security | `/legal/security` | 200 | ✓ | ✓ | static | LEGAL_REVIEW_REQUIRED |
| Subprocessors | `/legal/subprocessors` | 200 | ✓ | — | static | LEGAL_REVIEW_REQUIRED |
| International Transfers | `/legal/international-transfers` | 200 | ✓ | — | static | LEGAL_REVIEW_REQUIRED |
| Payment & Refund Terms | `/legal/payments-refunds` | 200 | ✓ | ✓ | static | LEGAL_REVIEW_REQUIRED |
| Payment Security | `/legal/payment-security` | 200 | ✓ | — | static (EN+AR intro) | LEGAL_REVIEW_REQUIRED |
| Payments | `/legal/payments` | 200 | ✓ | — | static | LEGAL_REVIEW_REQUIRED |
| Provider Terms | `/legal/provider-terms` | 200 | ✓ | — | static | LEGAL_REVIEW_REQUIRED |
| Business Terms | `/legal/business-terms` | 200 | ✓ | — | static | LEGAL_REVIEW_REQUIRED |
| Candidate Privacy | `/legal/candidate-privacy` | 200 | ✓ | — | static | LEGAL_REVIEW_REQUIRED |

All 16 policy routes + hub resolve live (HTTP 200); a nonexistent policy route returns 404.
Each page shows a visible "Draft — requires legal review" banner where `requiresLegalReview` is set.

## Point-of-action legal integrations (wired in deployed code)

| Surface | Notice | Source | Status |
|---|---|---|---|
| Checkout / contract funding (`contract-checkout.tsx`) | PaymentTermsNotice | component | LIVE_CODE_ONLY |
| Dalel / AI (`dalel.tsx`) | AiUseNotice | component | LIVE_CODE_ONLY |
| Signup (`register.tsx`) | Terms + Privacy acceptance (separate from marketing) | real API | LIVE_CODE_ONLY |
| Global | Cookie CMP (banner + Manage trigger in footer & Legal hub) | real API sync | LIVE_CODE_ONLY |
| Authenticated | Policy re-acceptance interstitial | real API | LIVE_CODE_ONLY |

## Not activated by design

| Item | Status | Reason |
|---|---|---|
| Live payment rail (Stripe/Paymob) | EXTERNAL_BLOCKER | `PAYMENT_GATEWAY=mock` until provider + legal approval |
| Git remote push | EXTERNAL_BLOCKER | no remote configured; local commits only |
| Backend-authoritative legal **display** text | **DONE (LIVE_SERVER_VERIFIED)** — wording still LEGAL_REVIEW_REQUIRED | resolved this release (Phase 2) |
| External export object storage (S3) | EXTERNAL_BLOCKER | abstraction live (Phase 14); needs real bucket + creds |
