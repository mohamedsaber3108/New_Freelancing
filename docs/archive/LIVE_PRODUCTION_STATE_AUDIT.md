# USAM — Live Production State Audit

**Date:** 2026-10-18
**Host:** AWS EC2 (`/home/ubuntu/usam`, Docker Compose) · `https://freelancing-platform.usamif.com`
**Mode:** READ-ONLY audit. No production content, data, config, or payment mode was changed.

> **Verification honesty note.** Server results below were produced by read-only commands run in
> the operator's EC2 SSH session and relayed to me as terminal text; I treat them as accurate but
> did not access the host directly. Browser-interactive behaviour (clicks, visual RTL, mobile,
> focus traps) could not be driven from a shell and is marked accordingly — never claimed as
> runtime-verified.

---

## Version identity

| | Value |
|---|---|
| **CODE_DEPLOYED_SHA** | `0492079f9714d48f7c5957b04b3e88d5fef2c2ea` (server `DEPLOYED_SHA`; gap-closure release) |
| **LOCAL_HEAD_SHA** | `0492079f9714d48f7c5957b04b3e88d5fef2c2ea` (`0492079`) |
| **Prior deployed SHA** | `c9a0a80` (superseded by this release) |
| **Branch / working tree** | `main` / **clean** |
| **LIVE_CODE_MATCHES_RELEASE** | **YES** — deployed SHA equals local HEAD `0492079`; all executable code live. |

The live server is **not** a git repo (tarball deploy); identity is tracked via the `DEPLOYED_SHA`
marker, which matches the intended executable release.

---

## Per-item status

Legend: `VERIFIED_LIVE` (runtime, over public HTTPS) · `VERIFIED_SERVER_SIDE` (on-host command) ·
`VERIFIED_CODE_ONLY` (local source) · `NOT_VERIFIED` · `BLOCKED` · `MISMATCH`.

| # | Item | Status | Evidence |
|---|------|--------|----------|
| 1 | DEPLOYED_SHA | VERIFIED_SERVER_SIDE | `DEPLOYED_SHA` = `c9a0a80` |
| 2 | LOCAL_SHA | VERIFIED_CODE_ONLY | HEAD `e17f962` (docs-only ahead) |
| 3 | LIVE_CODE_MATCH | VERIFIED_SERVER_SIDE | diff `c9a0a80..e17f962` = 1 docs file only |
| 4 | WORKING_TREE_STATE | VERIFIED_CODE_ONLY | clean |
| 5 | CONTAINERS | VERIFIED_SERVER_SIDE | web/frontend/worker/beat created `2026-10-18T16:38`, **restarts=0**; db/redis/nginx healthy (base images, not rebuilt — correct) |
| 6 | MIGRATIONS | VERIFIED_SERVER_SIDE | legal 0001–0003 `[X]`, finance 0001–0003 `[X]`; `makemigrations --check` = No changes; `check` = 0 issues |
| 7 | DATABASE_SCHEMA | VERIFIED_SERVER_SIDE | 22 `legal_*` + 29 `finance_*` tables present (cover every model in the audit list) |
| 8 | BACKEND_API | VERIFIED_SERVER_SIDE | `legal/documents` 200; `/current` 200 for terms/privacy/cookie/payment_security/data_rights; unauth `privacy/*` = **401** (protected, not 500) |
| 9 | FRONTEND_REAL_API | VERIFIED_SERVER_SIDE | `http-transport` bundle present in public + SSR build; **no mock-adapter/mock-platform in server build** → real API baked `true` |
| 10 | LEGAL_ROUTES | VERIFIED_LIVE | 20 routes 200 over HTTPS (all `/legal/*`, `/settings/privacy`, smoke); nonexistent route → 404 |
| 11 | LEGAL_POLICY_VERSIONS | VERIFIED_SERVER_SIDE | 15 docs, all `published`, version `2026.06.01`, **0 public drafts** |
| 12 | LEGAL_PLACEHOLDERS | VERIFIED (mixed) | FE registry all `null` (renders no fake data); BE seed body keeps `[Your site / company name]` as EXPECTED_REVIEW_PLACEHOLDER |
| 13 | COOKIE_CONSENT | VERIFIED_CODE_ONLY | store/sync + API exist; **runtime click/persist NOT verified (browser needed)** |
| 14 | SIGNUP_TERMS | VERIFIED_CODE_ONLY | separate Terms/Privacy/marketing in schema; **runtime NOT verified** |
| 15 | PRIVACY_CENTER | VERIFIED (mixed) | `/settings/privacy` shell 200 live; backend privacy endpoints 401-protected; **interactive flows NOT verified** |
| 16 | BACKGROUND_JOBS | VERIFIED_SERVER_SIDE | worker ping OK (1 node); all 4 `usam.privacy.*` tasks registered; beat up, 0 restarts |
| 17 | PAYMENT_MODE | VERIFIED_SERVER_SIDE | `PAYMENT_GATEWAY=mock`, `STRIPE_KEY_SET=False`; `PaymentProviderConfig` rows = 0 (safe, no live provider) |
| 18 | BASE_CURRENCY | VERIFIED_SERVER_SIDE | running container `BASE_CURRENCY=EGP` |
| 19 | FINANCE_DOMAIN | VERIFIED_SERVER_SIDE | refund/chargeback/FX/reconciliation/provider tables live; **no mutable `user.balance` anti-pattern** (ledger-based) |
| 20 | PAYMENT_SECURITY | VERIFIED_SERVER_SIDE | no `card_number`/PAN/CVV/CVC/PIN/`sk_`/`whsec_` patterns in recent logs |
| 21 | CHECKOUT | VERIFIED_CODE_ONLY | EGP + legal links + payment-protection copy in source; **live checkout UI NOT runtime-verified** |
| 22 | ARABIC_RTL | VERIFIED_CODE_ONLY | i18n/RTL present in source; **live visual RTL NOT verified (browser needed)** |
| 23 | MOBILE | NOT_VERIFIED | requires responsive browser testing |
| 24 | ACCESSIBILITY | NOT_VERIFIED | requires keyboard/focus/AT testing; full WCAG NOT claimed |
| 25 | HTTPS | VERIFIED_LIVE | HTTP/2 200, HSTS `max-age=31536000; includeSubDomains`, HTTP→HTTPS 301, cert valid to **2026-12-17** |
| 26 | LOG_HEALTH | VERIFIED_SERVER_SIDE | web/worker/beat/frontend/nginx: 0 real errors (the 1 "web" hit = migration *name* containing "exception") |
| 27 | ENV_SAFETY | VERIFIED_SERVER_SIDE | `DEBUG=False`, `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`, ALLOWED_HOSTS correct, CORS limited to site origins (`CORS_ALLOW_ALL` unset) |
| 28 | BACKUP | VERIFIED_SERVER_SIDE | `~/usam-db-backup-20261018-162128.sql.gz` (49K, non-empty) taken pre-deploy |
| 29 | ROLLBACK | VERIFIED_SERVER_SIDE | DB backup + `docker-compose.yml.bak-*` + `.env.bak-*`; `pgdata` volume persists; procedure in `RELEASE_COMMIT_DEPLOY_REPORT.md` §6 |

