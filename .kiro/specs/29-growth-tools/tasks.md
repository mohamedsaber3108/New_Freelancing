# Tasks: Growth tools

- [ ] 1. Public price tool with SEO and rate limit. _Req 1_
- [ ] 2. Fee-share referral behind a flag with ledger tests. _Req 2_
- [ ] 3. Share images and approval check. _Req 3_
- [ ] 4. Five lifecycle rules in ar and en, drafts first. _Req 4_
- [ ] 5. AI-use note, quiet-month calculator. _Req 5_
- [ ] 6. Monthly report page. _Req 6_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 6.5` prints OK for every PR of this step.
