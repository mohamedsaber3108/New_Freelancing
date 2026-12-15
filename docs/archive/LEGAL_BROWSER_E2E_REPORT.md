# Legal Browser E2E Report

Per spec 11 §32 / 11C §24 / 11D. **Honest status: browser E2E and accessibility runtime checks
were NOT executed in this environment.** There is no browser-automation tool available here, and
the live application runs on the remote EC2 host. I am not reporting these flows as "verified".

What **was** verified mechanically:
- Frontend `tsc --noEmit` — clean.
- Frontend `vite build` (node-server preset) — passes.
- All `/legal/*` routes present in the generated router (`LEGAL_LINK_AUDIT.md`).
- Backend `pytest` — 213 passed (consent/cookie/export/deletion/retention/refund/webhook logic).

## Runbook (execute against a running instance with `VITE_USE_REAL_API=true` → Django backend)

### A. Cookies
1. Fresh browser (clear `localStorage`) → banner appears.
2. Reject optional → reload → preference persists; `useConsentStore.allows('analytics')` false.
3. Manage → Analytics on, Marketing off → Save → verify state.
4. Withdraw (clear) → optional tracking off again.
Expected: no optional SDK loads before consent (none bundled today — see register).

### B. Signup
1. Terms checkbox unchecked by default; Marketing unchecked by default; Privacy shown as notice.
2. Submit blocked without Terms; allowed without Marketing.
3. After signup, `GET /api/v1/legal/acceptances` shows a `terms_of_service` acceptance row.

### C. Auth sync
1. Make an anonymous cookie choice → log in → `reconcileConsentOnAuth` merges.
2. `GET /api/v1/privacy/cookie-preferences` reflects the authoritative state.

### D. Legal Center + reacceptance
1. Visit `/legal` → all document links open; each shows Version + Effective date + Last updated.
2. Publish a new material Terms version with `reacceptance_required=true` (admin) → sign in →
   `PolicyReacceptance` interstitial appears → Accept → `/legal/acceptances` records the new
   version → interstitial dismisses. Verify it never auto-accepts.

### E. Privacy Center
1. `/settings/privacy`: cookie prefs, marketing prefs, create privacy request, export request
   (then `GET /privacy/export/{id}/download`), deletion request.

### F. Checkout
1. Checkout shows Payment Terms + Refund + Payment Security links; EGP default; fees/total.

### G. Arabic / RTL / mobile
1. Switch to Arabic → `dir="rtl"`; legal pages, banner, signup, checkout render RTL.
2. Mobile viewport: footer legal group, cookie banner, cookie dialog, signup legal text, Legal
   Center, policy pages, Privacy Center, checkout notices all usable.

### Accessibility (same run)
- Cookie dialog: keyboard-only reach to Reject/Manage; focus trap; Escape; ARIA via Radix Dialog.
- Signup: checkbox labels associated; heading hierarchy; visible focus.
- Reacceptance dialog: focus trap; explicit Accept button reachable by keyboard.

## Result
NOT EXECUTED here. Must be run before production sign-off. This is the single checklist category
(11D "Browser E2E" + "Accessibility") that remains open and is explicitly a PRODUCTION BLOCKER.
