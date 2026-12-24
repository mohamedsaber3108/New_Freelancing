# Tasks: Plan catalog and entitlements

- [ ] 1. Models, constraints, migration and seed from `catalog/plans.json`. _Req 1.1, 1.2_
- [ ] 2. Capability registry plus the coverage test. _Req 1.4, 2.1_
- [ ] 3. Entitlement service, cache and safe fallback. _Req 2_
- [ ] 4. Move existing callers (proposal quota, boost, custom address) without changing behaviour. _Req 4_
- [ ] 5. Draft, validate, publish and rollback services. _Req 1.3, 1.4_
- [ ] 6. Upgrade, downgrade, price snapshot and notice rules. _Req 3.1, 3.2, 3.3_
- [ ] 7. Hide-not-delete on downgrade, with a round-trip test. _Req 3.4_
- [ ] 8. External grant endpoint with signature, replay protection, flag off. _Req 5_
- [ ] 9. Shared PLAN_REQUIRED and LIMIT_REACHED component in ar and en. _Req 2.2_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 2.2` prints OK for every PR of this step.
