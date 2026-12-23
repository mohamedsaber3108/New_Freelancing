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
  `CHROME_PATH=<chrome> npm run lhci`.

## Before and after (OBSERVED, local, 2026-12-15)

Measured on the same shared dev host with the repo's own config. No backend runs in this setup, so
pages that load data show their error state. "Before" is one run per route on `integration-wave5`.
"After" is the median of 3 runs on the final branch with this file's build settings.

| Route | LCP before | LCP after | Script bytes before | Script bytes after | CLS before | CLS after |
|---|---:|---:|---:|---:|---:|---:|
| / | 3163 ms | 1731 ms | 1,561,739 | 189,173 | 0.000 | 0.000 |
| /pricing | 14276 ms | 1615 ms | 1,513,007 | 182,634 | 0.000 | 0.000 |
| /how-it-works | 15244 ms | 1670 ms | 1,515,771 | 175,433 | 0.001 | 0.000 |
| /talent | 3136 ms | 1741 ms | 1,578,226 | 190,754 | 0.113 | 0.000 |
| /services | 15954 ms | 1631 ms | 1,578,211 | 190,739 | 0.187 | 0.000 |

Result: all five routes pass all three budgets. Script transferred bytes fell by about 88 percent.
LCP is below 2.5 s and CLS is zero on every route.

What changed:

1. `src/services/api-client.ts` loads the mock adapter with a dynamic import and reads
   `import.meta.env.VITE_USE_REAL_API` as a dotted name, so the bundler folds the switch. A real-API
   build no longer contains the mock adapter or its data.
2. `src/components/navigation/command-palette.tsx` keeps only the Ctrl/Cmd+K listener. The dialog
   (cmdk, nav maps, admin strings) loads on first use and stays mounted after it.
3. zod left the main bundle: `src/routes/search.tsx` validates its two search values by hand, and
   the contact and consultation schemas moved to `src/features/marketing/form-schemas.ts`, which
   only the page components import.
4. `PageHero` renders visible in the server HTML (`initial={false}`), so the largest paint no longer
   waits for hydration.
5. Public navigation, cookie controls, theme/motion controls, the quick assistant, tooltips and the
   discovery filter options load on demand. Marketing content and legal documents moved out of the
   shared chunk.
6. Lucide icons, Sentry, LiveKit and the OG image renderer stay in their own lazy chunks.

CI decision: the `lighthouse` job blocks the pull request. `scripts/bundle-split.test.mjs` and
`scripts/lighthouse-budget.test.mjs` keep the splitting rules and budget config from regressing.

## Baseline before this round (OBSERVED, one run per route on a shared dev host, so LCP is noisy)

| Route | LCP ms | CLS | Script bytes |
|---|---:|---|---:|
| / | 4364 | within 0.1 | 1,549,572 |
| /pricing | 15473 | within 0.1 | 1,515,008 |
| /how-it-works | 17348 | within 0.1 | 1,515,008 |
| /talent | 3593 | 0.113 | 1,578,211 |
| /services | 16261 | 0.187 | 1,564,715 |
