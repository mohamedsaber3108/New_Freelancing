# USAM — Legal / Privacy / Financial Implementation Report

**Scope of this pass:** a real, honestly-scoped **frontend vertical slice** of the requirements in `10_LEGAL_PRIVACY_CONSENT_MASTER_SPEC.md` and `10B_LEGAL_PRIVACY_UI_COPY_AND_IMPLEMENTATION_AUDIT.md`, plus the financial/currency requirements in the task prompt.

**What this pass is NOT:** it is **not** a claim that USAM is legally compliant or production-ready for legal/privacy/payments. The specs themselves demand a backend consent/jurisdiction/retention/breach/processor engine, a real payment-provider integration, KYC/KYB, chargebacks, FX, an admin control tower, and end-to-end tests. Those are **backend- and legal-heavy** and are **not** implemented here. They are enumerated honestly in `LEGAL_PRIVACY_GAP_REPORT.md`.

**Verification in this pass:** `tsc --noEmit` passes (0 errors) and the production build (`vite build`, node-server preset) succeeds. Behaviour was verified by **type-check + build + route-existence**, not by live browser click-through. Items needing browser verification are marked.

---

## IMPLEMENTED (this pass)

### Cookie consent management (CMP) — real gating
- `src/lib/consent/consent-store.ts` — versioned, persisted (`usam-cookie-consent`) consent store.
  - Categories: `necessary` (always on), `functional`, `analytics`, `marketing`.
  - Optional categories **default to DENIED** and `allows(category)` returns `false` until an explicit, current-version decision exists.
  - `CONSENT_VERSION` → re-prompts only when the version changes (not every visit).
  - `isTrackingAllowed(category)` imperative gate for non-React code to check **before** importing/initializing any optional SDK.
  - `withdraw()` returns to the pre-decision state so future optional tracking stops.
- `src/components/consent/cookie-consent.tsx`:
  - First-visit **banner** with equally-prominent **Accept optional / Reject optional / Manage preferences** (no dark pattern), link to Cookie Policy.
  - Reopenable **preferences dialog** (draft toggles; necessary shown on + disabled; Reject / Save).
  - `CookieSettingsTrigger` used by the footer and Privacy Center.
  - EN/AR via `tr()`, RTL-aware, keyboard-accessible (Radix Dialog + semantic buttons/labels), reduced-motion safe.
- Mounted **once** at the app root (`src/app/providers.tsx`) so it covers every surface (marketing, auth, authenticated app).

### Signup legal hierarchy (10B §1, spec §43)
- `src/features/auth/schemas.ts` — added `acceptMarketing: z.boolean()`; kept `acceptTerms: z.literal(true)`.
- `src/routes/register.tsx`:
  - `acceptTerms` now defaults **false** (was pre-checked `true` — a dark pattern) and must be explicitly checked.
  - **Privacy is an acknowledgement** (notice text + link), no longer bundled into the mandatory consent checkbox.
  - **Marketing** is a separate, **unchecked**, optional checkbox that never blocks registration.
  - On submit, records the accepted `TERMS_VERSION`/`PRIVACY_VERSION` + marketing choice locally (evidence-of-interaction).

### Legal & Privacy Center
- `src/routes/legal.index.tsx` — `/legal` hub grouping all documents (Core / AI & data / Payments / By audience) with a "Review" tag on draft docs + a Cookie Settings trigger.
- New document routes: `/legal/acceptable-use`, `/legal/ai-data-use`, `/legal/payments-refunds`, `/legal/payment-security`, `/legal/data-rights`, `/legal/security`, `/legal/provider-terms`, `/legal/business-terms`, `/legal/candidate-privacy`, `/legal/subprocessors`, `/legal/international-transfers`.
- `src/features/marketing/content.ts` — 11 new `legalDocuments` entries with honest, non-fabricated copy; `requiresLegalReview: true` where entity/provider/jurisdiction-dependent.
- `src/components/marketing/legal-page.tsx` — renders a **"Draft — requires legal review"** banner for those docs; retains the existing "not legal advice" disclaimer.

### Footer legal navigation (10B §18)
- `src/components/marketing/footer.tsx` — "Legal & Privacy" group: Legal Center, Terms, Privacy, Cookies, AI & Data Use, Payment & Refund Terms, Security, Data Rights + an inline **Cookie Settings** trigger. No dead links (all targets are real routes).

### Privacy Center (spec §17, 10B §4)
- `src/features/platform/settings-views.tsx` — `PrivacyConsentSection` added to the top of `/settings/privacy`:
  - **Cookie preferences** (shows current state + opens the CMP dialog).
  - **Marketing preferences** (bound to the consent store; separate from essential comms).
  - **Legal documents** quick links.
  - **Your data** — honest note that export/correction/deletion route through existing flows and the backend request pipeline is pending (no fake request UI).
- Kept existing profile-visibility, data/portfolio permissions, and delete-account (which already honestly states retained records).

