# Tasks: Bank of alexandria subscriptions

- [ ] 1. Record the bank's written answers in `docs/payments-config.md` and set capability flags from them. _Req 1_
- [ ] 2. Mode A end to end on the sandbox. _Req 2.1, 3_
- [ ] 3. Reminders, one-tap renewal, grace. _Req 2.1_
- [ ] 4. Card country check with the Spec 18 flow. _Req 3.2_
- [ ] 5. Mode B behind a capability flag. _Req 2.2_
- [ ] 6. Run and paste all sandbox rows. _Req 4.1_
- [ ] 7. Owner live test, then open sales with `plans.sale` flag. _Req 4.2_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 7.1` prints OK for every PR of this step.
