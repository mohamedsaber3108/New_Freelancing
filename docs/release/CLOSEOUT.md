# Release close-out checklist (Dec 23, 2026)

Marks: `[x]` = done with proof written on the line. `[ ]` = not done yet, the line says what is
missing. `[owner]` = only the owner can finish it, the line says exactly what is needed.
Proof is a command and its real output, a PR link, or a CI run link. `main` = `c7858cf3faf45dae8216ee494e28f5565015183f`.

State written on 2026-12-23 at about 19:00 UTC. The open PRs #87, #88, #89 and the PR of this file
are green and wait for the owner to merge them; the lines they close stay `[ ]` until then.

## A. GitHub
- [x] A1. PR #86 merged into `integration-wave6` on 2026-12-23 13:09 UTC (merge `b95d442`). Checks on the new head of PR #75, read from GitHub: `test`, `test-postgres (pgvector)`, `test-postgres (plain)`, `frontend`, `lighthouse`, `api-types`, `compose-secrets`, `secret-scan`, `e2e (desktop-chromium)`, `e2e (mobile-chromium)`, `backend image` (2), `frontend image`: 13 of 13 pass. Runs: Backend CI 51340114566, Frontend CI 51340114554, E2E 51340114006, Docker build 51340114847.
- [x] A2. PR #75 merged into `main` with a merge commit, not a squash. `main` = `c7858cf3faf45dae8216ee494e28f5565015183f`. Proof: `git cat-file -p c7858cf` shows two parents, `698f0ce709128efd4379655a5084fb638ca9076c` and `b95d44285a6cbed4238e3762775fe5a279c7966e`.
- [ ] A3. [PR #88](https://github.com/mohamedsaber3108/New_Freelancing/pull/88) removes the `paths` filter of `backend-ci.yml` on `pull_request` and adds `scripts/workflow-required-checks.test.mjs`. It touches no file under `backend/`, and `test`, `test-postgres (pgvector)` and `test-postgres (plain)` still ran and passed on it (that is the proof of the fix). Missing: the owner merges it.
- [ ] A4. Branch-protection steps are written below (section "Branch protection for main"). Missing: PR #88 merged first, then the owner does the clicks.
- [x] A5. 26 open PRs (#41 to #66) closed without merging, each with a comment pointing at PR #75; 49 remote branches of PRs #26 to #74 deleted. Before deleting, every branch was checked with `git merge-base --is-ancestor origin/<branch> origin/main` (49 of 49 inside `main`). Open PR list afterwards, read from GitHub: #87, #88, #89 (new work, base `main`) and nothing else. Branches of PRs #75 to #86 were kept.

## B. Deploy (the owner ran the commands)
- [x] B1. Pre-checks, outputs pasted in the chat on 2026-12-23 before the deploy: `hostname` = `ip-172-31-47-79`; `df -h /` = 48G size, 20G used, 28G avail, 42%; `docker compose ps` = 12 containers `Up` (the 11 expected plus the old `usam-worker-1`, removed by `--remove-orphans`); TLS `notAfter=Mar  5 14:53:07 2027 GMT`; duplicate ledger transactions (Step 2b) = `0`; duplicate ledger accounts (extra check for `finance/0016`) = `0`.
- [owner] B2. The EBS snapshot id (`snap-...`, state `Completed`) and the `OK backup:` line of the manual `pg_dump` were not pasted to the assistant. Needed from the owner: paste the output of `ls -l ~/usam-deploy/backups | tail -3` and the snapshot id from the AWS console. (`deploy/deploy.sh` also writes its own snapshot and refuses to build without it; the offline test checks that.)
- [x] B3. `deploy/deploy.sh c7858cf` printed `Deploy OK` (owner report). `/health/ready/` read from outside by the assistant: `{"success":true,"data":{"status":"ready","checks":{"database":"ok","embeddings":"off"},"sha":"c7858cf3faf45dae8216ee494e28f5565015183f"},...}`. Missing proof of the migrations by name: see B4 (the `showmigrations` line).
- [ ] B4. Step 5 outputs were not pasted. Needed from the owner, one block (all read only):
  `docker compose -f /home/ubuntu/usam-git/docker-compose.yml ps --format '{{.Name}} {{.Status}}'`
  `docker compose -f /home/ubuntu/usam-git/docker-compose.yml exec -T web python manage.py showmigrations --plan | grep -c "\[ \]"` (must be `0`)
  `docker compose -f /home/ubuntu/usam-git/docker-compose.yml exec -T web python manage.py showmigrations finance search | tail -8` (must show `[X] 0016_ledger_account_unique_owner_code` and `[X] 0001_extensions`)
  the two security `curl`s of DEPLOY.md Step 5 (must be 401/403 and 400/503), and `docker compose logs --tail=20 asgi worker-critical beat` (no Traceback).
- [x] B5. External smoke test, read by the assistant from outside on 2026-12-23: `/` 200, `/register` 200, `/login` 200, `/health/` 200, `/health/ready/` 200 (sha `c7858cf3...`), `/api/schema/` 200, `/sitemap.xml` 200, `/robots.txt` 200, `/?lang=ar` 200, `/login?lang=ar` 200. WebSocket handshake on `/ws/` without a token: 403 (a refusal from the app, not a 5xx). Arabic page opened in a real browser (language button on `/login`): it renders in Arabic and the browser console was empty (no hydration error).
- [x] B6. Not needed: no check failed after the two hand fixes. (The two faults and their code fixes: PR #86 for the nginx restart, [PR #89](https://github.com/mohamedsaber3108/New_Freelancing/pull/89) for the two-pass script, `ALLOWED_HOSTS` and the `/sitemap.xml` and `/ws/` checks.)

## C. Bugs found during the release
- [ ] C1. [PR #87](https://github.com/mohamedsaber3108/New_Freelancing/pull/87). Found and fixed a real hydration error: `<li>` inside `<li>` in `src/components/marketing/breadcrumbs.tsx` (on `/features` and `/legal`, en and ar). New `e2e/hydration.spec.ts` fails on any hydration message in the console for 13 public pages in en and ar: 4 failed, 22 passed before the fix, 52 passed after, on desktop and mobile. All checks of the PR are green. The exact `/login` (ar) message seen once in CI run 51121545751 did NOT reproduce locally, so it is not proven that this was its cause. Missing: the owner merges it.
- [ ] C2. Same PR. `e2e/back-navigation.spec.ts` waits for `html[data-hydrated="true"]` and closes the Arabic cookie banner (it was named in Arabic and never matched `/privacy/i`). Mobile, `--workers=1 --retries=0`, three runs: 28 passed, 28 passed, 28 passed. No `retries` added. Missing: merge.
- [x] C3. `"embeddings":"off"` is the intended default (`SEARCH_EMBEDDINGS_ENABLED=false`, `backend/config/settings/base.py:405`). Decision: keep it off for now. Reasons and the steps to turn it on are in the section "Search embeddings" below.

## D. Status of every item of the original pack
- [x] D1. `docs/release/SPEC_STATUS_TABLE.md`: 185 task lines of specs 01 to 15: 172 DONE, 6 PARTIAL, 7 OWNER, 0 NOT STARTED. The totals are computed by `scripts/status-table-totals.mjs`; every cited file and test name was looked up on `main`; 47 rows were opened by hand.
- [owner] D2. Spec 06: MPGS is built and tested, Paymob is optional, funding happens only after a confirmed capture (`backend/tests/test_payments_mpgs.py`). But MPGS is NOT the default gateway in code: `PAYMENT_GATEWAY` defaults to `mock` (`backend/config/settings/base.py:436`) and production refuses to start with `PAYMENT_GATEWAY=mpgs` unless the five `MPGS_*` values are set. Needed from the owner: the test merchant of Bank of Alexandria (see `docs/release/OWNER_ACTIONS.md`). The payout file is a generic CSV, not the bank's template (also needs the bank).
- [x] D3. `docs/master-transformation/STATUS.md` and `PROGRESS.md` regenerated from the table; `scripts/status-table.test.mjs` (7 tests) fails when they disagree with it.
- [x] D4. `docs/release/OWNER_ACTIONS.md`: one list of everything only the owner can do, with the exact variable names and steps.

## E. Not run yet
- [owner] E1. MPGS sandbox payment end to end: needs the bank's test merchant. Then run `docs/payments-mpgs-test.md` row by row (all rows are NOT RUN).
- [owner] E2. k6 and the 500-socket test: only on a staging host, never on the live site. Scripts and `docs/perf/RUNBOOK.md` are ready; results go to `docs/perf/capacity.md`.

## Branch protection for main
Do this after PR #88 is merged (so the backend checks report on every pull request). In GitHub, repository `mohamedsaber3108/New_Freelancing`:
1. Settings, then Branches, then "Add branch ruleset" (or "Add classic branch protection rule"). Name: `main`. Target: the branch `main`.
2. Turn on "Require a pull request before merging". Required approvals: 0 (you are the only account; 1 would block your own merges).
3. Turn on "Require status checks to pass before merging". Add these six, typed exactly (they appear in the search box because they have already run): `test`, `test-postgres (pgvector)`, `test-postgres (plain)`, `frontend`, `e2e (desktop-chromium)`, `e2e (mobile-chromium)`.
4. Turn on "Block force pushes". Leave "Restrict deletions" on. Leave "Require branches to be up to date" off (the e2e jobs take 20 minutes; turning it on forces a re-run after every other merge).
5. Save. Check: open a PR, the six checks must appear as "Required". Undo: Settings, Branches, delete the rule.
Risk: if a required check is renamed in a workflow, every PR waits for the old name. Rename the check and the rule together.

## Search embeddings (C3)
Today: `/health/ready/` shows `"embeddings":"off"`. The image has the model (Docker build, run 51086405211: 3.81 GB with it, 1.19 GB without). Do not turn it on yet:
1. `.env` alone does nothing. `docker-compose.yml` passes variables to the containers one by one (`environment: &django_env`, no `env_file`), and `SEARCH_EMBEDDINGS_ENABLED` and `SEARCH_EMBEDDING_ENCODER` are not in that list. A small PR must add them (default off).
2. Memory. `docs/search-embeddings.md` says the `bulk` worker needs 2 GB of RAM for the model and the torch runtime (the model folder is 466 MB, the CPU-only Python environment 1.6 GB). `worker-bulk` has `mem_limit: 512m` in `docker-compose.yml` and would be killed. Query embedding happens in the web process, and `web` runs 3 gunicorn workers (`GUNICORN_WORKERS` default 3, `backend/entrypoint.sh:37`), so each would load the model. The host has 7.8 GB, 4.7 GB available, no swap. Not measured here: the real memory of one web process with the model loaded.
3. `docs/search-embeddings.md` asks for an evaluation before semantic mode is shown: Arabic and Egyptian-spelling queries, recall@10 with and without vectors. Not done.
When the owner wants it: a PR adds the two variables to `django_env`, raises `worker-bulk` to 2g, sets `GUNICORN_WORKERS=1` for the first try, then on the server `.env`: `SEARCH_EMBEDDINGS_ENABLED=true` and `SEARCH_EMBEDDING_ENCODER=apps.search.embeddings.SentenceTransformerEncoder`, then `docker compose up -d` and `docker compose restart nginx`. The `search.embed_documents` engine (queue `bulk`) fills the vectors; read the progress with `docker compose exec web python manage.py shell -c "from apps.search.embeddings import health; print(health())"` until `embedded` equals `documents`. Verify: `curl -s https://freelancing-platform.usamif.com/health/ready/` shows `"embeddings":"ok"` (it shows `"no_encoder"` if the encoder did not load and `"partial"` while documents are still being embedded). Undo: set the flag back to `false` and run `docker compose up -d`.

## Done when
A1 to A5 and B1 to B5 are `[x]`, C1 to C3 are fixed or have a PR, the D table is complete, E is honestly marked, and the final comment on PR #75 is posted. Still open on 2026-12-23: A3, A4, B2, B4, C1, C2 (all wait for the owner to merge #87 and #88 or to paste output), and D2, E1, E2 (wait for the bank and a staging host).
