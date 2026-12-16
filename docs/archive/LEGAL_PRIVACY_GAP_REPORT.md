# USAM — Legal / Privacy / Financial Gap Report

Per-section status against `10_LEGAL_PRIVACY_CONSENT_MASTER_SPEC.md`, `10B_LEGAL_PRIVACY_UI_COPY_AND_IMPLEMENTATION_AUDIT.md`, and the financial/card/currency prompt.

**Legend:** `[✓]` implemented (this pass or already present) · `[~]` partial · `[+]` missing · `[B]` requires backend · `[L]` requires legal review/configuration · `[!]` unsafe/conflicting to fix.

> Reality check: this platform's **default build is frontend + mock adapter**. Most spec items are server-side engines. This pass delivered the **frontend consent/legal/currency slice**; the majority of the spec is correctly reported as `[B]` / `[L]`, not silently claimed done.

---

## Master Spec (file 10)

| § | Requirement | Status | Notes |
|---|---|---|---|
| 0 | Legal as end-to-end capability | `[~]` | Frontend capability delivered; data-inventory→audit chain is `[B]`. |
| 1 | Platform legal scope awareness | `[~]` | Documents cover the scope; capability/role-aware enforcement is `[B]`. |
| 2 | Egypt + Saudi regulatory baseline | `[L]` | Documents reference obligations; licensing/permit facts `[L]`. |
| 3 | JurisdictionResolver (server) | `[+][B]` | Not built. No IP-only logic added. |
| 4 | Data inventory | `[+][B]` | DATA_INVENTORY.md not generated (requires real field/table map). |
| 5 | Processing activity register | `[+][B]` | Not built. |
| 6 | Legal basis / consent matrix | `[~]` | Signup separates Terms/Privacy/marketing; full per-jurisdiction matrix `[B][L]`. |
| 7 | Consent record architecture (immutable) | `[~][B]` | Client-side versioned consent + terms-acceptance record exist; immutable server tables `[B]`. |
| 8 | Policy version management | `[~][B]` | `TERMS_VERSION`/`PRIVACY_VERSION` + per-doc `updated`; full version store + state machine `[B]`. |
| 9 | Required policy architecture / Legal Center | `[✓]` | `/legal` hub + all listed documents created. |
| 10 | Privacy Policy requirements | `[~][L]` | Draft sections present; must be generated from real facts/registry `[L]`. |
| 11 | Terms of Service requirements | `[~][L]` | Draft present; governing law/liability/entity `[L]`. |
| 12 | Provider/Freelancer Terms | `[✓][L]` | Draft page created; final wording `[L]`. |
| 13 | Business/Enterprise Terms | `[✓][L]` | Draft page created; DPA `[L]`. |
| 14 | Candidate/Job-seeker Privacy Notice | `[✓][L]` | Draft page created; employer-controller model `[B][L]`. |
| 15 | Cookie consent management system | `[✓]` | Real CMP with default-deny gating + versioning. |
| 16 | Cookie/SDK scanner & deploy gate | `[+][B]` | No CI scanner. No optional SDK currently present (so nothing loads pre-consent). |
| 17 | Privacy Center | `[~]` | Cookie/marketing/legal/visibility cards present; data-request pipeline `[B]`. |
| 18 | Data subject rights engine | `[+][B]` | Not built. |
| 19 | Data export | `[+][B]` | Not built. |
| 20 | Account deletion workflow (domain-aware) | `[~][B]` | UI explains retained records honestly; backend domain-aware deletion `[B]`. |
| 21 | Data retention engine | `[+][B]` | Not built. |
| 22 | Legal hold | `[+][B]` | Not built. |
| 23 | International transfer register | `[+][B][L]` | Draft public page only; register `[B]`. |
| 24 | Subprocessor registry | `[~][B][L]` | Draft public page lists none (honest); registry `[B]`. |
| 25 | Vendor onboarding gate | `[+][B]` | Not built. |
| 26–28 | AI/profiling governance | `[~][B]` | AI use notice + AI&Data page; provenance/feature logs/explanation API `[B]`. |
| 29 | Payments & financial data (IDs, no raw creds) | `[~][B][L]` | Spec documented; backend already separates ledger/IDs (prior work). Tokenization/raw-cred rules `[B][L]`. |
| 30 | KYC/KYB | `[+][B][L]` | Not built. |
| 31 | Communications separation | `[~]` | Marketing opt-in separated at signup + Privacy Center; full channel/notification matrix `[B]`. |
| 32 | Direct marketing EG/SA rule | `[~][L]` | Marketing off-by-default + separate; suppression lists `[B]`. |
| 33 | Security & breach workflow | `[+][B]` | Not built. |
| 34 | Age/minors | `[+][L]` | Not implemented; 18+ product default is a `[L]` decision. |
| 35 | UGC / IP | `[~][L]` | Acceptable-use + provider terms drafts; moderation/takedown `[B]`. |
| 36 | Profile visibility controls | `[✓]` | Already present (public/clients/private + search/earnings toggles). |
| 37 | Security logs & auth | `[~][B]` | Security centre exists (prior work); privacy-inventory mapping `[B]`. |
| 38 | Analytics separation | `[~][B]` | Categories modeled in CMP; `analytics_event_catalog` + field blocking `[B]`. |
| 39 | Data minimization | `[~]` | Honored in new copy/consent; systematic audit `[B]`. |
| 40 | DB requirements (privacy tables) | `[+][B]` | Not built. |
| 41 | API requirements (privacy endpoints) | `[+][B]` | Not built. |
| 42 | Front-end routes | `[✓]` | `/legal/*` + Privacy Center present; a few (e.g. `/settings/privacy/cookies`) use the dialog instead of a sub-route. |
| 43 | Registration/signup flow | `[✓]` | Correct hierarchy implemented. |
| 44 | Policy placement matrix | `[~]` | Footer/signup/cookie/AI/payment placements done; candidate/provider onboarding notices `[~]`. |
| 45 | Admin Legal Control Tower | `[+][B]` | Not built. |
| 46 | Policy update workflow | `[+][B]` | Not built. |
| 47 | Jurisdiction rule engine | `[+][B]` | Not built. |
| 48 | Licensing/permit registry | `[+][B][L]` | Not built. |
| 49 | DPO/privacy governance | `[+][L]` | Placeholders exist (null); real appointment `[L]`. |
| 50 | Audit & compliance logging | `[+][B]` | Not built. |
| 51 | Data lineage/provenance | `[+][B]` | Not built. |
| 52 | What to create (summary) | `[~]` | Frontend items done; engines `[B]`. |
| 53 | What to delete/remove | `[✓]` | Removed pre-checked/bundled consent at signup. Other anti-patterns not present. |
| 54 | What to modify | `[~]` | Signup/footer/privacy/AI/checkout modified; many flows `[B]`. |
| 55 | Verification tests | `[+][B]` | No automated E2E yet. |
| 56 | Gap analysis procedure | `[✓]` | This document. |
| 57 | Launch blockers | `[L]` | All legal/provider blockers remain open — see report. |
| 58–60 | Coder output / absolute rule | `[~]` | This + the implementation report delivered; data-inventory/register MDs `[B]`. |

