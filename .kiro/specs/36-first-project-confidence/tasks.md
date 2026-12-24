# Tasks: First project confidence

- [ ] 1. Working agreement form and contract attachment. _Req 2_
- [ ] 2. Question-based review mapped to the current criteria. _Req 3_
- [ ] 3. Client guide cards and prepared note. _Req 4_
- [ ] 4. Personal invitations with monthly limit. _Req 5_
- [ ] 5. Guarantee policy, staff screen and texts, flag off. _Req 1_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 6.3` prints OK for every PR of this step.
