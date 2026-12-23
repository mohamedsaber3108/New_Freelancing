# Accessibility sweep results (Spec 14 task 6)

Run date: 2026-12-16 (UTC). Final run on `freelancing/integration-final` (the release candidate).

## What was run

- Tool: Playwright with `@axe-core/playwright`, tags `wcag2a` and `wcag2aa`, through `e2e/helpers/axe.ts`.
  A run fails on any `serious` or `critical` violation.
- Specs: `e2e/a11y-locales.spec.ts` (public pages) and `e2e/a11y-authenticated.spec.ts` (signed-in pages).
- Server: `NITRO_PRESET=node-server npm run build:dev` (mock transport, no `VITE_USE_REAL_API`), then `node .output/server/index.mjs` on port 4173.
- Browser: Chromium 1194 (`chrome-linux/chrome`), projects `desktop-chromium` and `mobile-chromium` (Pixel 7), 4 workers, trace off.
- Final result: 824 passed. Signed-in routes use the mock transport, so real-backend browser flows still need a staging pass.
- Command: `E2E_BASE_URL=http://127.0.0.1:4173 E2E_CHROMIUM_PATH=<chrome> npx playwright test e2e/a11y-locales.spec.ts e2e/a11y-authenticated.spec.ts --workers=4 --trace=off`

## Coverage

`scripts/a11y-routes.test.mjs` checks that every `real` or `partial` route in `docs/route-matrix.md` is matched by a path in
`e2e/helpers/public-routes.ts` or `e2e/helpers/authenticated-routes.ts`, or is listed in `SWEEP_EXCLUSIONS` with a reason.
Mock-status routes are swept too. Dynamic routes use ids seeded in `src/services/mocks` (for example `/talent/talent_1`,
`/client/requests/REQ-2041`). Hidden routes (error pages, OAuth callback, checkout success) are not swept.

Excluded (real routes that cannot render under the mock transport):

- `/sitemaps/$kind/$page`: server handler that returns XML.

Pages that render their shell but show the mock's "not found" view for some or all data: `/help/$slug`, `/pay/$token`,
`/freelancer/invoices`, `/business/approvals`, `/business/private-talent`, `/business/requests/$id`, `/business/spend`,
`/client/requests/$id`, `/enterprise/spend`, `/enterprise/talent-pools`. The sweep checks that rendered state.

## Result (OBSERVED)

First run found 49 failures out of 824 tests. Causes and fixes:

- `button-name` (critical, 40+ tests): the Columns and Export buttons in `src/components/ui/data-table.tsx` show only an icon below the `sm` breakpoint. Fixed with `aria-label`.
- `aria-valid-attr-value` (critical, `/discover`): `src/features/engagement/discovery-flow.tsx` uses Radix `Tabs` with no `TabsContent`, so `aria-controls` pointed at a missing element. Fixed by clearing `aria-controls` on those triggers.
- `color-contrast` (serious, `/search`): a sample taken while result cards were still fading in (the mock answers after 420 ms inside the page, after `networkidle`). Fixed in the spec by waiting 1200 ms before the motion-settle check. No colour token changed.

Final run on the fixed build: 824 of 824 passed, 0 serious or critical violations, no retries. The two crash routes below were then
removed from the sweep (they rendered Something went wrong), leaving 816 tests.

Re-run on branch `freelancing/verify-axe-full` (2026-12-16): `/freelancer/projects/$id` and `/contracts/$contractId` crashed
because `src/services/mocks/mock-adapter.ts` ignored the rest of the path. `/projects/prj_1/workspace` returned the legacy mock
project (no `files`, so the shared workspace panel read `.length` of undefined), and `/contracts/CTR-2210` returned the
contract list page (no `signatures`, so the legal contract panel called `.some` on undefined). These Spec 08 endpoints have
no mock records, so the mock now answers 404 for them, as the real API does for a missing record. The project page shows the
workspace not-found state and the contract page hides the legal panel, as `ContractPanel` already does on `not_found`.
Both routes are back in the sweep as `/freelancer/projects/prj_1` and `/contracts/CTR-2210`: 824 of 824 passed, no retries.

| Sweep | Paths | Tests (2 locales x 2 projects) |
|---|---|---|
| Public | 58 | 232 |
| Signed in | 148 (freelancer 48, business_owner 19, individual_client 45, enterprise_admin 15, platform_admin 21) | 592 |
| Total | 206 | 824 |

## Limits

- Only serious and critical impacts fail the run. Moderate and minor findings were not counted.
- Only the WCAG 2.0 A and AA rule tags were used, not 2.1 or 2.2 rules or best-practice rules.
- The signed-in sweep uses the mock transport with a seeded session, so it tests layout and markup, not live data.
- Automated checks do not replace a keyboard and screen reader pass.
