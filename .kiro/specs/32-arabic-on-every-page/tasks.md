# Tasks: Arabic on every page

- [ ] 1. (built on branch `usam/step-1-2`, not merged; test: `e2e/arabic-coverage.spec.ts`) Coverage test with today's baseline. _Req 3.1_
- [ ] 2. (built on branch `usam/step-1-2`, not merged; test: "the server answers each visitor in their own language" and `e2e/hydration.spec.ts`) Server-side locale by cookie and `?lang=`, no language flash. _Req 1.2_
- [ ] 3. (built on branch `usam/step-1-2`, not merged; test: `scripts/i18n-parity.test.mjs`, `e2e/arabic-coverage.spec.ts`) Shared page parts translate their own text. _Req 1.1_
- [ ] 4. (built on branch `usam/step-1-2`, not merged; test: `e2e/arabic-coverage.spec.ts` (guest)) Public pages copy, titles and descriptions. _Req 1.1, 1.3, 2.1_
- [ ] 5. Register, onboarding and emails. _Req 1.1, 2.1_
- [ ] 6. (built on branch `usam/step-1-2`, not merged; test: `e2e/arabic-coverage.spec.ts` (freelancer, business_owner, individual_client, enterprise_admin)) Client, business and freelancer pages (`features/org/kit.tsx` and `request-detail.tsx` have no translation call at all). _Req 1.1_
- [ ] 7. Mixed-direction fixes and glossary check. _Req 2.1, 2.2_
- [ ] 8. Raise the baseline to 95% and make the check blocking. _Req 3_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 1.2` prints OK for every PR of this step.
