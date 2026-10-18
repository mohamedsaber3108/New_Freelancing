# Legal Policy Placement Matrix (11B — filled from actual repository)

Columns per 11B: route · frontend file · backend policy type · version · EN · AR · RTL · mobile ·
link · acceptance · E2E · final. **EN/AR/RTL/mobile** render via `LegalPage` (uses `tr()` + RTL
`dir` from the i18n provider + responsive Tailwind grid). **E2E** = live browser verification,
NOT run in this environment (see `LEGAL_BROWSER_E2E_REPORT.md`).

Legend: ✅ implemented/verified-by-build · ◑ partial · ⚠ pending (legal/config) · ⟳ not browser-run.

## Document pages
| Route | File | Backend type | Ver | EN | AR | RTL | Mobile | Link | Acceptance | E2E | Final |
|---|---|---|---|---|---|---|---|---|---|---|---|
| /legal | legal.index.tsx | — | — | ✅ | ✅ | ✅ | ✅ | ✅ hub | — | ⟳ | ✅ |
| /legal/terms | legal.terms.tsx | terms_of_service | 2026.06.01 | ✅ | ✅ | ✅ | ✅ | ✅ | A (signup + reaccept) | ⟳ | ✅/⚠ wording |
| /legal/privacy | legal.privacy.tsx | privacy_policy | 2026.06.01 | ✅ | ✅ | ✅ | ✅ | ✅ | Notice | ⟳ | ✅/⚠ |
| /legal/cookies | legal.cookies.tsx | cookie_policy | 2026.06.01 | ✅ | ✅ | ✅ | ✅ | ✅ | Consent (banner) | ⟳ | ✅ |
| /legal/acceptable-use | legal.acceptable-use.tsx | acceptable_use | 2026.06.01 | ✅ | ✅ | ✅ | ✅ | ✅ | — | ⟳ | ✅/⚠ |
| /legal/ai-data-use | legal.ai-data-use.tsx | ai_data_use | 2026.06.01 | ✅ | ✅ | ✅ | ✅ | ✅ (footer+Dalel) | C | ⟳ | ✅ |
| /legal/data-rights | legal.data-rights.tsx | data_rights | 2026.06.01 | ✅ | ✅ | ✅ | ✅ | ✅ | — | ⟳ | ✅/⚠ |
| /legal/security | legal.security.tsx | security | 2026.06.01 | ✅ | ✅ | ✅ | ✅ | ✅ | — | ⟳ | ✅/⚠ |
| /legal/subprocessors | legal.subprocessors.tsx | subprocessors | 2026.06.01 | ✅ | ✅ | ✅ | ✅ | ✅ (hub) | — | ⟳ | ✅/⚠ |
| /legal/international-transfers | legal.international-transfers.tsx | international_transfers | 2026.06.01 | ✅ | ✅ | ✅ | ✅ | ✅ (hub) | — | ⟳ | ✅/⚠ |
| /legal/payments | legal.payments.tsx | payment_terms | 2026.06.01 | ✅ | ✅ | ✅ | ✅ | ✅ | — | ⟳ | ✅/⚠ |
| /legal/payments-refunds | legal.payments-refunds.tsx | refund_cancellation | 2026.06.01 | ✅ | ✅ | ✅ | ✅ | ✅ (footer+checkout) | — | ⟳ | ✅/⚠ |
| /legal/payment-security | legal.payment-security.tsx | payment_security | 2026.06.01 | ✅ | ✅ (introAr) | ✅ | ✅ | ✅ (checkout) | — | ⟳ | ✅/⚠ config |
| /legal/provider-terms | legal.provider-terms.tsx | provider_terms | 2026.06.01 | ✅ | ✅ | ✅ | ✅ | ✅ (hub) | — | ⟳ | ✅/⚠ |
| /legal/business-terms | legal.business-terms.tsx | business_terms | 2026.06.01 | ✅ | ✅ | ✅ | ✅ | ✅ (hub) | — | ⟳ | ✅/⚠ |
| /legal/candidate-privacy | legal.candidate-privacy.tsx | candidate_privacy | 2026.06.01 | ✅ | ✅ | ✅ | ✅ | ✅ (hub) | — | ⟳ | ✅/⚠ |
| /legal/community | legal.community.tsx | community | 2026.06.01 | ✅ | ✅ | ✅ | ✅ | ✅ (hub) | — | ⟳ | ✅ |

## Point-of-action surfaces
| Surface | Policy/notice | Required | Acceptance | File | Status |
|---|---|---|---|---|---|
| Global footer | Legal&Privacy group + Cookie Settings | R | — | `footer.tsx` | ✅ |
| Signup | Terms (A, unchecked) + Privacy (notice) + Marketing (O, unchecked) | A/R/O | A (backend `/legal/acceptances`) | `routes/register.tsx` | ✅ |
| Login | Terms + Privacy links | R | — | `routes/login.tsx` | ✅ |
| Reacceptance | Terms interstitial on `reacceptance_required` | A | A | `policy-reacceptance.tsx` | ✅ (dev: mock returns false) |
| Cookie banner | Accept/Reject/Manage + Cookie Policy | Consent | O | `cookie-consent.tsx` | ✅ |
| Checkout | Payment Terms + Refund + Payment Security | R | C | `contract-checkout.tsx` + `point-of-action-notices.tsx` | ✅ |
| Dalel / AI | AI use notice + AI & Data Use link | C | — | `routes/dalel.tsx` + `point-of-action-notices.tsx` | ✅ |
| Payout setup | Payout/KYC + Payment Security | R | — | `point-of-action-notices.tsx::PayoutNotice` | ◑ (component exists; wire into payout screen) |
| Privacy Center | prefs + requests + legal docs | — | — | `settings-views.tsx` | ✅ |
| Candidate application | Candidate Privacy notice | R | C | — | ◑ (page exists; in-flow inline notice to wire) |
| Provider onboarding | Provider Terms notice | R | — | — | ◑ (page exists; in-flow inline notice to wire) |

## Notes
- EN/AR/RTL/mobile are "implemented + build-verified", not browser-verified. AR legal **wording**
  is machine-assisted and **LEGAL_REVIEW_REQUIRED** (`LEGAL_TRANSLATION_STATUS.md`).
- ◑ in-flow notices: the reusable notice components exist; a few onboarding/application screens
  still need the inline notice placed next to the action (point-of-action completeness).
