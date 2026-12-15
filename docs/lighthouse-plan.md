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

## Baseline (OBSERVED, one run per route on a shared dev host, so LCP is noisy)

| Route | LCP ms | CLS | Script bytes |
|---|---|---|---|
| / | 4364 | within 0.1 | 1,549,572 |
| /pricing | 15473 | within 0.1 | 1,501,226 |
| /how-it-works | 17348 | within 0.1 | 1,504,008 |
| /talent | 3593 | 0.113 | 1,564,730 |
| /services | 16261 | 0.187 | 1,564,715 |

Every route fails the script budget by a wide margin (the dev server sends no compression, so the
byte figure is larger than a CDN would serve; compressed size was not measured). Because of this the CI
job is report only (`continue-on-error`). Remove it once the baseline passes.

Next step (not done here): code-split heavy components (the baseline shows one shared bundle of about
1.5 MB), then re-measure with compression on and 3 runs.
