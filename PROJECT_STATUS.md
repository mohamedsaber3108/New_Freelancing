# USAM — Project Status & Handover

**Last updated:** 2026-10-18
**Branch:** `main` · **Local HEAD:** `d2cad18` · **Working tree:** clean
**Deployed executable SHA (production):** `0492079f9714d48f7c5957b04b3e88d5fef2c2ea`
**Production:** `https://freelancing-platform.usamif.com` — AWS EC2, Docker Compose, `/home/ubuntu/usam`

> Single source of truth for resuming this project. Status labels are used precisely:
> **DONE/LIVE** = implemented, tested, deployed, server-verified · **CODE-ONLY** = in the deployed
> code but runtime behaviour not browser-verified · **LEGAL_REVIEW_REQUIRED** = needs counsel/real
> facts · **EXTERNAL_BLOCKER** = needs an external account/credential/tool. Nothing here is an
> assumption presented as fact.

---

## 1. Project overview & architecture

USAM is an AI-routed marketplace for talent, services, solutions and outcomes (Egypt-first, EGP
base currency, full EN + AR/RTL).

- **Frontend:** TanStack Start + TanStack Router (`1.170.x`), React 19, Vite, Nitro SSR
  (`node-server` preset). File-based routes in `src/routes` (~176). Zustand state, TanStack Query
  over a service layer, Radix + Tailwind v4. Entry areas: `src/components`, `src/features`,
  `src/hooks`, `src/services`, `src/lib`, `src/i18n`, `src/navigation`.
- **Backend:** Django + DRF, `backend/apps/*` (14 apps). House conventions: `BaseModel` (UUID +
  timestamps), thin DRF `APIView` + `extend_schema` + envelope responses, services own business
  logic, `apps.core.audit`/`events` for audit + outbox events. Settings in
  `backend/config/settings/` (`base`/`development`/`test`). Celery workers + beat; Redis; Postgres.
- **Deploy:** tarball → `scp` → extract → `docker compose build --no-cache` → `up -d` → migrate →
  seed → nginx restart. HTTPS via nginx + Let's Encrypt (cert valid to 2026-12-17). CI:
  `.github/workflows/backend-ci.yml` (flake8/black/isort/pytest/spectacular, line length 100).

---

## 2. Completed features (DONE / LIVE unless noted)

### Legal / Privacy / Consent backend (`backend/apps/legal/`)
- Policy versioning (`PolicyDocument` → `PolicyVersion`, immutable published history),
  acceptance (`PolicyAcceptance`), consent (`ConsentRecord`), cookie/marketing preferences,
  jurisdiction rules, privacy requests, data export (`execute_export`/`ExportArtifact`),
  account-deletion orchestration, retention executor, legal holds, processor/transfer/breach
  governance. DRF APIs under `/api/v1/legal/*` and `/api/v1/privacy/*`.
- **Backend-authoritative legal display (Phase 2, LIVE):** full policy content migrated into
  `PolicyVersion` via `python manage.py seed_legal_content` (canonical source
  `backend/apps/legal/legal_content.json`, EN + AR, multi-section). Frontend `LegalPage` renders
  from the API via `src/hooks/use-legal-document.ts`, with the old static content
  (`src/features/marketing/content.ts` → `legalDocuments`) retained **only as a safe fallback**.
- **Legal entity config (Phase 9, LIVE):** `LegalEntityConfig` singleton +
  `services.get_legal_entity_config/legal_config_status/can_publish_final_legal_content` +
  `python manage.py check_legal_config`. Publication guard: content is not "final" until the
  config is complete AND `is_published=True`.
- **Per-domain deletion consumers (Phase 13, LIVE):** `backend/apps/legal/deletion_consumers.py`
  (sessions/marketing/ai-memory/ai-conversations/saved-items/reviews/identity),
  `has_open_obligations()` blocking gate, `DeletionDomainExecution` audit/idempotency rows,
  `orchestrate_account_deletion(..., dry_run=...)`. Retained finance/audit domains never deleted.
- **Export storage abstraction (Phase 14, LIVE):** `backend/apps/legal/export_storage.py` —
  `InlineStorageProvider` (default) + `S3StorageProvider` (gated, safe fallback to inline).
- **Operator admin APIs (Phase 15, LIVE):** `backend/apps/legal/operator_views.py` under
  `/api/v1/legal/operator/*`, gated by `IsPrivacyAdmin` (`compliance.manage`); privacy-request
  transitions validated by `services.transition_privacy_request` state machine.

### Finance (`backend/apps/finance/`)
- Ledger-based (double-entry) source of truth; refund/chargeback/FX/reconciliation governance;
  EGP base currency (`settings.BASE_CURRENCY`, `models.base_currency()` callable default);
  mock payment gateway default; webhook idempotency.
