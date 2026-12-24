# Tasks: Honest site and errors

- [x] 1. Tests that fail today for status, risk, success message and guest pages. _Req 1, 2_ Test: `backend/tests/test_honest_site.py`, `scripts/no-fixed-state.test.mjs`, `scripts/guest-guard.test.mjs`.
- [x] 2. Public status endpoint and page on real checks. _Req 1.1, 1.2_ Test: `test_a_guest_reads_the_status_and_unproven_parts_are_unknown`.
- [x] 3. Remove invented risk, zero ratings and Emerging rank. _Req 1.3, 1.5_ Test: `test_opportunities_carry_no_invented_risk_or_zero_history`, `test_growth_rank_is_empty_until_it_is_computed`.
- [x] 4. Real success handling in the shared section page. _Req 1.4_ Test: `no success message that does not wait for the server`; the server sends no such action, so the button is not shown.
- [x] 5. Guest guard with safe return address, public parts of trust and support. _Req 2.1, 2.2_ Test: `e2e/guest-and-status.spec.ts`.
- [x] 6. Error map in ar and en. _Req 2.3_ Test: `scripts/guest-guard.test.mjs`.
- [x] 7. Empty-market states and filter-aware suggestions. _Req 3_ Test: `src/features/discovery/discovery-page.tsx` (`OpeningMarket`).
- [x] 8. Cookie notice and header on small screens, with screenshots at 360, 390 and 430 px. _Req 4_ Test: `e2e/guest-and-status.spec.ts` at 360, 390 and 430 px.

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 1.1` prints OK for every PR of this step.