---

## Legal placeholder classification (§10)

| Occurrence | Where | Classification |
|---|---|---|
| `[Your site / company name]`, `[your site URL]` | **backend** payment-security policy body (seeded draft baseline) | EXPECTED_REVIEW_PLACEHOLDER — published as review-pending; must be filled by counsel before go-live |
| `LEGAL_ENTITY_NAME`, `DPO_NAME`, `DPO_EMAIL`, + 14 keys | `src/config/legal-placeholders.ts`, all `null` | INTERNAL_ONLY — registry renders no value (never a bracket string) until configured |
| `REQUIRES CONFIGURATION` comment | `src/features/marketing/content.ts` | INTERNAL_ONLY — source comment, not shipped text |

**No ACCIDENTALLY_PUBLIC_PLACEHOLDER with fabricated company/DPO data was found.** The only
bracketed text served publicly is the backend policy baseline, intentionally flagged for review.

---

## "Escrow" terminology (§20)

User-facing `escrow` wording is live throughout the frontend (nav, checkout, finance views,
marketing, feature registry, auth shell, mock data). This matches `ESCROW_TERMINOLOGY_AUDIT.md`,
which flagged it **LEGAL_REVIEW_REQUIRED** and intentionally did **not** mass-rename it pending
counsel (candidate: "Payment Protection" / "Held Funds"). Reported, not changed.

---

## Legal source-of-truth split — RESOLVED (gap-closure release, 2026-10-18)

**Superseded:** the previously-documented split is eliminated. Deployed SHA is now
`0492079f9714d48f7c5957b04b3e88d5fef2c2ea`. The gap-closure release migrated the full legal
display content into the backend and rewired the pages to render from the published
`PolicyVersion` (static content kept only as a safe fallback). The backend is now authoritative
for displayed policy content AND acceptance/version/consent state.
`BACKEND_AUTHORITATIVE_LEGAL_DISPLAY = YES`. Only the legal **wording** finalization remains
`LEGAL_REVIEW_REQUIRED` (counsel). See `LIVE_LEGAL_INTEGRATION_MATRIX.md`.

### What else shipped in this release (all tested + deployed + server-verified)
- **Phase 9** `LegalEntityConfig` singleton + resolver + publication guard (migration legal 0004).
- **Phase 5** Playwright + axe E2E suite authored (`e2e/`), scripts wired — browser execution runs
  in CI/local, NOT in this environment (documented, not fabricated).
- **Phase 13** per-domain deletion consumers + open-obligation blocking gate + idempotency
  (`DeletionDomainExecution`, migration legal 0006).
