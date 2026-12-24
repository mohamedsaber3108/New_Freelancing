# Tasks: Admin plan control

- [ ] 1. Permissions, endpoints and validation errors keyed by field. _Req 1.1, 3.1, 3.3_
- [ ] 2. Prices and features tabs with inline limits, order and ar/en text. _Req 1.1_
- [ ] 3. Preview, diff, affected count, publish and restore. _Req 2_
- [ ] 4. Maker/checker rule with the single-staff path. _Req 3.2_
- [ ] 5. Coupons, user grants and country pins. _Req 1.1, 1.2_
- [ ] 6. Results tab from real rows, empty states when there is no data. _Req 4_
- [ ] 7. Move four env flags to switches and add plan and percentage audiences. _Req 5_
- [ ] 8. E2E: change 2 to 3, publish, see 3 on `/pricing` and in the entitlement API, restore. _Req 1, 2_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 2.4` prints OK for every PR of this step.
