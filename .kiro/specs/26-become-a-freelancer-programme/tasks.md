# Tasks: Become a freelancer programme

- [ ] 1. Models, progress detection, plan gate. _Req 1_
- [ ] 2. Write the 8 steps in ar and en using `content/PROGRAMME_OUTLINE.md`. _Req 2_
- [ ] 3. CMS editing with review date. _Req 2.2_
- [ ] 4. Client rehearsal and project of the day. _Req 3_
- [ ] 5. Starter projects with reviewer queue. _Req 4_
- [ ] 6. Promise wording check in ar and en: no income or client guarantee anywhere. _Req 5_
- [ ] 7. Replace the empty learning page and join it with the launchpad. _Req 6_

## Done when
- [ ] All tests for this spec pass, and the full suite passes once at the end on SQLite and Postgres. Paste the real counts.
- [ ] `black`, `isort`, `flake8`, `makemigrations --check`, `npm run typecheck`, `test:unit`, `test:routes`, `test:i18n` pass.
- [ ] `npm run gen:api:check` passes after API changes.
- [ ] ar and en screens checked on desktop and at 390 px. Screenshots are in the PR.
- [ ] Every new paid feature has two tests: allowed on its plan, refused on the lower plan by the server.
- [ ] New personal data is covered by export and deletion.
- [ ] New behaviour is behind a flag that is off, and the PR says how to turn it on and back.
- [ ] `python3 docs/usam-pack/tools/scope_check.py --step 6.4` prints OK for every PR of this step.
