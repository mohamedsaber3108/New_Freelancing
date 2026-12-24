# Tasks: Honest site and errors

- [ ] 1. Tests that fail today for status, risk, success message and guest pages. _Req 1, 2_
- [ ] 2. Public status endpoint and page on real checks. _Req 1.1, 1.2_
- [ ] 3. Remove invented risk, zero ratings and Emerging rank. _Req 1.3, 1.5_
- [ ] 4. Real success handling in the shared section page. _Req 1.4_
- [ ] 5. Guest guard with safe return address, public parts of trust and support. _Req 2.1, 2.2_
- [ ] 6. Error map in ar and en. _Req 2.3_
- [ ] 7. Empty-market states and filter-aware suggestions. _Req 3_
- [ ] 8. Cookie notice and header on small screens, with screenshots at 360, 390 and 430 px. _Req 4_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 1.1` prints OK for every PR of this step.
