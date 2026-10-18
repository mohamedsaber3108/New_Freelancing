# Legal Link Audit

Per spec 11 §29 / 11C §21. Method: enumerated every legal route in the generated router
(`src/routeTree.gen.ts`), every footer legal link (`src/components/marketing/footer.tsx`), and
every point-of-action notice link (grep across `src/`). Confirmed each target resolves to a real
route component. This is a **static/route-level** audit (no dead `#` placeholders, no orphan
routes); a live-browser crawl is covered by `LEGAL_BROWSER_E2E_REPORT.md` (not runnable here).

## Public legal routes — ALL RESOLVE (route tree verified)
| Route | Component | Backend policy type |
|---|---|---|
| `/legal` | `routes/legal.index.tsx` (hub) | — |
| `/legal/terms` | `legal.terms.tsx` | `terms_of_service` |
| `/legal/privacy` | `legal.privacy.tsx` | `privacy_policy` |
| `/legal/cookies` | `legal.cookies.tsx` | `cookie_policy` |
| `/legal/acceptable-use` | `legal.acceptable-use.tsx` | `acceptable_use` |
| `/legal/ai-data-use` | `legal.ai-data-use.tsx` | `ai_data_use` |
| `/legal/data-rights` | `legal.data-rights.tsx` | `data_rights` |
| `/legal/security` | `legal.security.tsx` | `security` |
| `/legal/subprocessors` | `legal.subprocessors.tsx` | `subprocessors` |
| `/legal/international-transfers` | `legal.international-transfers.tsx` | `international_transfers` |
| `/legal/payments` | `legal.payments.tsx` | `payment_terms` |
| `/legal/payments-refunds` | `legal.payments-refunds.tsx` | `refund_cancellation` |
| `/legal/payment-security` | `legal.payment-security.tsx` | `payment_security` |
| `/legal/provider-terms` | `legal.provider-terms.tsx` | `provider_terms` |
| `/legal/business-terms` | `legal.business-terms.tsx` | `business_terms` |
| `/legal/candidate-privacy` | `legal.candidate-privacy.tsx` | `candidate_privacy` |
| `/legal/community` | `legal.community.tsx` | (community guidelines) |

**Result: 0 dead legal routes, 0 orphan legal pages** (every route is linked from `/legal` hub +
footer, and renders via `LegalPage`).

## Footer legal links (`footer.tsx` "Legal & Privacy" group) — ALL RESOLVE
Legal Center `/legal` · Terms of Service `/legal/terms` · Privacy Notice `/legal/privacy` ·
Cookie Policy `/legal/cookies` · AI & Data Use `/legal/ai-data-use` · Payment & Refund Terms
`/legal/payments-refunds` · Security `/legal/security` · Data Rights `/legal/data-rights` ·
Cookie Settings (button → opens CMP dialog, not a route). No `#` placeholders.

## Point-of-action notice links — ALL RESOLVE
- `src/components/legal/point-of-action-notices.tsx`: `/legal/payments-refunds`,
  `/legal/payment-security`, `/legal/ai-data-use`.
- `src/components/consent/cookie-consent.tsx`: `/legal/cookies`.
- `src/components/consent/policy-reacceptance.tsx`: `/legal/terms`.
- `src/routes/register.tsx`: `/legal/terms`, `/legal/privacy`.
- `src/routes/legal.index.tsx` hub cards: all document routes above.

## Known non-route links (intentional)
- "Cookie Settings" (footer + Legal Center + Privacy Center) is a **button** that opens the CMP
  dialog, not a navigable route — by design.

## Not covered by this static audit
- Live HTTP 200 for each route on the deployed host, redirect loops, and Arabic/RTL render — see
  `LEGAL_BROWSER_E2E_REPORT.md`. No browser-automation tool is available in this environment.
