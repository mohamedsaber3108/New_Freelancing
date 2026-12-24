# Tasks: Currency and markets

- [ ] 1. Fix money formatting and add tests for 2.99, 99, 1690, ar and en. _Req 2.1_
- [ ] 2. Market quote service with the no-EGP-derivation test. _Req 1_
- [ ] 3. Rounding table and property test (2% limit). _Req 2.3_
- [ ] 4. Rate storage, adapter, daily job, stale and jump guards, staff alert. _Req 4.1, 1.3_
- [ ] 5. Country choice, mismatch flow and change limit. _Req 3_
- [ ] 6. Tax rows, Egypt active, others inactive, tax line at checkout. _Req 5_
- [ ] 7. Connect the currency select, "about" wording, USD beside local price. _Req 2.2_
- [ ] 8. Admin pins with expiry (UI in Spec 19). _Req 4.2_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 2.3` prints OK for every PR of this step.
