# Tasks: Opportunities pricing and reports

- [ ] 1. Remove invented pricing numbers and hide the old widget until 4.2 is ready. _Req 4.1_
- [ ] 2. Picks, monthly count, reasons, not-for-me. _Req 1_
- [ ] 3. Turn on alerts with plan rule, quiet hours, load test at 10,000 saved searches. _Req 2_
- [ ] 4. Demand stats engine and board. _Req 3_
- [ ] 5. Price and scope tool with milestones and basis. _Req 4.2, 4.3, 4.4_
- [ ] 6. Proposal viewed event, follow-up engine and stop control. _Req 5_
- [ ] 7. Weekly report in ar and en. _Req 6_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 3.3` prints OK for every PR of this step.
