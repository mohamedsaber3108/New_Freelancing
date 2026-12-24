# Tasks: Profile portfolio and badge

- [ ] 1. Specialty model, editor, per-specialty portfolio page. _Req 1_
- [ ] 2. Case study draft from acceptance, editor, client approval, publish. _Req 2_
- [ ] 3. Portfolio review and profile improvement engines with evals. _Req 3, 4_
- [ ] 4. Full translation with stale marks. _Req 5_
- [ ] 5. View counting, aggregates, privacy threshold and Max screen. _Req 6_
- [ ] 6. Tailored order on the proposal page. _Req 7_
- [ ] 7. Plan badge separate from trust badges. _Req 8_
- [ ] 8. Export, deletion and retention for all new data. _Req 6_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 3.2` prints OK for every PR of this step.
