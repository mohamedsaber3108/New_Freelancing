# Lighthouse CI (spec 14 task 7)

Built: `@lhci/cli` 0.16.1 (dev), `lighthouserc.json`, `npm run lhci`, and the `lighthouse` job in
`.github/workflows/frontend-ci.yml` (uploads `.lighthouseci` as an artifact).

- Routes: `/`, `/pricing`, `/how-it-works`, `/talent`, `/services`; 3 runs each; mobile form factor
  with Lighthouse's default simulated 4G throttling.
- Budgets (requirement 4.1): LCP at most 2500 ms (median), CLS at most 0.1 (median), script size at
  most 200 KB per route (`resource-summary:script:size`, 204800 bytes, measured as transferred bytes).
- Server: the default build targets Cloudflare (a worker module that does not listen on a port, and
  `vite preview` fails with it). The job builds with `NITRO_PRESET=node-server` and lhci starts
  `node .output/server/index.mjs` on 127.0.0.1:4173.
- Local run: `npm run build` with `NITRO_PRESET=node-server VITE_USE_REAL_API=true`, then
  `CHROME_PATH=<chrome> npx lhci autorun`.

## Before and after (OBSERVED, local, 2026-12-15)

Measured on the same shared dev host with the repo's own config: `NITRO_PRESET=node-server
VITE_USE_REAL_API=true npx vite build`, then `npx lhci autorun` (mobile, simulated 4G). No backend runs
in this setup, so pages that load data show their error state. "Before" is one run per route on the
branch base (`integration-wave5`). "After" is the median of 3 runs on this branch. Script bytes are
what Lighthouse counts (`resource-summary:script:size`); this server sends no compression, so
"gzip" is the same files compressed with gzip level 6 (what a CDN would send, computed here, not measured on the wire).

| Route | LCP before | LCP after | Script bytes before | Script bytes after | Script gzip after | CLS before | CLS after |
|---|---|---|---|---|---|---|---|
| / | 3163 ms | 3219 ms | 1,561,739 | 1,172,144 | 368,993 | 0.00 | 0.001 |
| /pricing | 14276 ms | 3086 ms | 1,513,007 | 1,122,864 | 351,827 | 0.00 | 0.000 |
| /how-it-works | 15244 ms | 3068 ms | 1,515,771 | 1,125,657 | 352,814 | 0.00 | 0.001 |
| /talent | 3136 ms | 3067 ms | 1,578,226 | 1,200,329 | 379,244 | 0.113 | 0.113 |
| /services | 15954 ms | 14503 ms | 1,578,211 | 1,200,316 | 379,220 | 0.187 | 0.187 |

Result: script bytes fell by 23 to 25 percent, LCP on `/pricing` and `/how-it-works` fell from about 14 s to 3.1 s.
The budgets are still not met: LCP is above 2500 ms on every route, script size is about 1.1 MB raw
(about 350 KB gzip) against a 200 KB budget, and `/talent` and `/services` fail CLS.

What changed:

1. `src/services/api-client.ts` loads the mock adapter with a dynamic import and reads
   `import.meta.env.VITE_USE_REAL_API` as a dotted name, so the bundler folds the switch. A real-API
   build no longer contains the mock adapter or its data (the `api-client` chunk went from 359 KB to 131 KB;
   the 200 KB `mock-adapter` chunk is gone from the output).
2. `src/components/navigation/command-palette.tsx` keeps only the Ctrl/Cmd+K listener. The dialog
   (cmdk, nav maps, admin strings, about 100 KB) loads on first use and stays mounted after it.
3. zod left the main bundle (about 80 KB): `src/routes/search.tsx` validates its two search values by hand,
   and the contact and consultation schemas moved to `src/features/marketing/form-schemas.ts`,
   which only the page components import.
4. `PageHero` renders visible in the server HTML (`initial={false}`). Before, the hero started at
   opacity 0, so the largest paint waited for the whole bundle to load and hydrate.

The main chunk went from 700 KB to 533 KB (react-dom 175 KB, router 63 KB, sonner 34 KB,
marketing content 24 KB).

What still blocks the budget (each is a larger change, not done here):

- React, the router and hydration need about 350 KB raw before any page code. A 200 KB budget on a
  server-rendered React app needs partial hydration or a lighter router.
- `src/i18n/phrases.ts` (55 KB) is in the shared chunk for English users. It could load only for Arabic,
  but `tr()` is synchronous, so that needs a loading state.
- `sonner` (34 KB) is in the main chunk because `toast()` is called from many features.
- `/services` and `/talent` show an error state here because no backend runs; the cookie banner is then the
  largest paint (14.5 s on `/services`, element render delay), and a web font swap shifts the error
  block (CLS 0.11 to 0.19). The CLS needs fallback font metrics (`size-adjust`) or preloaded fonts.

CI decision: the `lighthouse` job stays report only (`continue-on-error: true`), because the budgets are
not met. `scripts/bundle-split.test.mjs` keeps the splitting rules above from regressing. Make the job
blocking when a run passes all three budgets.

## Baseline before this round (OBSERVED, one run per route on a shared dev host, so LCP is noisy)

| Route | LCP ms | CLS | Script bytes |
|---|---|---|---|
| / | 4364 | within 0.1 | 1,549,572 |
| /pricing | 15473 | within 0.1 | 1,501,226 |
| /how-it-works | 17348 | within 0.1 | 1,504,008 |
| /talent | 3593 | 0.113 | 1,564,730 |
| /services | 16261 | 0.187 | 1,564,715 |
