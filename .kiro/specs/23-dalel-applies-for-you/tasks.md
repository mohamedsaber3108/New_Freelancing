# Tasks: Dalel applies for you

- [ ] 1. Extract one send service from the view with no behaviour change. _Req 2_
- [ ] 2. ApplyRule model, screen and validation. _Req 1_
- [ ] 3. Pipeline from the event with idempotency. _Req 1, 3_
- [ ] 4. Code checks for price, claims, contact data and duplicates. _Req 2.1, 3.4_
- [ ] 5. Two versions, choice and comparison. _Req 3.3_
- [ ] 6. Request cap and reserved places, with tests. _Req 4_
- [ ] 7. Auto mode with unlock, pause and daily limit, plus the kill switch in admin flags. _Req 1.2_
- [ ] 8. Client label and complaint button. _Req 2.2_
- [ ] 9. E2E: approve each, auto inside rules, blocked below the lowest price. _Req 1, 2_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 4.2` prints OK for every PR of this step.