### Point-of-action notices (spec §44, 10B §12/§46)
- `src/components/legal/point-of-action-notices.tsx` — `PaymentTermsNotice`, `PayoutNotice`, `AiUseNotice`.
- Wired `PaymentTermsNotice` into the funding checkout (`src/features/engagement/contract-checkout.tsx`) and `AiUseNotice` into `/dalel`.

### Currency (base = EGP)
- `src/config/currency.ts` — `BASE_CURRENCY = "EGP"`, `SUPPORTED_CURRENCIES`, ISO `CurrencyCode` type, `formatCurrency()` (locale-aware). No bare-symbol canonical values.
- Footer currency selector now defaults to **EGP** and lists EGP first.

### Placeholder registry (10B §43)
- `src/config/legal-placeholders.ts` — 17 mandatory legal facts, all **unset** (`null`), with `missingLegalPlaceholders()` / `isLegalConfigComplete()` so publication can be gated and nothing is published as a placeholder.

### i18n
- ~40 EN→AR phrases added for all new consent/legal/payment/signup copy (deduped against existing keys).

---

## REUSED (not rebuilt)
- `legalDocuments` content model + `LegalPage` renderer (extended, not replaced).
- `preferences-store` pattern (zustand + persist) as the template for the consent store.
- Existing `/legal/terms|privacy|cookies|community|payments` routes and content.
- Existing Privacy settings (visibility, data/portfolio permissions, delete-account) and the escrow funding checkout.
- Radix UI primitives (Dialog, Switch, Checkbox), i18n `tr()`, `formatMoney`.

## MODIFIED
- `register.tsx`, `schemas.ts` (signup hierarchy); `footer.tsx` (legal group + currency); `settings-views.tsx` (privacy center); `contract-checkout.tsx`, `dalel.tsx` (point-of-action notices); `legal-page.tsx` (review banner); `content.ts` (new docs); `providers.tsx`, `public-shell.tsx` (CMP mount); `nav-config.ts` (PublicPath).

## REMOVED
- The pre-checked (`true` default) Terms consent and the **bundling of Privacy into the Terms checkbox** at signup (replaced with the correct separated hierarchy). No other deletions.

---

## REQUIRES_LEGAL_REVIEW
Every new legal document is a **draft** and carries the review banner. Specifically unresolved until counsel + configuration:
- Legal entity, registered address, commercial registration, DPO identity/contact.
- Egypt (PDPL 151/2020 + ER 816/2025) licensing/permit + cross-border transfer obligations.
- Saudi PDPL controller obligations + transfer mechanism.
- Payment licensing / money-service structure; whether "escrow" is a lawful term (the funding flow currently uses "escrow" copy — flagged as a RISK below).
- Retention periods, named subprocessors, hosting regions, AI provider data terms.

## REQUIRES_BACKEND
(Full list with mapping in `LEGAL_PRIVACY_GAP_REPORT.md`.) Headline items **not** built this pass:
- Immutable server-side consent/acceptance records + policy version store + reacceptance.
- Jurisdiction rule engine; processing-activity register; legal-basis matrix.
- Data-subject rights workflow (access/export/deletion) + retention engine + legal holds.
- Processor registry + international-transfer register + vendor onboarding gate.
- Breach workflow with jurisdiction-aware clocks.
- Payments: real provider integration, webhook signature/idempotency, tokenization, chargebacks, FX engine, KYC/KYB, ledger-derived wallet balances.
- Admin legal + financial control towers; privacy audit log.
- Automated E2E tests (consent gating, rights, deletion, tenancy, policy update).

---

## SECURITY_RISKS (honest)
1. **Client-only consent.** Consent currently lives in `localStorage`. It is a real enforcement point for client-side SDK loading, but it is **not** the immutable server record the spec requires. Do not treat it as legal proof.
2. **"Escrow" terminology.** The funding checkout and its copy use "escrow"/"held in escrow". The spec says do **not** call it escrow until counsel confirms USAM can lawfully operate/describe it that way. Flagged for legal review; wording should move to "payment protection / held funds" if not confirmed.
3. **No analytics SDK present today** — which is why nothing loads pre-consent right now. The moment any analytics/marketing SDK is added, it MUST be gated via `isTrackingAllowed(...)`; there is no CI scanner enforcing this yet (spec §16).

## FINANCIAL_RISKS (honest)
1. Default build uses a **mock payment gateway**; real card handling, tokenization, 3DS, webhooks and idempotency are not implemented.
2. Wallet/ledger derivation, FX disclosure, chargebacks, KYC and payout-destination protection are backend gaps.
3. EGP is configured as the base currency on the frontend, but settlement/FX/base-reporting live in the (unbuilt) ledger layer.

