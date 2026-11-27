# Deploy, rollback and restore test (Docker compose host)

These scripts run ON THE SERVER, in a git checkout of this repo. They replace the tarball upload
and the old `backend/deploy/*.sh` (those are for a systemd host and do not fit the Docker stack).

| Script | Job |
|---|---|
| `deploy/deploy.sh <sha>` | Snapshot DB, check out the commit, build, start, health check, log. Safe to re-run. |
| `deploy/rollback.sh <sha>` | Put the code back on an older commit. `--restore <dump> --yes-overwrite-live-db` also reloads the DB. |
| `deploy/restore-test.sh [dump]` | Load a dump into a scratch DB, compare row counts, remove the scratch DB. |
| `deploy/tests/test-deploy.sh` | Offline test of the scripts (fake docker, throwaway git repo). |

## One-time setup (owner or key holder)
1. Clone the repo on the server and keep `.env` in the repo root (names only here):
   `SECRET_KEY` (32+ chars), `POSTGRES_PASSWORD`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`.
   The script refuses to run if one is missing. It never prints values.
2. Export the host check value: `export EXPECTED_HOSTNAME="$(hostname)"` once, then put the literal
   hostname in the shell profile of the deploy user. A wrong server stops the script.
3. Optional, recommended: `BACKUP_GPG_RECIPIENT=<key id>` encrypts dumps. Without it dumps are plain
   files, mode 0600, in `~/usam-deploy/backups` (mode 0700). Never copy them off the server.
4. Optional: `PUBLIC_HEALTH_URL=https://<domain>/health/ready/` adds a check through nginx and TLS.

State lives in `~/usam-deploy` (override with `DEPLOY_STATE_DIR`): `backups/` and `deploy.log`.

## Deploy
```
EXPECTED_HOSTNAME=<hostname> deploy/deploy.sh <commit-sha>
```
What it does, in order:
1. Host check, `.env` names check, clean-tree check (live-only edits stop the run).
2. `git fetch`. The commit must be on `origin/main` (`DEPLOY_ALLOW_BRANCH=1` only with owner approval).
3. Same commit already running and healthy: prints "nothing to do" and exits 0 (`FORCE=1` to redeploy).
4. Prints "Schema change: yes/no" (do migration files differ from the running commit).
5. `pg_dump -Fc` snapshot, checked with `pg_restore --list`. Skipped only if no DB container runs (first deploy).
6. `docker compose up -d --build` on the new commit. Migrations run on `web` start (`entrypoint.sh`).
7. Waits up to 120 s for `/health/ready/` (checked inside the `web` container, so TLS and nginx do not matter).
8. Appends one line to `deploy.log`: time, user, host, sha, previous sha, schema change, snapshot, result.

If the health check fails:
- No migrations in the release: the code goes back to the previous commit automatically.
- Migrations in the release: nothing is rolled back automatically. A person runs
  `deploy/rollback.sh --restore <snapshot> --yes-overwrite-live-db <previous-sha>`.

## Rollback
- Code only: `deploy/rollback.sh <previous-sha>`. Use when "Schema change: no".
- With data: `deploy/rollback.sh --restore <dump> --yes-overwrite-live-db <previous-sha>`.
  It takes a safety snapshot first, stops `web worker beat`, loads the dump, rebuilds, checks health.
  Anything written after the dump is lost. This needs the owner's go-ahead.

## Restore test (do it before the first live deploy, then after any backup change)
```
EXPECTED_HOSTNAME=<hostname> RESTORE_TEST_EMAIL=<a real account email> deploy/restore-test.sh
```
It restores the newest dump into `usam_restore_test`, prints `DIFF <table> live=<n> restored=<n>` for each
table that differs, checks that the account exists and is active in the restored copy, drops the scratch
DB, and logs tables, diffs, seconds and result. Pass = no DIFF lines (if users wrote after the dump, small
differences on busy tables are expected: run it right after a snapshot). Keep the `deploy.log` line as the proof.
A full sign-in on a restored copy is a manual step (needs a password the script must not hold).

## Not done in this change (needs the owner or a decision)
| Item | Why | Question |
|---|---|---|
| Live checks: real API in use, `.env` defaults, HTTPS status, tree vs `0492079` | Needs server access. This machine has no keys. | Q2, Q12, Q13, Q15 |
| EBS snapshot | Cloud console action by the key holder. `pg_dump` above covers the database only. | Q2 |
| Staging stack and rollback test on staging | Needs a second host and cost approval. | Q4, D14 |
| Build once in CI, push images to GHCR, server pulls by SHA | Needs registry token and package permission. Today the server builds from the checkout. | new: ask owner |
| External uptime check and named alert contact (S-06) | Needs a provider account and a named person. | new: ask owner |
| First deploy equals live (`3812c1b` vs `0492079`) | Needs Q13 answered first. | Q13 |

## Defaults taken (owner may change)
- Host check is mandatory (`EXPECTED_HOSTNAME`), because the server is not confirmed.
- Only commits on `origin/main` deploy, because reviewed code is the only code that should ship.
- Dumps are plain 0600 unless `BACKUP_GPG_RECIPIENT` is set, because no key exists yet.
- Last 14 dumps are kept (`KEEP_BACKUPS`), to bound disk use on a 50 GiB volume.
- Auto code rollback only when the release has no migrations, because old code on a new schema can fail worse.
- Health is checked in the `web` container, because nginx redirects port 80 to 443 and TLS state is unknown.
