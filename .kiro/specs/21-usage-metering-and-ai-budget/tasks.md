# Tasks: Usage metering and ai budget

- [ ] 1. Usage tables, reserve/commit/release, idempotency, two-thread test on Postgres. _Req 2.1_
- [ ] 2. Period opening, reset and Max carry-over with date tests. _Req 2.2, 2.3_
- [ ] 3. Plan cost scope and 80/100% behaviour. _Req 3_
- [ ] 4. Usage endpoint, meter component and messages in ar and en. _Req 4_
- [ ] 5. Staff cost view and alert. _Req 3.3_
- [ ] 6. Refund of units on error, timeout and budget refusal. _Req 1.2_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 3.1` prints OK for every PR of this step.
