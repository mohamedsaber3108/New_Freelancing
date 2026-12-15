# Lighthouse CI plan (spec 14, task 7) - not implemented

`@lhci/cli` is not in `node_modules` and installing packages was out of scope, so no Lighthouse config or CI job was added.

Plan for the PR that may add the dependency:

1. Add `@lhci/cli` as a dev dependency (check its publish date against the 7-day rule).
2. Serve a production build locally. The build uses the Cloudflare preset, so `vite preview` does not work here; use `npx wrangler --cwd .output dev --ip 127.0.0.1` or `vite dev --host 127.0.0.1` for a first pass.
3. `lighthouserc.json`: five public routes (`/`, `/pricing`, `/how-it-works`, `/talent`, `/services`), 3 runs each, mobile preset with 4G throttling.
4. Assertions from requirements 4.1: `largest-contentful-paint` max 2500 ms, `cumulative-layout-shift` max 0.1, and a `resource-summary:script:size` budget of 200 KB per route (gzip).
5. Run in the frontend CI job after `vite build`; start as report-only until the baseline is known.
6. Lazy-load heavy components (editor, charts, video) only after the baseline shows which routes exceed the budget.
