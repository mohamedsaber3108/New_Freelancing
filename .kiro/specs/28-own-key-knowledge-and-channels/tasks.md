# Tasks: Own key knowledge and channels

- [ ] 1. Encrypted key storage, test call, remove, rotation command, leak tests. _Req 1_
- [ ] 2. Route calls by credential and skip unit counting correctly. _Req 1.2_
- [ ] 3. Help and policy knowledge index with source links and unanswered list. _Req 2.1_
- [ ] 4. Private user files in the index with deletion test. _Req 2.2_
- [ ] 5. Telegram link, alerts, approve/skip, stop. _Req 3.1_
- [ ] 6. promptfoo or the current eval runner in CI (choose one, do not keep both). _Req 4_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 4.3` prints OK for every PR of this step.
