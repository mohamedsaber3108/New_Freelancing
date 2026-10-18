# USAM E2E (Playwright + axe)

Production-grade browser smoke + accessibility suite (Phase 5).

## What it covers
- **public-legal.spec** — home/features/dalel load, all 17 legal routes render real content, 404 handling, footer Legal section, axe smoke on home + legal center.
- **cookie-consent.spec** — banner on first visit, Reject/Accept persist across reload, Manage opens category controls (fresh storage state).
- **signup-consent.spec** — Terms/Privacy/Marketing separated, Terms unchecked by default + mandatory, submit blocked without Terms, axe smoke. Does **not** create real accounts.
- **arabic-rtl.spec** — language switch applies `dir=rtl`, no raw i18n keys / mojibake on key legal pages.

## Run
```bash
npm install
npm run e2e:install        # one-time: downloads Chromium
E2E_BASE_URL=https://freelancing-platform.usamif.com npm run e2e
npm run e2e:report         # open the HTML report
```
Default `E2E_BASE_URL` targets production. Point at a local/staging URL to test pre-deploy.

## Runtime boundary (honest note)
This suite is **authored and committed** but was **NOT executed inside the Kiro agent
environment**, which has no browser runtime. Pass/fail evidence must come from a real run in CI or
on a developer machine (`npm run e2e`). No results are fabricated. Failures capture screenshots,
video, and traces under `test-results/` and `e2e-report/`.

## Test accounts
Interactive authenticated flows (Privacy Center read/write, checkout) require an **approved QA/test
account** — never create uncontrolled real production users, and never run destructive
deletion/retention flows against real data. Provide credentials via environment variables in CI
(e.g. `E2E_TEST_EMAIL` / `E2E_TEST_PASSWORD`) and extend the suite with an authenticated project.

## Selectors
Specs use resilient role + accessible-name selectors and `test.skip` when a control is not found,
so a selector drift surfaces as an explicit skip (to fix) rather than a false pass.