---

## UI Copy & Audit (file 10B)

| § | Requirement | Status | Notes |
|---|---|---|---|
| 1 | Signup copy (EN/AR) | `[✓]` | Implemented with separated Terms/Privacy/marketing + AR phrases. |
| 2 | Cookie banner (EN/AR) | `[✓]` | Accept/Reject/Manage, equal prominence, AR. |
| 3 | Cookie preferences center | `[✓]` | Dialog with categories + descriptions, reopenable. |
| 4 | Privacy Center | `[~]` | Cards present; request history/data pipeline `[B]`. |
| 5 | Marketing preferences | `[~]` | Email-equivalent opt-in bound to store; per-channel + suppression `[B]`. |
| 6–7 | AI disclosure + sensitive-info warning | `[✓]` | AI use notice on /dalel + AI&Data page. Sensitive-info warning copy in AI&Data doc. |
| 8 | Talent matching explanation | `[~][B]` | Copy exists in docs; "Why this match?" UI + API `[B]`. |
| 9 | Candidate application notice | `[~]` | Candidate privacy page created; in-flow placement `[~]`. |
| 10 | Provider onboarding notice | `[~]` | Provider terms page created; in-flow placement `[~]`. |
| 11 | Profile visibility | `[✓]` | Present. |
| 12 | Payment/wallet notice | `[✓]` | PayoutNotice + payment-security page. |
| 13 | Account deletion copy | `[✓]` | Honest retained-records copy present. |
| 14 | Data export | `[+][B]` | Not built. |
| 15–16 | Privacy request types/confirmation | `[+][B]` | Not built (no hardcoded global deadline added). |
| 17 | Policy update notice | `[+][B]` | Material/non-material reacceptance `[B]`. |
| 18 | Footer legal navigation | `[✓]` | Implemented. |
| 19 | Login | `[~]` | Terms/Privacy reachable; new-version interstitial `[B]`. |
| 20 | OAuth first-login acceptance | `[+][B]` | Not built. |
| 21–25 | Upload / proof-of-work / messages / reviews / support notices | `[~][L]` | Covered in policy docs; per-surface inline notices `[~]`. |
| 26 | Security page copy (no false claims) | `[✓]` | Draft avoids "100% secure" etc. |
| 27 | Subprocessor page | `[✓][L]` | Lists none until verified (honest). |
| 28 | International transfer page | `[✓][L]` | Neutral copy, verified facts pending. |
| 29–30 | Marketing footer / notification separation | `[~][B]` | Principle honored; campaign infra `[B]`. |
| 31–34 | Admin consent/processor/policy/breach copy | `[+][B]` | Admin not built. |
| 35 | Placement audit (PASS/FAIL) | `[~]` | Footer/signup/cookie/AI/checkout = PASS; OAuth/candidate-inflow/admin = FAIL/`[B]`. |
| 36 | Coder implementation checklist | `[~]` | Frontend boxes ticked; backend/ops boxes `[B]`. |
| 37 | Release audit — browser level | `[+]` | NOT executed; must be run in a real browser before launch. |
| 38 | Release audit — user lifecycle | `[+][B]` | Requires backend + browser. |
| 39 | Release audit — policy update | `[+][B]` | Requires backend. |
| 40 | Release audit — data deletion | `[+][B]` | Requires backend. |
| 41 | Release audit — cross-border/processor | `[+][B][L]` | Requires registry. |
| 42 | Never make unverified claims | `[✓]` | New copy avoids forbidden claims. |
| 43 | Placeholder registry | `[✓]` | `legal-placeholders.ts` created, all unset. |
| 44 | Final coder instruction | `[~]` | Evidence provided honestly; backend proofs pending. |

