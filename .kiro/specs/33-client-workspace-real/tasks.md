# Tasks: Client workspace real

- [ ] 1. Access tests with two clients and an organisation. _Req 5_
- [ ] 2. Home endpoint with a query-count test. _Req 1_
- [ ] 3. Client home and new-client state, ar and en. _Req 1_
- [ ] 4. Requests and projects lists with filters and paging. _Req 2.1_
- [ ] 5. Matches for a request with reasons. _Req 2.2_
- [ ] 6. Retainers, private pool and settings. _Req 2.3, 2.4_
- [ ] 7. Redirect duplicated browse pages. _Req 3_
- [ ] 8. Business pages on the same parts, remove what has no backend. _Req 4_
- [ ] 9. Update the route matrix and retire the empty endpoint. _Req 1, 4_
- [ ] 10. E2E: a client posts a request, reads a proposal, funds and accepts a milestone from the home page. _Req 1, 2_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 1.3` prints OK for every PR of this step.
