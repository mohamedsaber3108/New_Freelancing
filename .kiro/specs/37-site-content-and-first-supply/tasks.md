# Tasks: Site content and first supply

- [ ] 1. Founding invitation, checklist and staff approval. _Req 1.1_
- [ ] 2. Category opening rule and "opening soon" state. _Req 1.2_
- [ ] 3. Field guide template and the first 3 guides. _Req 2.1_
- [ ] 4. For-freelancers and for-business pages on real screens. _Req 2.2, 2.3_
- [ ] 5. Public samples of contract, milestones and invoice. _Req 2.4_
- [ ] 6. Blog from the CMS with the first 12 articles. _Req 2.5_
- [ ] 7. Case study replacement flow. _Req 3_
- [ ] 8. Speed and search checks for all new pages. _Req 4_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 6.1` prints OK for every PR of this step.
