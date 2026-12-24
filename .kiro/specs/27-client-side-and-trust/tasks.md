# Tasks: Client side and trust

- [ ] 1. Change order model, API, UI, ledger-safe milestone creation. _Req 2_
- [ ] 2. Scope guard engine with evals, private suggestions. _Req 2_
- [ ] 3. Brief translator with voice input. _Req 1_
- [ ] 4. Client and freelancer commitment figures with minimum sample. _Req 3_
- [ ] 5. Trial milestone, available now, urgent. _Req 4.1, 4.2_
- [ ] 6. Six ready packages as content (owner approves prices). _Req 4.3_
- [ ] 7. Pre-delivery checks and next-step card. _Req 5_
- [ ] 8. Neutral dispute summary shown to both sides. _Req 6_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 6.2` prints OK for every PR of this step.