- **Payout destination-change safety (Phase 16, LIVE):** `backend/apps/finance/payout_safety.py`
  + `PayoutDestination` (provider token + masked display only — **no raw bank credentials**) +
  `PayoutDestinationChange` (cooldown → confirm, `payouts_allowed()` guard).

### Frontend
- Legal Center hub + 16 policy routes (`src/routes/legal.*.tsx`); footer "Legal & Privacy"
  section; cookie-consent CMP (`src/components/consent/`, `src/lib/consent/`); signup
  Terms/Privacy/marketing separation (`src/routes/register.tsx`); policy re-acceptance
  interstitial; point-of-action notices (`src/components/legal/point-of-action-notices.tsx`,
  wired into checkout + Dalel); feature catalog (`/features`); Privacy Center
  (`src/routes/settings.privacy.tsx`).
- EN/AR i18n + RTL, animated logo, EGP display.
- **Payment-protection wording (Phase 18, partial):** neutral "Payment Protection" wording applied
  to checkout index/success, service-customizer, auth-shell. Internal ledger codes unchanged.

### Testing / tooling
- **Backend: 253 tests passing** (pytest). black/isort/flake8/`manage.py check`/
  `makemigrations --check` all clean.
- **E2E (Phase 5):** Playwright + axe suite in `e2e/` + `playwright.config.ts` + `npm run e2e*`
  scripts. **Authored, NOT executed in this environment** (no browser runtime) — run in CI/local.

---

## 3. Current development status & exact last completed step

- **Exact last step:** committed `d2cad18` — documentation update of the matrices/reports for the
  gap-closure release. The preceding executable release `0492079` was built, tested
  (253 backend tests green), deployed to production, and **server-side verified live**.
- **Deployed vs local:** production runs `0492079`; local HEAD `d2cad18` is **one docs-only commit
  ahead** (no executable difference → no redeploy needed).
- The multi-phase "close all technically-solvable gaps" program (Phases 2, 5, 9, 13, 14, 15, 16,
  18/19) is **complete, deployed, and verified**. See `docs/archive/RELEASE_COMMIT_DEPLOY_REPORT.md` §13.

---

## 4. Pending tasks & remaining requirements

None are technical gaps — all remaining items need real-world/legal/external input:

### LEGAL_REVIEW_REQUIRED (needs counsel / verified company facts — never fabricate)
- Fill `LegalEntityConfig` (admin or data migration): `legal_entity_name`, `site_name`, `site_url`,
  `registered_address`, `legal_contact_email`, `privacy_contact_email`, `governing_law`,
  `primary_jurisdiction` (+ `dpo_name`/`dpo_email` if a DPO applies). Then set `is_published=True`.
- Resolve policy-body placeholders `[Your site / company name]` / `[your site URL]` (currently
  served verbatim and flagged as draft).
- Jurisdiction values left at `0 = REQUIRES LEGAL REVIEW` (deadlines/retention/breach clocks).
- Final "escrow" vs "Payment Protection" terminology decision (see `docs/archive/ESCROW_TERMINOLOGY_AUDIT.md`);
  remaining lower-visibility copy deferred to a single counsel-final pass.
- Certified Arabic legal wording (EN/AR present technically; not certified).

### EXTERNAL_BLOCKER (needs an external account/credential/tool)
- **Git remote** — no remote is configured; local commits only (see §6). Needs a repo URL.
- **Live payments** — `PAYMENT_GATEWAY=mock` by design; needs provider approval + credentials +
  webhook secret before any real money movement.
- **S3 export storage** — abstraction is live; needs a real bucket + credentials to activate
  (`EXPORT_STORAGE_BACKEND=s3`, `EXPORT_S3_BUCKET`, AWS creds).
- **Browser/mobile/accessibility E2E execution** — suite exists (`e2e/`); must be run in CI or on
  a machine with a browser (`npm run e2e:install && npm run e2e`). Not executed here.

---

## 5. Known issues / technical limitations / important decisions

- **Legal source-of-truth:** now backend-authoritative for displayed content (Phase 2 resolved the
  earlier split); static frontend content remains as fallback only. Content **wording** is still
  review-pending.
- **`seed_legal_content` versioning:** when content differs from an existing published version at
  the same `semantic_version`, it creates a new version with a content-hash suffix
  (e.g. `2026.06.01+c1de59af0`) to avoid the `uq_policy_version` unique-constraint collision — this
  was a real bug found and fixed mid-deploy (`0492079`). Immutable history preserved.
