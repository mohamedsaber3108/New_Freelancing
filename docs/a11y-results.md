# Accessibility sweep results (Spec 14 task 6)

Run date: 2026-12-15 (UTC). Run by the final frontend round on branch `freelancing/fix-final-frontend-a`.

## What was run

- Tool: Playwright with `@axe-core/playwright`, tags `wcag2a` and `wcag2aa`, through `e2e/helpers/axe.ts`.
  A run fails on any `serious` or `critical` violation.
- Specs: `e2e/a11y-locales.spec.ts` (public pages) and `e2e/a11y-authenticated.spec.ts` (signed-in pages).
- Server: `npx vite dev --host 127.0.0.1 --port 5391` on this branch, mock transport (no `VITE_USE_REAL_API`).
- Browser: Chromium 1194 (`chrome-linux/chrome`), project `desktop-chromium`, 2 workers.
- Command: `E2E_BASE_URL=http://127.0.0.1:5391 E2E_CHROMIUM_PATH=<chrome> npx playwright test e2e/a11y-locales.spec.ts e2e/a11y-authenticated.spec.ts --project=desktop-chromium --workers=2`

## Result (OBSERVED)

| Sweep | Locale | Pages | Passed | Serious or critical violations |
|---|---|---|---|---|
| Public | en | 28 | 28 | 0 |
| Public | ar (RTL) | 28 | 28 | 0 |
| Signed in | en | 20 | 20 | 0 |
| Signed in | ar (RTL) | 20 | 20 | 0 |
| Total | | 96 | 96 | 0 |

The sweep ran twice: first on the round's first commits (336 s), then again on the final code of this branch after the code-splitting changes (288 s, same 96 of 96, 0 violations). No test was retried, skipped or flaky. Nothing needed fixing, so no component changed for this task.

## Limits

- Only serious and critical impacts fail the run. Moderate and minor findings were not counted.
- Only the WCAG 2.0 A and AA rule tags were used, not 2.1 or 2.2 rules or best-practice rules.
- Desktop viewport only. The mobile project was not run.
- The signed-in sweep uses the mock transport with a seeded session, so it tests layout and markup, not live data.
- Automated checks do not replace a keyboard and screen reader pass.
