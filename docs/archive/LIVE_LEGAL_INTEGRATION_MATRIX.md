# USAM — Live Legal Integration Matrix

**Date:** 2026-10-18 (updated after Phase 2 backend-authoritative migration + deploy)
**Deployed executable SHA:** `0492079f9714d48f7c5957b04b3e88d5fef2c2ea`
**Decision of record:** Option A superseded — the backend-authoritative legal content migration
was completed and deployed (per the FINAL FULL PLATFORM command, Phase 2/7).

---

## SOURCE OF TRUTH — SPLIT NOW RESOLVED (backend-authoritative)

The technical source-of-truth split is **eliminated**. Legal display pages now render from the
backend `PolicyVersion` via `useLegalDocument`, with the former static content retained ONLY as a
safe fallback (never an empty page). Legal WORDING remains review-pending, but the system is now
`BACKEND_AUTHORITATIVE_LEGAL_DISPLAY = YES`.

| Concern | Source of truth | Status |
|---|---|---|
| Policy **acceptance** records | **Backend** (`PolicyAcceptance`) | LIVE_SERVER_VERIFIED |
| Policy **version tracking** (immutable history) | **Backend** (`PolicyDocument` → `PolicyVersion`) | LIVE_SERVER_VERIFIED |
| **Re-acceptance** decisioning | **Backend** (`legalService.needsReacceptance/accept`) | LIVE_CODE_ONLY (runtime browser-pending) |
| **Cookie / marketing / consent prefs** | **Backend** (`privacyService.*`) | LIVE_CODE_ONLY |
| **Privacy requests / export / deletion** | **Backend** (`privacyService.*` + enforcement) | LIVE_SERVER_VERIFIED |
| **Displayed full policy TEXT** on `/legal/*` | **Backend** (`PolicyVersion` via `useLegalDocument`); static = fallback only | **LIVE_SERVER_VERIFIED (content wording LEGAL_REVIEW_REQUIRED)** |

**In one line:** the backend is now authoritative for displayed policy content AND
acceptance/version/consent state. Only the legal WORDING finalization remains
`LEGAL_REVIEW_REQUIRED`.

**Deploy evidence (2026-10-18):** `seed_legal_content` published 15 versions; live API
`GET /api/v1/legal/documents/payment_security/current` returns `titleAr` present, 4 sections, and
the `[Your site / company name]` placeholder intact (not fabricated). `useLegalDocument` fetches
the current published version; the version tag is content-hash-suffixed (e.g. `2026.06.01+c…`) so
the richer Phase 2 content supersedes the prior thin seed without mutating immutable history.

---

## Dedicated item — RESOLVED (technical) / open (legal wording)

### Backend-authoritative legal display content
**Technical status: `BACKEND_AUTHORITATIVE_LEGAL_DISPLAY = YES` (done + deployed).**
**Legal-wording status: `LEGAL_REVIEW_REQUIRED` (unchanged — counsel-gated).**

What was done (Phase 2): the full display content was migrated into the backend
(`seed_legal_content` from canonical `backend/apps/legal/legal_content.json`) with EN + AR,
multi-section bodies, version/effective metadata and review flags preserved. `LegalPage` now
fetches the current published `PolicyVersion` through `useLegalDocument`; the static content is
retained ONLY as a safe fallback (so a transient API failure or an unseeded doc never yields an
empty page). The regression risk that justified deferral (thin backend bodies) is gone because the
backend bodies are now the richer, parity content.

**Still required before legal content is FINAL (counsel):**
1. English wording reviewed/approved per policy.
2. Arabic wording reviewed / **certified** where legally required.
3. Placeholders resolved via `LegalEntityConfig` (`LEGAL_ENTITY_NAME`, `DPO_NAME`, `DPO_EMAIL`,
   `[Your site / company name]`, `[your site URL]`, registered address, registrations).
4. Jurisdiction values (`0 = REQUIRES LEGAL REVIEW`) confirmed.
5. `LegalEntityConfig.is_published = True` once the above are set (publication guard).

These are legal/real-world inputs, not technical gaps.

---

## Per-policy display state

All 16 policies + hub are LIVE_VERIFIED for reachability (HTTP 200) and are linked from the
Legal Center. Display **content** for every policy is `LEGAL_REVIEW_REQUIRED` (static, draft-
banner shown). Backend `PolicyVersion` exists and is `published` (version `2026.06.01`) for 15
policy types — tracked/authoritative for acceptance, but not yet the display source.

| Policy type (backend) | Published version | Reacceptance | Display source | Display status |
|---|---|---|---|---|
| terms_of_service | 2026.06.01 | tracked | static | LEGAL_REVIEW_REQUIRED |
| privacy_policy | 2026.06.01 | tracked | static | LEGAL_REVIEW_REQUIRED |
| cookie_policy | 2026.06.01 | tracked | static | LEGAL_REVIEW_REQUIRED |
| acceptable_use | 2026.06.01 | tracked | static | LEGAL_REVIEW_REQUIRED |
| ai_data_use | 2026.06.01 | tracked | static | LEGAL_REVIEW_REQUIRED |
| data_rights | 2026.06.01 | tracked | static | LEGAL_REVIEW_REQUIRED |
| security | 2026.06.01 | tracked | static | LEGAL_REVIEW_REQUIRED |
| subprocessors | 2026.06.01 | tracked | static | LEGAL_REVIEW_REQUIRED |
| international_transfers | 2026.06.01 | tracked | static | LEGAL_REVIEW_REQUIRED |
| payment_terms | 2026.06.01 | tracked | static | LEGAL_REVIEW_REQUIRED |
| refund_cancellation | 2026.06.01 | tracked | static | LEGAL_REVIEW_REQUIRED |
| payment_security | 2026.06.01 | tracked | static (EN+AR intro) | LEGAL_REVIEW_REQUIRED |
| provider_terms | 2026.06.01 | tracked | static | LEGAL_REVIEW_REQUIRED |
| business_terms | 2026.06.01 | tracked | static | LEGAL_REVIEW_REQUIRED |
| candidate_privacy | 2026.06.01 | tracked | static | LEGAL_REVIEW_REQUIRED |
| community/content | — (frontend only) | n/a | static | LEGAL_REVIEW_REQUIRED |

---

## Legal placeholders (unchanged — not fabricated)

Per `LIVE_PRODUCTION_STATE_AUDIT.md` §10: frontend placeholder registry
(`src/config/legal-placeholders.ts`) is all `null` (renders no fake value); backend seed bodies
carry `[Your site / company name]` / `[your site URL]` as EXPECTED_REVIEW_PLACEHOLDER. No
ACCIDENTALLY_PUBLIC fabricated company/DPO data found. Escrow terminology pending counsel
(`ESCROW_TERMINOLOGY_AUDIT.md`). Jurisdiction values (`0 = REQUIRES LEGAL REVIEW`) pending counsel.