- **Deletion is a workflow, not a blind delete:** finance/audit/contract domains are
  RETAIN_RESTRICTED; legal holds and open obligations block completion.
- **No raw PAN/CVV/bank credentials** are stored; payout destinations hold provider tokens + masks.
- **Design decisions of record:** EGP base currency (non-destructive callable default); EC2/Docker
  deploy only (not Cloudflare/Vercel); mock payments until approval; keep internal ledger "escrow"
  identifiers while neutralising user-facing copy.

---

## 6. Git / GitHub status (IMPORTANT)

- **No git remote is configured** (`git remote -v` is empty; `main` has no upstream). A thorough
  history search (all config scopes, reflog, repo files, and the live server) found only
  placeholder URLs in helper scripts — never a real remote. The production server is deployed by
  **tarball, not `git pull`**, so deployment does not depend on a remote.
- **Consequence:** the "push to GitHub" handover step **cannot be completed** without a remote URL.
  Nothing was invented. All work is committed locally on `main` (clean tree).
- **To enable GitHub sync** (one-time, by the owner):
  ```bash
  git remote add origin <REPO_URL>
  git push -u origin main
  ```
  `scripts/push-to-remote.sh` is a convenience wrapper for this.

---

## 7. Key paths & documentation index

- Backend legal: `backend/apps/legal/` (`models.py`, `services.py`, `enforcement.py`,
  `governance.py`, `deletion_consumers.py`, `export_storage.py`, `operator_views.py`,
  `legal_content.json`, `management/commands/seed_legal*.py`, `management/commands/check_legal_config.py`).
- Backend finance: `backend/apps/finance/` (`models.py`, `governance.py`, `payout_safety.py`,
  `ledger.py`).
- Frontend legal: `src/components/marketing/legal-page.tsx`, `src/hooks/use-legal-document.ts`,
  `src/services/legal.ts`, `src/routes/legal.*.tsx`, `src/config/legal-placeholders.ts`.
- E2E: `e2e/`, `playwright.config.ts`, `e2e/README.md`.
- Reports/matrices (authoritative): `docs/archive/RELEASE_COMMIT_DEPLOY_REPORT.md` (§13 = latest release),
  `docs/archive/LIVE_PRODUCTION_STATE_AUDIT.md`, `docs/archive/LIVE_WEBSITE_FEATURE_MATRIX.md`,
  `docs/archive/LIVE_LEGAL_INTEGRATION_MATRIX.md`, `docs/archive/ESCROW_TERMINOLOGY_AUDIT.md`, `docs/archive/DELETION_DOMAIN_MATRIX.md`,
  `docs/archive/PRIVACY_REQUEST_IMPLEMENTATION_STATUS.md`, `docs/archive/FINANCIAL_SECURITY_IMPLEMENTATION_STATUS.md`,
  `docs/archive/USAM_FREELANCING_AUDIT.md`.

---

## 8. Environment notes for the next session

- **Backend tests/commands:** venv at `backend/.venv/`; `SECRET_KEY=ci-test-key` +
  `DJANGO_SETTINGS_MODULE=config.settings.test`; e.g.
  `backend/.venv/Scripts/python.exe -m pytest -q`.
- **Frontend gates:** `npx tsc --noEmit`; `NITRO_PRESET=node-server` then `npx vite build`.
- **Deploy from PC (Windows):** `scp`/`ssh` are available via Git for Windows at
  `C:\Program Files\Git\usr\bin\`. PEM at `C:\Users\moham\Desktop\Freelancing_Platform.pem`;
  server `ubuntu@16.171.254.49`. scp/ssh run from the PC window; `docker compose`/`migrate` run in
  the server SSH session.
- **Latest DB backup on server:** `~/usam-db-backup-20261018-185531.sql.gz`.

---

## 9. Recommended starting point for the next session

Do these in order:

1. **Configure the git remote and push** (owner provides the URL) — see §6. This is the biggest
   operational gap and unblocks source-control handover.
2. **Run the E2E suite** in CI or locally (`npm run e2e:install && E2E_BASE_URL=https://freelancing-platform.usamif.com npm run e2e`) to convert the browser/mobile/accessibility items from CODE-ONLY to verified, and fix any real defects it surfaces.
3. **Legal finalization with counsel:** fill `LegalEntityConfig`, resolve placeholders + jurisdiction
   values, decide the escrow/Payment-Protection term, certify Arabic text; then set
   `LegalEntityConfig.is_published=True` and re-run `seed_legal_content` with finalized bodies.
4. Only when a payment provider is approved: configure credentials/webhook secret and flip
   `PAYMENT_GATEWAY` — never before.

Do NOT redeploy for documentation-only commits. The production executable is `0492079`.