---

## Financial / Card / Currency prompt

| Item | Status | Notes |
|---|---|---|
| Base currency EGP | `[✓]` | `src/config/currency.ts` `BASE_CURRENCY="EGP"`; footer default EGP. |
| ISO currency, no bare-symbol canonical | `[✓]` | `CurrencyCode` ISO type + `formatCurrency`. |
| Multi-currency readiness | `[~][B]` | Type supports EGP/SAR/AED/USD/EUR; settlement/wallet/display separation `[B]`. |
| FX engine + user disclosure | `[+][B]` | Not built; copy promises disclosure. |
| Money storage (minor units/decimal) | `[B]` | Ledger concern (backend). |
| Wallets derived from ledger | `[B]` | Backend. |
| Payment protection vs "escrow" terminology | `[!][L]` | **Checkout still says "escrow" — flag for legal; switch to "payment protection/held funds" if not confirmed.** |
| Payouts UX + masked destination | `[+][B]` | Backend. |
| Bank/payout change protection | `[+][B]` | Backend. |
| KYC/KYB | `[+][B][L]` | Backend. |
| Financial IDs separation | `[B]` | Backend (prior work separates ledger IDs). |
| Ledger as source of truth | `[B]` | Backend (double-entry ledger exists from prior work). |
| Chargebacks / payment disputes | `[+][B]` | Backend. |
| Card data rule (no raw PAN/CVV) | `[~][B][L]` | Documented in payment-security; enforced by provider-hosted fields `[B]`. |
| Payment provider abstraction | `[~][B]` | Backend gateway abstraction exists (mock/Stripe) from prior work; adapters for Paymob/Bank `[B]`. |
| Webhook security + idempotency | `[+][B]` | Backend. |
| Receipts & invoices | `[~][B]` | Finance routes exist; legal tax fields `[B][L]`. |
| Pricing disclosure (no hidden fees) | `[~]` | Checkout shows breakdown; copy added. |
| Point-of-action payment terms | `[✓]` | `PaymentTermsNotice` wired into checkout. |
| Session replay / analytics masking | `[+][B]` | No session-replay SDK present; masking policy `[B]` when added. |
| CSP for payment/analytics domains | `[+][B]` | Infra. |
| Admin financial control tower | `[+][B]` | Backend. |

---

## Top risks to resolve before any "ready" claim
1. `[!]` **"Escrow" wording** in the funding flow — legal confirmation or rename.
2. `[B]` Consent/acceptance has **no immutable server record** — client store is not legal proof.
3. `[B]` No data-subject-rights, retention, breach, processor, transfer, or admin engines.
4. `[B][L]` Payments: no real provider integration, webhooks, tokenization, KYC, chargebacks, FX.
5. `[+]` No automated E2E tests and **no live-browser release audit** has been run.
6. `[L]` All new legal documents are drafts pending counsel + real-entity/provider configuration.

Nothing in this pass should be read as "USAM is legally compliant" or "100% secure".


---

# PHASE 2 — Gaps now CLOSED (backend built)

The following were `[B]` (requires backend) in Phase 1 and are now implemented end-to-end
(model + migration + service + API + authz + audit + event + tests). Full evidence in
`LEGAL_BACKEND_IMPLEMENTATION_STATUS.md`.

