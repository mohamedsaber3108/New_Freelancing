# Accessibility sweep results (Spec 14 task 6)

Run date: 2026-12-16 (UTC). Run on branch `freelancing/test-axe-full-sweep` (from `freelancing/integration-wave6`).

## What was run

- Tool: Playwright with `@axe-core/playwright`, tags `wcag2a` and `wcag2aa`, through `e2e/helpers/axe.ts`.
  A run fails on any `serious` or `critical` violation.
- Specs: `e2e/a11y-locales.spec.ts` (public pages) and `e2e/a11y-authenticated.spec.ts` (signed-in pages).
- Server: `NITRO_PRESET=node-server npm run build:dev` (mock transport, no `VITE_USE_REAL_API`), then `node .output/server/index.mjs` on port 4173.
- Browser: Chromium 1194 (`chrome-linux/chrome`), projects `desktop-chromium` and `mobile-chromium` (Pixel 7), 6 workers.
- Command: `E2E_BASE_URL=http://127.0.0.1:4173 E2E_CHROMIUM_PATH=<chrome> npx playwright test e2e/a11y-locales.spec.ts e2e/a11y-authenticated.spec.ts --workers=6`

## Coverage

`scripts/a11y-routes.test.mjs` checks that every `real` or `partial` route in `docs/route-matrix.md` is matched by a path in
`e2e/helpers/public-routes.ts` or `e2e/helpers/authenticated-routes.ts`, or is listed in `SWEEP_EXCLUSIONS` with a reason.
Mock-status routes are swept too. Dynamic routes use ids seeded in `src/services/mocks` (for example `/talent/talent_1`,
`/client/requests/REQ-2041`). Hidden routes (error pages, OAuth callback, checkout success) are not swept.

Excluded (real routes that cannot render under the mock transport):

- `/sitemaps/$kind/$page`: server handler that returns XML.
- `/freelancer/projects/$id`: crashes under the mock (the mock project lacks a field the page reads).
- `/contracts/$contractId`: crashes under the mock (the mock contract lacks a field the page reads).

Pages that render their shell but show the mock's "not found" view for some or all data: `/help/$slug`, `/pay/$token`,
`/freelancer/invoices`, `/business/approvals`, `/business/private-talent`, `/business/requests/$id`, `/business/spend`,
`/client/requests/$id`, `/enterprise/spend`, `/enterprise/talent-pools`. The sweep checks that rendered state.

## Result (OBSERVED)

First run found 49 failures out of 824 tests. Causes and fixes:

- `button-name` (critical, 40+ tests): the Columns and Export buttons in `src/components/ui/data-table.tsx` show only an icon below the `sm` breakpoint. Fixed with `aria-label`.
- `aria-valid-attr-value` (critical, `/discover`): `src/features/engagement/discovery-flow.tsx` uses Radix `Tabs` with no `TabsContent`, so `aria-controls` pointed at a missing element. Fixed by clearing `aria-controls` on those triggers.
- `color-contrast` (serious, `/search`): a sample taken while result cards were still fading in (the mock answers after 420 ms inside the page, after `networkidle`). Fixed in the spec by waiting 1200 ms before the motion-settle check. No colour token changed.

Final run on the fixed build: 824 of 824 passed, 0 serious or critical violations, no retries. The two crash routes above were then
removed from the sweep (they rendered Something went wrong), leaving 816 tests.

| Sweep | Paths | Tests (2 locales x 2 projects) |
|---|---|---|
| Public | 58 | 232 |
| Signed in | 146 (freelancer 47, business_owner 19, individual_client 44, enterprise_admin 15, platform_admin 21) | 584 |
| Total | 204 | 816 |

## Limits

- Only serious and critical impacts fail the run. Moderate and minor findings were not counted.
- Only the WCAG 2.0 A and AA rule tags were used, not 2.1 or 2.2 rules or best-practice rules.
- The signed-in sweep uses the mock transport with a seeded session, so it tests layout and markup, not live data.
- Automated checks do not replace a keyboard and screen reader pass.
