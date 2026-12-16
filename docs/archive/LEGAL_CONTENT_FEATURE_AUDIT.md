# Legal Content → Product Behavior Audit

Per spec 11 §30 / 11C §22: every material policy claim is checked against the actual
implementation. "Aspirational" behavior is not published as current fact. Legend: **MATCH** =
the product behaves as the policy states; **PARTIAL** = partially true (noted); **CONFIG/LEGAL**
= depends on configuration or counsel.

| Policy claim | Where stated | Behaviour check | Status |
|---|---|---|---|
| "You can accept, reject, or manage optional cookies" | Cookie Policy; cookie banner | `CookieConsent` banner exposes Accept/Reject/Manage with equal prominence; `useConsentStore` defaults optional categories to **denied** | **MATCH** |
| "Optional technologies stay off until you allow them" | Cookie Policy; AI&Data | `useConsentStore.allows()`/`isTrackingAllowed()` return false until an explicit, current-version grant. No optional analytics/marketing SDK is bundled today (`COOKIE_TRACKING_TECHNOLOGY_REGISTER.md`), so nothing loads pre-consent | **MATCH** |
| "You can change cookie choices later" | Cookie Preferences | `CookieSettingsTrigger` in footer + Privacy Center reopens the dialog; `withdraw()` resets to pre-decision state | **MATCH** |
| "You can download your data" | Privacy Notice; Data Rights | `POST /api/v1/privacy/export` → `enforcement.execute_export` builds an `ExportArtifact`; `GET /privacy/export/{id}/download` (owner-only, expiry). Tests `test_export_*` | **MATCH** |
| "You can delete your account" | Privacy Notice; Data Rights | `POST /api/v1/account/deletion-request` → workflow record; `enforcement.orchestrate_account_deletion` (hold-aware, deactivates, per-domain events). Per-domain erasure consumers PARTIAL | **PARTIAL** |
| "Some records (financial/legal) are retained after deletion" | Account deletion copy; Data Rights | `DELETION_MATRIX`: ledger/invoices/payments/refunds/audit/contracts = `RETAIN_RESTRICTED` (never deleted); `DELETION_DOMAIN_MATRIX.md` | **MATCH** |
| "You can withdraw a consent" | Data Rights | `POST /privacy/consents/{purpose}/withdraw` → `services.withdraw_consent` (status WITHDRAWN, record preserved). Test `test_consent_grant_then_withdraw_preserves_record` | **MATCH** |
| "Marketing is optional; turning it off keeps essential messages" | Marketing prefs; signup | `MarketingPreference` separate from service comms; signup marketing checkbox default off, never blocks signup | **MATCH** |
| "Card data is handled by the payment provider; USAM stores only tokens/last4" | Payment & Card Security | Repo-wide grep for `card_number/pan/cvv/cvc/security_code/bank_password/track_data` = **no matches** (`PAYMENT_PROVIDER_SECURITY_AUDIT.md`). `PaymentIntent` stores `gateway_ref` only | **MATCH** |
| "A payment is confirmed only after the provider + a verified webhook confirm it" | Payment & Card Security | `MockGateway`/`StripeGateway` + `PaymentWebhookEvent` idempotency; frontend success screen is not the source of truth. Live signing secret = EXTERNAL | **MATCH** (mock) |
| "Refunds are governed by the current refund policy / recorded with the transaction" | Terms; Payment-Refund | `RefundCase.policy_version` FK (version at purchase); `governance.evaluate_refund` applies THAT version, not today's. Test `test_refund_uses_policy_version_stored_on_case` | **MATCH** |
| "Refund outcomes: full / partial / credit / no refund" | Payment-Refund | `RefundDecision.outcome` enum includes all; `governance.DEFAULT_RULES` by engagement state | **MATCH** (percentages = business review) |
| "Funds are reserved and released against accepted work" | Payment-Refund; Payment Security | Ledger `fund_escrow` + release on milestone acceptance (`apps/trust/engines.py`). **"Escrow" user-facing wording** flagged `ESCROW_TERMINOLOGY_AUDIT.md` | **PARTIAL / LEGAL** |
| "AI outputs may be imperfect; facts come from USAM systems" | AI & Data Use; Dalel notice | Deterministic default provider; `AiUseNotice` on `/dalel`; matching facts resolved server-side | **MATCH** |
| "AI does not autonomously sign contracts/release money" | AI & Data Use | `permissions_catalog.AGENT_APPROVAL_REQUIRED` lists payment/contract/payout actions as human-approval-required | **MATCH** |
| "Response deadlines depend on jurisdiction" | Data Rights | `JurisdictionRuleSet.privacy_request_deadline_days`; `services.privacy_deadline_for` returns None when unset (no fabricated number). Values = LEGAL review | **MATCH (engine) / LEGAL (values)** |
| "Breach notification follows applicable deadlines" | Security | `governance.calculate_notification_deadlines` reads `JurisdictionRuleSet`; flags `deadline_review_required` when unset | **MATCH (engine) / LEGAL (values)** |
| "Subprocessors are listed once verified" | Subprocessors | `Processor` registry lists none until review complete; page lists none | **MATCH** |

## Mismatches / to resolve
- **"Escrow" user-facing wording** vs. unconfirmed regulated-escrow status → `ESCROW_TERMINOLOGY_AUDIT.md` (LEGAL_REVIEW_REQUIRED; copy-only change pending counsel).
- **Account deletion** states retained records correctly, but the per-domain *erasure/anonymization consumers* are not yet implemented (events emitted + auditable). The deletion copy is accurate about retained records; it should not imply instantaneous full erasure of all other data until the consumers ship.
- **Legal-fact placeholders** (entity name, site URL in Payment Security intro) are bracketed and flagged REQUIRES CONFIGURATION — must be set before publication (`check_legal_config` guards this).

No aspirational behavior is published as current fact beyond the two PARTIAL items above, both explicitly flagged.
