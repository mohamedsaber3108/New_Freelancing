# Freelancing: task status

Date: 2026-12-23. `main` = `c7858cf3faf45dae8216ee494e28f5565015183f` (merge of PR #75).

This file replaces the 2026-12-15 audit and its 184 task rows, which no longer matched the code. It holds no per-task rows of its own. The one table that lists every task is [docs/release/SPEC_STATUS_TABLE.md](../release/SPEC_STATUS_TABLE.md) (specs 01 to 15, one line per task, with the evidence and what is still open). The totals below are written by `node scripts/status-table-totals.mjs --write` from that table, and `scripts/status-table.test.mjs` fails if they disagree.

"Passing" is taken from CI, not re-run for this file. DONE means the code and a named test (or a command output) were found on `main`. It does not mean switched on: most new features are off by default until the owner turns them on (see `docs/release/OWNER_ACTIONS.md`).

## Totals

<!-- status-totals:begin -->
| Spec | DONE | PARTIAL | OWNER | NOT STARTED | Total lines |
|---|---|---|---|---|---|
| 01 | 27 | 0 | 0 | 0 | 27 |
| 02 | 13 | 0 | 0 | 0 | 13 |
| 03 | 12 | 0 | 0 | 0 | 12 |
| 04 | 11 | 1 | 1 | 0 | 13 |
| 05 | 19 | 0 | 0 | 0 | 19 |
| 06 | 10 | 3 | 1 | 0 | 14 |
| 07 | 10 | 1 | 1 | 0 | 12 |
| 08 | 10 | 0 | 0 | 0 | 10 |
| 09 | 9 | 0 | 0 | 0 | 9 |
| 10 | 10 | 0 | 1 | 0 | 11 |
| 11 | 10 | 0 | 0 | 0 | 10 |
| 12 | 8 | 0 | 1 | 0 | 9 |
| 13 | 8 | 0 | 2 | 0 | 10 |
| 14 | 8 | 1 | 0 | 0 | 9 |
| 15 | 7 | 0 | 0 | 0 | 7 |
| All | 172 | 6 | 7 | 0 | 185 |

Overall: DONE 172, PARTIAL 6, OWNER 7, NOT STARTED 0, total 185.
<!-- status-totals:end -->

## CI evidence on the merged head

Figures as given by the Lead for the merged head; not re-read from GitHub when this file was written.

| Workflow | Run | Result |
|---|---|---|
| Backend CI, PostgreSQL with pgvector | 51097056581 | 2066 passed, 2 skipped, 1 xfailed |
| Backend CI, PostgreSQL plain | 51097056581 | 2066 passed, 2 skipped, 1 xfailed |
| Backend CI, SQLite | 51097056581 | 2056 passed, 12 skipped, 1 xfailed |
| Frontend CI, unit tests | 51097076363 | 407 of 407 |
| E2E, desktop | 51097076362 | 484 passed, 5 skipped |
| E2E, mobile | 51097076362 | 483 passed, 5 skipped, 1 flaky |
| Docker build | 51086405211 | images built, compose smoke ok; backend image 3.81 GB with the embedding model, 1.19 GB without |

## NOT RUN

Nothing in this list has been run against the real thing. Each line names the table row it belongs to.

- 06.13: the MPGS test merchant run. Every row of `docs/payments-mpgs-test.md` is NOT RUN. No real call to the bank's gateway was ever made.
- 13.10 and 07.12: k6 scenarios and the 500-socket test. Every cell of `loadtest/RESULTS.md` is NOT RUN; `docs/perf/capacity.md` says "None recorded."
- 04.12: search p95 under 600 ms on a production-size PostgreSQL host. The test is skipped without that host.
- 04.5: a semantic search request on the real encoder inside the built container. `/health/ready/` shows `embeddings: off` because `SEARCH_EMBEDDINGS_ENABLED` is false by default.
- Calls to real outside services: the Anthropic API (05.2), Langfuse (05.8), LiveKit (07.11), the WhatsApp Cloud API (07.8, 15.7), SES email (07.7), a ClamAV service (07.9), PostHog (15.6), a Sentry project (13.6, no DSN set).
- 13.4, 13.5, 13.7: the observability compose profile and pgbouncer were never started on a server.
- 01.9.1: no S3 backup bucket, lifecycle rule or timer is installed on the server; the weekly restore test has not been done.
- 07.5: no browser test of the chat UI.
- 07.1 and 13.3: websocket handshake and the `sha` in `/health/ready/` on the live host (checklist B4 and B5).
- 14.7: the result of the Lighthouse job on the merged head was not read.
- 06.7, 06.9, 06.3b: the bank's bulk payout file template, daily MPGS reconciliation, and loading `checkout.min.js` under a real CSP are not built or not run.
- Live deploy state: not checked when this file was written.

## Open pull requests (not on main, not counted as DONE)

| PR | What it does |
|---|---|
| #87 | hydration fix and an e2e hydration guard (affects row 14.6) |
| #88 | backend CI runs on every PR (affects row 02.1.3) |
| #89 | `deploy.sh` two-pass, `ALLOWED_HOSTS`, sitemap and websocket checks (affects rows 07.1 and 15.3) |
