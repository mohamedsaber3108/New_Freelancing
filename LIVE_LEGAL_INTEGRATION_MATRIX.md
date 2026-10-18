# USAM — Live Legal Integration Matrix

**Date:** 2026-10-18
**Deployed executable SHA:** `c9a0a8029a00e0ba4e109c137dabcfef75d0ede2`
**Decision of record:** Option A — do **not** rewire legal display pages to the backend API yet.

---

## SPLIT SOURCE OF TRUTH (must stay documented until legal bodies are production-ready)

The legal system's source of truth is **deliberately split**. This is NOT yet a
"backend source of truth" for everything, and must not be described as such.

| Concern | Source of truth | Status |
|---|---|---|
| Policy **acceptance** records (user × policy × version × timestamp × method) | **Backend** (`apps.legal`, `PolicyAcceptance`) | LIVE_SERVER_VERIFIED |
| Policy **version tracking** (type, version, status, effective/published, reacceptance flag, immutability, history) | **Backend** (`PolicyDocument` → `PolicyVersion`) | LIVE_SERVER_VERIFIED |
| **Re-acceptance** decisioning (needs-reacceptance, record new acceptance) | **Backend** (`legalService.needsReacceptance/accept`) | LIVE_CODE_ONLY (runtime browser-pending) |
| **Cookie preferences** (authenticated) | **Backend** (`privacyService.*CookiePreferences`) | LIVE_CODE_ONLY |
| **Marketing preferences** | **Backend** (`privacyService.*MarketingPreferences`) | LIVE_CODE_ONLY |
| **Consent** grant/withdraw | **Backend** (`privacyService.grant/withdrawConsent`) | LIVE_CODE_ONLY |
| **Privacy requests / export / deletion** | **Backend** (`privacyService.*`) | LIVE_CODE_ONLY |
| **Displayed full policy TEXT** on `/legal/*` pages | **Frontend static content** (`src/features/marketing/content.ts` → `legalDocuments`, rendered by `LegalPage`) | **LEGAL_REVIEW_REQUIRED (temporary)** |

**In one line:** acceptance/version/consent/preference STATE is backend-authoritative; the
full policy BODY shown on the pages is static frontend content TEMPORARILY.

---

## Dedicated blocker item

### Backend-authoritative legal display content
**Status: `BLOCKED_BY_LEGAL_CONTENT`**

Why not switched now: the backend `PolicyVersion` bodies are thin seeded draft baselines
(e.g. payment-security is a few sentences containing `[Your site / company name]` /
`[your site URL]`). The current frontend static pages are richer, multi-section documents.
Switching display to the API today would be a **regression** and would surface raw placeholder
brackets directly in page bodies. The static pages are therefore retained, each showing a visible
"Draft — requires legal review" banner.

**Prerequisites to switch display pages to the API (all required):**
1. Full policy bodies authored in the backend for every policy type (not stub baselines).
2. English content reviewed.
3. Arabic content reviewed / **certified** where legally required (not just machine-translated).
4. All placeholders resolved with verified values (`LEGAL_ENTITY_NAME`, `DPO_NAME`, `DPO_EMAIL`,
   `[Your site / company name]`, `[your site URL]`, registered address, registrations).
5. Version + effective/published dates finalized per policy.
6. Counsel approval recorded.

Only after all six are met should `LegalPage` / `legal.index` be rewired to render from
`legalService.currentVersion(...)` (with the static copy demoted to fallback). That is a
code change for a **future** phase and is out of scope now.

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
