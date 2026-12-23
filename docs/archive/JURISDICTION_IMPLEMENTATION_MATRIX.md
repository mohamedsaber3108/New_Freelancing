# Jurisdiction Implementation Matrix

Backend models: `apps/legal/models.py` → `Jurisdiction` + `JurisdictionRuleSet` (versioned,
configurable). Resolver helpers: `apps/legal/services.py` `active_rule_set(code)`,
`privacy_deadline_for(code)`. Seed: `seed_legal` (idempotent). Rules are **configuration, not
code** — no `if country == "EG"` scattered in business logic.

**Design rule:** legal VALUES that need counsel are stored as `0`/unset with explicit
`review_notes`. The engine works; the numbers are **REQUIRES LEGAL REVIEW** until confirmed.

| Field | EG (2026.09) | SA (2026.09) | Status |
|---|---|---|---|
| `marketing_prior_consent_required` | true | true | Implemented |
| `cookie_optional_requires_consent` | true | true | Implemented |
| `cross_border_permit_review_required` | true | true | Implemented |
| `minimum_age` | 18 | 18 | Product default (review) |
| `breach_authority_notification_hours` | 72 | 72 | From spec snapshot — confirm with counsel |
| `breach_subject_notification_days` | 3 | 0 (unset) | REQUIRES LEGAL REVIEW |
| `privacy_request_deadline_days` | 0 (unset) | 0 (unset) | REQUIRES LEGAL REVIEW |
| `review_notes` | PDPL 151/2020 + ER 816/2025 licensing/transfer review | PDPL + Implementing Regs + Transfer Reg | — |

**Resolution evidence:** `test_jurisdiction_deadline_resolution` (returns configured days;
returns `None` for unknown jurisdiction — never fabricated). `test_privacy_request_deadline_from_jurisdiction`
(a request in a jurisdiction with a configured deadline gets a `due_at`).

**Future jurisdictions:** add a `Jurisdiction` + `JurisdictionRuleSet` row — no code change. GCC /
MENA / Africa / Global rule packs can be seeded the same way.

**Deadlines consumed by:** `create_privacy_request` (privacy deadline), breach workflow fields
(authority/subject notification clocks). These read the rule set rather than hardcoded constants.