| Phase-1 gap | New status | Evidence |
|---|---|---|
| §7 Immutable consent/acceptance records | **CLOSED** | `apps/legal` `ConsentRecord`/`PolicyAcceptance`; tests pass |
| §8 Policy version management | **CLOSED** | `PolicyVersion` lifecycle + `publish_policy_version` |
| §6 Legal-basis / consent matrix (per-purpose) | **CLOSED** | `ConsentPurpose` + separate records; `CONSENT_IMPLEMENTATION_MATRIX.md` |
| §4 Cookie preferences backend | **CLOSED** | `CookiePreference` + `/privacy/cookie-preferences` |
| §6/§32 Marketing preferences + suppression | **CLOSED** | `MarketingPreference.suppressed` |
| §47 Jurisdiction rule engine | **CLOSED** | `JurisdictionRuleSet` + resolver |
| §18 Privacy request engine | **CLOSED (lifecycle)** | `PrivacyRequest` + APIs; execution PARTIAL |
| §19 Data export (request + expiry) | **CLOSED (request)** | `DataExportRequest`; packaging PARTIAL |
| §20 Account deletion workflow + hold | **CLOSED (workflow)** | `AccountDeletionRequest`; erasure job PARTIAL |
| §22 Legal hold | **CLOSED** | `LegalHold` blocks deletion |
| EGP base currency (backend) | **CLOSED** | `settings.BASE_CURRENCY` + `base_currency()` |
| §28 Refund policy engine (versioned) | **CLOSED** | `RefundPolicy`/`RefundPolicyVersion` |
| §29 Refund → ledger + idempotency | **CLOSED** | `governance.execute_refund` |
| §30 Chargeback internal workflow | **CLOSED (internal)** | `governance.transition_chargeback` |
| §26 FX foundations | **CLOSED (internal)** | `ExchangeRate`/`FXQuote`/`Conversion` |
| §19/§28 Webhook idempotency | **CLOSED (internal)** | `PaymentWebhookEvent` + `ingest_webhook` |

## Still open after Phase 2
- `[~]` Retention executor + scheduled job; privacy-request fulfillment execution; export artifact
  packaging; cross-domain deletion erasure; processor/transfer activation-gate APIs; breach
  transition service. (Models + records exist; deeper execution pending — not external blockers.)
- `[EXTERNAL]` Live payment/FX/KYC provider credentials + webhook signing + rate feed.
- `[LEGAL]` All policy wording; EG/SA deadlines/permits; retention durations; DPO/entity;
  refund percentages; "escrow" terminology.
- `[!]` "Escrow" wording still in the funding checkout UI — rename unless counsel confirms.
- `[+]` Live browser E2E not executed (`LEGAL_PRIVACY_E2E_TEST_REPORT.md`).


---

# PHASE 3 — Further internal gaps now CLOSED

| Phase-2 "still open" item | New status | Evidence |
|---|---|---|
| Data export packaging/execution | **CLOSED** | `enforcement.execute_export` + `ExportArtifact` + download API; 9 tests |
| Deletion erasure execution | **CLOSED (orchestration)** | `enforcement.orchestrate_account_deletion` + `DELETION_DOMAIN_MATRIX.md`; per-domain consumers PARTIAL |
| Retention executor job | **CLOSED** | `enforcement.run_retention` + `usam.privacy.run_retention` + `RetentionExecution` |
| Processor activation-gate services | **CLOSED** | `governance.activate_processor` (gated); tests |
| Data-transfer workflow + block | **CLOSED** | `governance.*transfer*` + transfer-blocks-processor test |
| Breach transition service | **CLOSED** | `governance.transition_breach` + jurisdiction deadlines |
| Refund API / Chargeback API | **CLOSED** | `apps/finance/governance_views.py` + tests |
| Reconciliation foundation | **CLOSED** | `governance.reconcile` + models + tests |
| Mock provider determinism + webhook hardening | **CLOSED** | `MockGateway` + `ingest_webhook` + tests |
| Admin control tower | **CLOSED (Django admin)** | legal + finance admin registrations |
| Legal placeholder publication guard | **CLOSED** | `check_legal_config` management command |

## Still open after Phase 3
- `[~]` Per-domain deletion/retention CONSUMERS (events emitted); export object-store swap;
  payout destination-change flow; dedicated DRF admin APIs for processor/transfer/breach.
- `[EXTERNAL]` Live payment/FX/KYC provider credentials + webhook signing + rate feed.
- `[LEGAL]` Policy wording; EG/SA deadlines/permits; retention durations; refund %; DPO/entity;
  "escrow" user-facing terminology (`ESCROW_TERMINOLOGY_AUDIT.md`).
- `[+]` Browser E2E + accessibility pass — NOT runnable in this environment (no browser tool);
  runbook in `LEGAL_PRIVACY_E2E_TEST_REPORT.md`.
