# Processor Register

Backend model: `apps/legal/models.py` → `Processor` with a review-gated activation state machine
`proposed → security_review → privacy_review → transfer_review → contract_review → approved →
active → suspended → terminated`, plus `dpa_status`, `security_review_status`,
`privacy_review_status`, `transfer_review_status`, `public_disclosure`. Admin:
`apps/legal/admin.py` `ProcessorAdmin`.

## Current entries
**None.** No processor is listed because none has completed review, and the register must not
list providers merely under consideration (spec §24/§27). The public `/legal/subprocessors`
page likewise lists none until verified.

## Activation gate (spec §25) — status
- Model + review-state fields + admin: **COMPLETE**.
- A service that refuses to set `status=active` while any required review is unresolved: **PARTIAL**
  (the state fields exist and admin editing is manual; a programmatic `activate_processor()` guard
  + API is pending — see gap report). No processor can be `active` without the reviews being
  recorded regardless.

## Known external providers to onboard here (EXTERNAL BLOCKER until contracted/reviewed)
These are the providers the platform *may* use once configured; they are **not** active and are
listed here only as the onboarding backlog, not as a disclosure:
- Payment: Stripe and/or Paymob (gated by `PaymentProviderConfig`, mock active today).
- Hosting / DB / cache: the deployment's cloud + Postgres + Redis (confirm regions).
- Email/SMS: not configured.
- AI: optional OpenAI-compatible LLM (deterministic provider active by default).

Each must pass security + privacy + transfer + contract review and be recorded as a `Processor`
row before production activation. **REQUIRES LEGAL/VENDOR REVIEW.**


---

# PHASE 3 UPDATE — Activation gates now COMPLETE
`apps/legal/governance.py`: `submit_for_security_review`, `approve_security_review`,
`approve_privacy_review`, `approve_transfer_review`, `approve_contract_review`,
`activate_processor` (fails if any review incomplete OR a required cross-border transfer is
unapproved), `suspend_processor`, `terminate_processor`. All audited. Django admin registered.
Tests: `tests/test_legal_governance.py::test_processor_cannot_activate_without_reviews`,
`test_processor_activates_after_all_reviews`,
`test_processor_requiring_transfer_blocked_without_approved_transfer`.
Dedicated DRF admin API (beyond Django admin) remains a thin PARTIAL add. Still no ACTIVE
processor (none has completed real review) — EXTERNAL/LEGAL review required per provider.
