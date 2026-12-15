# Cookie & Tracking Technology Register

Honest, code-grounded inventory of client-side storage/tracking technologies in use.

## Method
Audited the frontend source (`src/`) for cookies, `localStorage`/`sessionStorage` keys, and
third-party SDKs (analytics, session replay, error monitoring, chat, ads, A/B testing, payment,
embedded media).

## Finding: no optional tracking SDKs are present today
There is **no** analytics, marketing, session-replay, ad-pixel, A/B, or chat SDK bundled in the
frontend. Therefore nothing optional loads before consent today. This is the safe baseline; the
moment such an SDK is added it MUST be gated by `isTrackingAllowed(category)`
(`src/lib/consent/consent-store.ts`) and registered below.

## Client storage in use (strictly necessary / functional)

| Key | Type | Category | Purpose | Consent gated |
|---|---|---|---|---|
| `usam-cookie-consent` | localStorage | Strictly necessary | Stores the user's own cookie decision (the CMP state of record client-side) | No (the consent record itself) |
| `platform-preferences` | localStorage | Functional | Locale + theme (zustand persist) | Functional |
| `platform-auth` | localStorage | Strictly necessary | Auth session state (zustand persist) | No (auth) |
| JWT access/refresh | memory / auth store | Strictly necessary | Authentication | No |

## Categories (enforced in code)
`necessary` (always on), `functional`, `analytics`, `marketing` — see
`src/lib/consent/consent-store.ts` (`OPTIONAL_CATEGORIES`, default **deny**, version-gated).

## Backend persistence
Authenticated cookie choices persist to `CookiePreference` (`apps/legal/models.py`) via
`PUT /api/v1/privacy/cookie-preferences`, mirrored into `cookie_*` `ConsentRecord` rows.

## Deployment gate (spec §16) — PARTIAL
A CI scanner that fails the build when a new optional SDK is added without a registry entry is
**not yet implemented**. Until it exists, this register must be updated manually whenever a
tracking technology is introduced, and the SDK must be gated via `isTrackingAllowed(...)`.
