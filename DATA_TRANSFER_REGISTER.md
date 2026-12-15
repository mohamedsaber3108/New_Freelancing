# Data Transfer Register

Backend model: `apps/legal/models.py` → `DataTransfer` (origin/destination country, processor FK,
data categories, sensitive flag, safeguard type, assessment reference, status
`proposed|approved|blocked`). Admin: `apps/legal/admin.py` `DataTransferAdmin`.

## Current entries
**None.** No cross-border transfer is recorded or approved. Actual processing/storage regions are
unknown until hosting + processors are confirmed, so nothing is asserted here (spec §23/§42).

## Gate (spec §17/§23) — status
- Model + admin: **COMPLETE**.
- `create_assessment` / `approve_assessment` / `block_transfer` services + the rule that a
  processor requiring an unapproved cross-border transfer cannot reach `active`: **PARTIAL**
  (models + status field exist; the programmatic gate is pending — see gap report).

## Jurisdiction linkage
`JurisdictionRuleSet.cross_border_permit_review_required` is `true` for EG and SA
(see `docs/archive/JURISDICTION_IMPLEMENTATION_MATRIX.md`). Egypt cross-border transfer permit/exception and
Saudi transfer mechanism are **REQUIRES LEGAL REVIEW**; no transfer may be approved until the
assessment is complete and counsel confirms the safeguard.


---

# PHASE 3 UPDATE — Workflow now COMPLETE
`apps/legal/governance.py`: `create_transfer`, `create_assessment`, `approve_assessment`
(marks transfer approved + audits + emits `privacy.transfer.approved`), `reject_assessment`,
`suspend_transfer`. Model `TransferAssessment` (migration `legal/0003`). Django admin registered.
**Transfer-blocks-processor-activation enforced**: a processor whose processing/storage countries
require cross-border review (per `JurisdictionRuleSet.cross_border_permit_review_required`) cannot
be activated without an approved `DataTransfer`. Test:
`tests/test_legal_governance.py::test_processor_requiring_transfer_blocked_without_approved_transfer`.
Still no APPROVED production transfer (regions/safeguards unknown) — LEGAL_REVIEW_REQUIRED.
