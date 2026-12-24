# Tasks: Pricing page and upgrade moments

- [ ] 1. Public endpoint with cache and query-count test. _Req 1.2_
- [ ] 2. Freelancer and client tabs, cards, table, mobile view, ar and en. _Req 1_
- [ ] 3. Home page section. _Req 1.1_
- [ ] 4. Terms block, FAQ and sources test. _Req 2, 1.5_
- [ ] 5. Upgrade prompts with frequency rules. _Req 3_
- [ ] 6. My plan page and cancel flow. _Req 4_
- [ ] 7. Structured data, hreflang, Lighthouse and axe checks. _Req 5_
- [ ] 8. E2E in ar and en, mobile and desktop: Egypt sees 99, India sees a converted dollar price, US sees 2.99. _Req 1, 5_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 5.1` prints OK for every PR of this step.
