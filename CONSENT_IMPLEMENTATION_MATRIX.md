# Consent Implementation Matrix

Backend model: `apps/legal/models.py` → `ConsentRecord` (one row per `user+purpose`,
status `granted|denied|withdrawn|expired`, history preserved on the same row). Services:
`apps/legal/services.py` `set_consent` / `withdraw_consent`. APIs: `GET /api/v1/privacy/consents`,
`POST /privacy/consents/{purpose}/grant`, `POST /privacy/consents/{purpose}/withdraw`.
Events: `legal.consent.granted|denied|withdrawn`.

Each purpose is a **separate record** — never one generic `accepted=true`.

| Purpose (enum) | How set | Default | Notes |
|---|---|---|---|
| `terms` | signup / acceptance API | denied | Mirrors `PolicyAcceptance` for terms |
| `privacy_notice` | signup acknowledgement | denied | Acknowledgement, not bundled consent |
| `cookie_functional` | cookie banner / preferences | denied | Mirrored from `CookiePreference.functional` |
| `cookie_analytics` | cookie banner / preferences | denied | Mirrored from `CookiePreference.analytics` |
| `cookie_marketing` | cookie banner / preferences | denied | Mirrored from `CookiePreference.marketing` |
| `marketing_email` | signup / marketing settings | denied | Separate opt-in; withdrawal → suppression |
| `marketing_sms` | marketing settings | denied | Channel-specific |
| `marketing_push` | marketing settings | denied | Channel-specific |
| `ai_processing` | contextual (reserved) | denied | Reserved for AI-specific consent where required |

**Separation guarantees (spec §6/§44):** Terms acceptance, privacy acknowledgement, cookie
consent, and marketing consent are distinct records/flows. Cookie categories mirror into
`cookie_*` consent records via `save_cookie_preferences`; marketing channels mirror into
`marketing_*` via `save_marketing_preferences`.

**History + isolation evidence:** withdrawal updates the same record (status + `withdrawn_at`),
never deletes it (`test_consent_grant_then_withdraw_preserves_record`). A user can only read
their own consents (`test_user_cannot_read_another_users_consents`).

**Frontend sync:** `src/lib/consent/consent-sync.ts` reconciles the local store with the backend
on authentication (server-wins-if-decided, else migrate-local-up) and pushes subsequent changes.
The local Zustand store is a UI cache; the backend is the source of truth.


---

# PHASE 4 UPDATE
- **Terms reacceptance** closes the consent lifecycle for material policy updates: the frontend
  detects a required reacceptance of the current published Terms version and blocks with an
  explicit Accept interstitial that records an authoritative backend `PolicyAcceptance`
  (`method=interstitial`). No silent/auto acceptance. Evidence:
  `src/components/consent/policy-reacceptance.tsx`, `src/services/legal.ts::needsReacceptance`.
- Signup still records the authoritative acceptance server-side (`register.tsx` → `/legal/acceptances`).
- Separation unchanged: Terms acceptance vs Privacy notice vs cookie consent vs marketing consent
  remain distinct records.
