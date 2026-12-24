# Tasks: Matching people trust

- [ ] 1. One scoring service with the current results as a baseline test. _Req 1_
- [ ] 2. Three answers with reasons in the feed and match pages. _Req 1_
- [ ] 3. Not-for-me and decline reasons with the monthly tip. _Req 2_
- [ ] 4. Places for new people with a deterministic test. _Req 3.1_
- [ ] 5. Anonymous evidence cards with consent. _Req 3.2_
- [ ] 6. Replay command and release rule. _Req 4.1_
- [ ] 7. Fairness report for staff. _Req 4.2_
- [ ] 8. Arabic trial with written results, no production change. _Req 5_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 3.4` prints OK for every PR of this step.
