# Policy Version Matrix

Backend model: `apps/legal/models.py` → `PolicyDocument` + `PolicyVersion` (immutable once
published; `content_hash`, lifecycle `draft→legal_review→approved→scheduled→published→superseded→archived`).
Seeded by `apps/legal/management/commands/seed_legal.py` (idempotent). Public API:
`GET /api/v1/legal/documents`, `/legal/documents/{type}/current`, `/legal/documents/{type}/versions/{version}`.

Seed version for every document: **2026.06.01** (status `published`). `frontend_key` maps to the
Phase-1 `legalDocuments` docKey used by the UI.

| Policy type (enum) | frontend_key | Seeded version | Requires legal review |
|---|---|---|---|
| `terms_of_service` | `terms` | 2026.06.01 | Yes |
| `privacy_policy` | `privacy` | 2026.06.01 | Yes |
| `cookie_policy` | `cookies` | 2026.06.01 | No |
| `acceptable_use` | `acceptable-use` | 2026.06.01 | Yes |
| `ai_data_use` | `ai-data-use` | 2026.06.01 | No |
| `payment_terms` | `payments` | 2026.06.01 | Yes |
| `refund_cancellation` | `payments-refunds` | 2026.06.01 | Yes |
| `payment_security` | `payment-security` | 2026.06.01 | Yes |
| `provider_terms` | `provider-terms` | 2026.06.01 | Yes |
| `business_terms` | `business-terms` | 2026.06.01 | Yes |
| `candidate_privacy` | `candidate-privacy` | 2026.06.01 | Yes |
| `data_rights` | `data-rights` | 2026.06.01 | Yes |
| `security` | `security` | 2026.06.01 | Yes |
| `subprocessors` | `subprocessors` | 2026.06.01 | Yes |
| `international_transfers` | `international-transfers` | 2026.06.01 | Yes |

**Immutability evidence:** `services.publish_policy_version` sets `content_hash` + `published_at`,
supersedes the previous published version, and the admin marks published versions read-only
(`admin.PolicyVersionAdmin.get_readonly_fields`). Tests: `test_publish_sets_hash_and_published_state`,
`test_publishing_new_version_supersedes_previous`.

**Acceptance evidence:** `PolicyAcceptance` (unique `user+version`), `POST /legal/acceptances`
validates the version is current server-side (409 on stale). Tests:
`test_acceptance_recorded_and_idempotent`, `test_acceptance_api_rejects_non_current_version`,
`test_acceptance_api_records_current`.

Final wording for every `Requires legal review = Yes` document is **REQUIRES LEGAL REVIEW**.


---

# PHASE 4 UPDATE
- Frontend legal pages now display **Version + Effective date + Last updated** (via `LegalPage`),
  and render EN/AR (`tr()` + per-doc `titleAr`/`introAr`; `payment-security` carries the
  user-provided Arabic intro). Evidence: `src/components/marketing/legal-page.tsx`,
  `src/features/marketing/content.ts`.
- **Reacceptance** is now a user-facing flow: `PolicyReacceptance` interstitial +
  `legalService.needsReacceptance` (current published version `reacceptanceRequired` && user has
  not accepted that version → blocking Accept dialog → `POST /legal/acceptances`). Never
  auto-accepts. Evidence: `src/components/consent/policy-reacceptance.tsx`.
- `payment-security` seed body updated with the configuration-placeholder intro (idempotent — does
  not re-publish the existing immutable version). New installs seed the new text; existing
  deployments publish a new version via admin.