- **Phase 14** `ExportStorageProvider` (inline default + S3 gated, safe fallback).
- **Phase 15** operator admin APIs under `/api/v1/legal/operator/` (`IsPrivacyAdmin`, 401-gated live).
- **Phase 16** payout destination-change safety (cooldown/confirm/guard; no raw bank creds;
  migration finance 0004).
- **Phase 18/19** neutral "Payment Protection" wording on key checkout/auth surfaces; registers refreshed.

Gates: backend **253 tests passed**, black/isort/flake8/check/makemigrations-check clean; frontend
tsc + build pass. Deploy verified live: 6+ HTTPS routes 200, legal API 200 with backend content
(payment_security `titleAr` + 4 sections + placeholder intact), operator API 401, Celery 1 node,
0 recent log errors, `DEBUG=False` / `PAYMENT_GATEWAY=mock` / `BASE_CURRENCY=EGP`, backend
containers recreated restarts=0. Pre-deploy DB backup `usam-db-backup-20261018-185531.sql.gz`.

---

## Browser-interactive verification (§11–§14, §20–§24) — PENDING HUMAN

These require a real browser and cannot be driven from a shell. **This agent did not and cannot
run them; no screenshots or pass/fail evidence are fabricated.** The table is to be filled by the
human operator running the script in `RELEASE_COMMIT_DEPLOY_REPORT.md` §12, against
`https://freelancing-platform.usamif.com` using a safe test account (no destructive deletion/
retention on real users).

| Check | Result | Evidence |
|-------|--------|----------|
| Cookie banner first-visit → Accept / Reject / Manage / withdrawal, persists on reload | PENDING | — |
| Signup: Terms + Privacy + Marketing separated; unchecked by default; cannot register without Terms; can without Marketing; acceptance stored server-side | PENDING | — |
| Terms re-acceptance interstitial on version bump; new acceptance stored, old retained | PENDING | — |
| Privacy Center (`/settings/privacy`) read/write: cookie + marketing prefs, requests, history, export request | PENDING | — |
| Checkout: EGP display; Payment Terms / Refund / Payment Security links; fees/total | PENDING | — |
| Arabic / RTL: nav, footer, legal, cookie UI, signup, Privacy Center, checkout, Dalel — `dir=rtl`, no clipping, no missing keys | PENDING | — |
| Mobile width: footer legal links, cookie dialog, signup, legal pages, Privacy Center, checkout | PENDING | — |
| Accessibility smoke: keyboard nav, focus visibility, cookie-dialog focus trap, Escape, checkbox labels, modal semantics | PENDING | — |

Until every row is PASS, these remain the gate holding `FINAL_RELEASE_STATUS` at
`DEPLOYED_WITH_KNOWN_BLOCKERS`.

---

## Final response (§32)

**1. Fully live (runtime-verified over HTTPS):** public site + 20 routes (200), legal pages,
HTTPS/HSTS/301, cert valid, 404 handling.

**2. Live but not runtime-verified:** cookie consent clicks, signup Terms flow, re-acceptance
interstitial, Privacy Center interactive flows, checkout UI, Arabic/RTL visual — all exist in the
deployed code and pass server-side checks, but need a human in a browser.

**3. Outdated:** nothing. Live code = release `c9a0a80`; local `e17f962` is docs-only ahead.

**4. Missing:** no git remote (commits local-only); filled legal entity/DPO config; live payment
provider (intentionally absent — mock mode).

**5. Partial:** Privacy Center (shell + protected API live, interactivity unverified); legal
content (published but review-pending placeholders).

**6. Blocked:** browser E2E / accessibility runtime (no browser automation here); legal finalisation
(counsel); git push (needs remote URL).

**7. Live/local mismatches:** none in executable code. Only `RELEASE_COMMIT_DEPLOY_REPORT.md`
differs (docs).

**8. Legal placeholders still public:** backend payment-security body `[Your site / company name]`
/ `[your site URL]` — EXPECTED review placeholder, must be filled before legal go-live.

**9. Test failures:** none. (Pre-deploy: 213 backend tests passed; live drift/system checks clean.)

**10. Server errors:** none. Log scan clean across all services.

**11. Security issues:** none found. `DEBUG=False`, secure cookies, scoped CORS, correct hosts,
mock payments, no secrets/PAN in logs, no committed secrets.

**12. Production blockers:** (a) legal content not legally final (placeholders + `0 = REQUIRES
LEGAL REVIEW` values); (b) browser-interactive + accessibility verification outstanding;
(c) "escrow" terminology pending counsel. Operational (non-blocking): no git remote.

**13. FINAL LIVE READINESS STATUS: `LIVE — TECHNICALLY CURRENT, LEGALLY & UX-VERIFICATION
PENDING`.** The intended executable release (`c9a0a80`) is fully deployed, current, consistent
across code/containers/DB/API/workers, and server-side verified. It is **not** cleared for public
legal go-live until the legal placeholders are filled by counsel and the browser-interactive +
accessibility checklist is completed by a human.
