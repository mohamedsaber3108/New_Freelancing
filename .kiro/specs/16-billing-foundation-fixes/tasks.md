# Tasks: Billing foundation fixes

- [ ] 1. Write the failing tests first: ended subscription, ledger and invoice rows, hosted processing, grace, concurrency, mock guard. _Req 1, 2, 3, 4_
- [ ] 2. Subscription fields, data migration and the one-live constraint. _Req 1.1, 1.5_
- [ ] 3. Calendar period function with table tests (month ends, leap year). _Req 1.4_
- [ ] 4. Billing run: end, renew, grace, retry schedule, notifications in ar and en. _Req 1.1, 1.3_
- [ ] 5. Settlement branch, ledger posting, invoice, refund reversal, reconciliation. _Req 2, 3_
- [ ] 6. Production guard against selling on the mock gateway. _Req 4.1_
- [ ] 7. Coupon redemption rules. _Req 4.2_
- [ ] 8. One fee rule for hourly work, stored per contract, with ledger tests for fixed and hourly side by side. _Req 5_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 2.1` prints OK for every PR of this step.
