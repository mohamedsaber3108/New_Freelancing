# Tasks: Dalel agent that works

- [ ] 1. Remove the mock badge and the empty approve button, and hide the page when no engine is live. _Req 1_
- [ ] 2. Read tools with per-user access tests. _Req 1.1, 3.2_
- [ ] 3. Agent loop with limits, streaming, source links. _Req 1_
- [ ] 4. PendingAction, approval card, hash check, expiry, audit. _Req 2_
- [ ] 5. Request understanding engine and panel. _Req 4_
- [ ] 6. Memory view and action log with undo. _Req 5_
- [ ] 7. Limits page, hand-over to a person, weekly message rule. _Req 6_
- [ ] 8. Eval sets (30 or more per engine), 100-question exam, difficult users, injection cases, CI gate. _Req 3.1, 7_
- [ ] 9. Redaction upgrade and privacy text (owner approval before live). _Req 3_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 4.1` prints OK for every PR of this step.