## TEST_RESULTS
- `tsc --noEmit`: **PASS** (0 errors).
- `vite build` (production, node-server): **PASS**.
- Route existence for all new `/legal/*` + Privacy Center: **PASS** (regenerated route tree).
- Cookie gating logic: reviewed by construction (default-deny, version-gated). **Not** yet covered by an automated test or a live-browser run — see gap report §55/§37.
- Browser click-through, RTL/theme visual pass, and post-change screenshots: **NOT executed** in this environment.


---

# PHASE 2 UPDATE — Authoritative Backend (continuation)

Phase 1 delivered the frontend slice. Phase 2 built the authoritative Django backend behind it.
Full detail in `LEGAL_BACKEND_IMPLEMENTATION_STATUS.md`; registers/matrices in the dedicated docs.

**Headline:** backend `pytest` **179 passed / 0 failed** (23 new), flake8 clean, no migration
drift; frontend `tsc` + `vite build` still pass.

## Final report (prompt §46 format)

### FULLY IMPLEMENTED (model + migration + service + API + authz + audit + event + tests)
- Policy version engine — `apps/legal/models.py` (`PolicyVersion`), `services.publish_policy_version`, migration `legal/0001`, `GET /api/v1/legal/documents*`, event `legal.policy.published`, tests `test_publishing_new_version_supersedes_previous` + 2.
- Policy acceptance — `PolicyAcceptance`, `POST /legal/acceptances` (server-validated), event `legal.policy.accepted`, tests ×3.
- Consent engine — `ConsentRecord`, `/privacy/consents(+grant/withdraw)`, events `legal.consent.*`, tests ×2.
- Cookie preferences — `CookiePreference`, `GET/PUT /privacy/cookie-preferences`, tests ×2.
- Marketing preferences — `MarketingPreference` (+suppression), `GET/PUT /privacy/marketing-preferences`.
- Jurisdiction rule engine — `Jurisdiction`/`JurisdictionRuleSet`, `services.privacy_deadline_for`, seed, test ×1.
- Authorization — `apps/legal/permissions.py` (catalog-based, not is_staff=all).
- Privacy request / export / deletion-request lifecycle — `apps/legal` models + services + `/privacy/requests`, `/privacy/export`, `/account/deletion-request(+cancel)`, events `privacy.*`, tests ×4.
- Finance base currency EGP — `settings.BASE_CURRENCY`, `finance/models.base_currency()`, migration `finance/0002`, tests ×2.
- Refund policy versioning + refund workflow + ledger posting + idempotency — `apps/finance/governance.py`, events `finance.refund.*`, tests ×2.
- Chargeback internal workflow + compensating ledger — `governance.transition_chargeback`, tests ×2.
- FX foundations — `ExchangeRate`/`FXQuote`/`Conversion`, `governance.convert`, tests ×2.
- Payment webhook idempotency — `PaymentWebhookEvent`, `governance.ingest_webhook`, test ×1.
- Frontend ↔ backend sync — `src/services/legal.ts`, `src/lib/consent/consent-sync.ts`, signup authoritative acceptance.

### PARTIALLY IMPLEMENTED (internal; working record/lifecycle, deeper execution pending)
- Privacy request fulfillment execution (cross-domain data discovery/erasure/export packaging).
- Retention executor + scheduled job (rules + hold-override done; standalone evaluator pending).
- Processor activation guard API, data-transfer approval gate API, breach transition service
  (models + admin + state fields done).
- Payout bank-destination-change cooldown/notification flow (step-up already gated).

### EXTERNAL BLOCKER (not internal stubs)
- Live payment provider credentials + webhook signing secret (Stripe/Paymob) — mock gateway active.
- Live FX rate feed — conversions run on stored/entered rates.
- External KYC/KYB provider adapter.

### REQUIRES LEGAL REVIEW
- All policy wording (13/15 flagged), EG/SA privacy-request deadlines + transfer permits, retention
  durations, regulatory authorization references, DPO identity, refund-percentage business rules,
  "escrow" terminology (still present in the funding checkout UI — rename to payment protection /
  held funds unless counsel confirms).

### FAILED TESTS
- None. 179 passed / 0 failed.

### SECURITY / DATA-PRIVACY RISKS
- Consent is now server-authoritative, but the frontend still works offline on the local cache;
  ensure production sets `VITE_USE_REAL_API` so the backend records are actually written.
- Cross-domain deletion/export execution is not yet implemented — a deletion request does not yet
  erase data across all domains (it records the workflow + grace period correctly).

### FINANCIAL RISKS
- No live payment/FX/KYC provider; mock gateway. Do not process real money until a provider passes
  the `Processor`/`PaymentProviderConfig` review + webhook signing is configured.

### PRODUCTION BLOCKERS
- Legal wording + entity/DPO/jurisdiction configuration (counsel).
- Payment/FX/KYC provider selection + credentials + review.
- Retention/export/deletion execution jobs.
- Live browser E2E + HTTPS verification (`LEGAL_PRIVACY_E2E_TEST_REPORT.md`).

**No claim of legal compliance or "100% secure" is made.**
