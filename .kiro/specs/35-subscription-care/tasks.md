# Tasks: Subscription care

- [ ] 1. Value counter with a ledger-backed list. _Req 1_
- [ ] 2. Renewal notices with exact amounts, ar and en. _Req 2_
- [ ] 3. Pause and resume with date tests. _Req 3.1_
- [ ] 4. Cancel page with pause and one-tap cancel. _Req 3.2_
- [ ] 5. 14-day yearly refund through the existing refund path. _Req 4_
- [ ] 6. First-payment moment with frequency rule. _Req 5_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 5.2` prints OK for every PR of this step.
