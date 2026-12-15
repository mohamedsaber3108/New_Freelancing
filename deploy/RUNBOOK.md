# Deploy, rollback and restore test (Docker compose host)

These scripts run ON THE SERVER, in a git checkout of this repo. They replace the tarball upload
and the old `backend/deploy/*.sh` (those are for a systemd host and do not fit the Docker stack).

| Script | Job |
|---|---|
| `deploy/deploy.sh <sha>` | Snapshot DB, check out the commit, build, start, health check, log. Safe to re-run. |
| `deploy/first-deploy.sh` | New empty host only. Proves the DB is empty, then starts only the `db` container. Run before `deploy.sh`. |
| `deploy/rollback.sh <sha>` | Put the code back on an older commit. `--restore <dump> --yes-overwrite-live-db` also reloads the DB. |
| `deploy/backup.sh` | Daily encrypted off-site backup to S3 (see "Backup and restore"). |
| `deploy/restore-test.sh [dump]` | Load a dump into a scratch DB, compare row counts, remove the scratch DB. |
| `deploy/tests/test-deploy.sh` | Offline test of the scripts (fake docker, throwaway git repo). |

## One-time setup (owner or key holder)
1. Clone the repo on the server and keep `.env` in the repo root (names only here):
   `SECRET_KEY` (32+ chars), `POSTGRES_PASSWORD`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`.
   The script refuses to run if one is missing. It never prints values.
   Before deploying the auth hardening change (PR 5) also set `NUM_PROXIES=1` in `.env` (the compose
   nginx is one trusted proxy; default 0 makes all users share one throttle bucket). The script does not check it.
   `CORS_ALLOWED_ORIGINS` is required by the script even though `docker-compose.yml` has a default
   (stricter on purpose: a wrong default would silently block the browser app). Check the live `.env` has it.
   **Clone into the SAME directory name as the running stack**, or set `COMPOSE_PROJECT_NAME` to the
   running project's name. Otherwise Docker makes a new project with a new, empty `pgdata` volume and the
   live data is left behind. Before the first deploy, check both:
   `docker compose config | head -n 3` (prints the project name) and `docker volume ls | grep pgdata`
   (the live volume must be the one named `<project>_pgdata`).
   If no `db` container is running, `deploy.sh` stops and does nothing. There is no flag that skips the
   snapshot (the old `FIRST_DEPLOY=1` is gone and is ignored). A NEW, empty host is the only exception,
   and it goes through `deploy/first-deploy.sh` (see "First deploy on a new empty host" below).
2. Export the host check value: `export EXPECTED_HOSTNAME="$(hostname)"` once, then put the literal
   hostname in the shell profile of the deploy user. A wrong server stops the script.
3. Optional, recommended: `BACKUP_GPG_RECIPIENT=<key id>` encrypts dumps. Without it dumps are plain
   files, mode 0600, in `~/usam-deploy/backups` (mode 0700). Never copy them off the server.
4. Optional: `PUBLIC_HEALTH_URL=https://<domain>/health/ready/` adds a check through nginx and TLS.

State lives in `~/usam-deploy` (override with `DEPLOY_STATE_DIR`): `backups/` and `deploy.log`.

## First deploy on a new empty host (never on the live host)
```
EXPECTED_HOSTNAME=<hostname> EXPECTED_COMPOSE_PROJECT=<project> deploy/first-deploy.sh
```
Then run `deploy/deploy.sh <sha>` as usual: it finds the db, takes its snapshot (of the empty db) and builds.
`first-deploy.sh` refuses, and starts nothing, when:
- the compose project name (`COMPOSE_PROJECT_NAME`, else `.env`, else the clone directory name) is not `EXPECTED_COMPOSE_PROJECT`;
- a `db` container is already running (this is not a first deploy);
- the volume `<project>_pgdata` exists and holds `PG_VERSION` (it has database data);
- the volume exists and cannot be listed, or the postgres image is unknown (emptiness is not proven).
If the volume does not exist, or exists with no `PG_VERSION`, it runs `docker compose up -d db`. It never
removes or recreates a volume. If it refuses on the live host, that is correct: use `deploy.sh`.

The postgres image is never guessed. `first-deploy.sh` reads `docker compose config --images` and needs
exactly one image whose name is `postgres` or `pgvector/pgvector` (for example `pgvector/pgvector:pg16`). With none, or with two or more,
it stops at once, with or without a volume, and starts nothing. Fix `docker-compose.yml` and run it again.

### Moving the live db from `postgres:16-alpine` to `pgvector/pgvector:pg16` (Spec 04)
Same major version (16), so the existing `pgdata` volume mounts unchanged and no dump or restore is needed.
The old image is Alpine (musl libc) and the new one is Debian (glibc). Text sorting can differ between the
two libc builds, so after the first start on the new image:
1. Take the usual snapshot first (`deploy/deploy.sh` does).
2. Check the collation: `docker compose exec db psql -U usam -d usam -c "SHOW lc_collate"`. If it is `C` or `POSIX`
   there is nothing to rebuild. If it is `en_US.utf8` or another locale, rebuild the text indexes:
   `REINDEX DATABASE usam;` (locks writes while it runs; do it in a quiet window).
3. Run `python manage.py migrate`. Migration `search.0001_extensions` runs `CREATE EXTENSION IF NOT EXISTS`
   for `vector`, `pg_trgm`, `unaccent`; the database user must be allowed to (the `usam` user owns the DB and is
   a superuser in this compose file).
4. Roll back by putting `postgres:16-alpine` back in `docker-compose.yml`. The extension objects stay in the
   database and are harmless, but the `search_document.embedding` column (type `vector`) cannot be read on that
   image: restore the pre-migration snapshot instead, or drop the `search` app tables first.
This was not run here (no Docker on the build host). Treat steps 2 to 4 as untested.

### Rollback of a FAILED first deploy (named steps)
Use only when `first-deploy.sh` or the first `deploy.sh` failed on a NEW host. Run in the repo directory:
1. Stop the app containers if they exist: `docker compose stop web asgi worker-critical worker-default worker-ai worker-bulk beat nginx`.
2. Stop the db container: `docker compose stop db`.
3. Remove the stopped containers only: `docker compose rm -f web asgi worker-critical worker-default worker-ai worker-bulk beat nginx db`.
4. Check: `docker compose ps -a` shows no container of this project.
Never run `docker compose down -v`, `docker volume rm` or `docker volume prune`. The `<project>_pgdata` and
`media` volumes stay, even if empty: an existing volume may hold data, and the next `first-deploy.sh` checks it
again (it refuses if `PG_VERSION` is there). The code is untouched; to go back to a commit use `deploy/rollback.sh <sha>`.
Do not run this on a host that has live data: there, use "Rollback" below.

## Deploy
```
EXPECTED_HOSTNAME=<hostname> deploy/deploy.sh <commit-sha>
```
What it does, in order:
0. Directory check (also in `rollback.sh` and `restore-test.sh`): the compose project name (from the clone
   directory or `COMPOSE_PROJECT_NAME`) must equal `EXPECTED_COMPOSE_PROJECT` if you set it. If not set,
   the volume `<project>_pgdata` must already exist. Otherwise the script stops ("Wrong directory"), because a
   new directory means a new EMPTY database. If `docker volume inspect` fails for any reason other than
   "No such volume" (daemon down, permission), the script also stops. Nothing is changed.
1. Host check, `.env` names check, clean-tree check (live-only edits stop the run).
2. `git fetch`. The commit must be on `origin/main` (`DEPLOY_ALLOW_BRANCH=1` only with owner approval).
3. Same commit already running and healthy: prints "nothing to do" and exits 0 (`FORCE=1` to redeploy).
4. Prints "Schema change: yes/no" (do migration files differ from the running commit).
5. `pg_dump -Fc` snapshot, checked with `pg_restore --list`. If no DB container runs, the script stops
   (fail closed, nothing is built). The snapshot cannot be skipped.
   The snapshot covers the database only. The `media` volume (user uploads) is NOT in it.
   If `BACKUP_GPG_RECIPIENT` is set but gpg fails, the script stops and the PLAIN dump stays on disk
   (the message gives its path): encrypt or remove it by hand.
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
  It takes a safety snapshot first, stops `web`, the four `worker-*` services and `beat`, loads the dump, rebuilds, checks health.
  Anything written after the dump is lost. This needs the owner's go-ahead.
  If `pg_restore` exits with an error, the script stops: the app stays STOPPED, the database state is
  unknown, and the message names the safety snapshot. Read the errors, then re-run or restore the safety snapshot.
  The `media` volume is not part of any snapshot or restore.

## Restore test (do it before the first live deploy, then after any backup change)
```
EXPECTED_HOSTNAME=<hostname> RESTORE_TEST_EMAIL=<a real account email> deploy/restore-test.sh
```
It restores the newest dump into `usam_restore_test`, prints `DIFF <table> live=<n> restored=<n>` for each
table that differs, checks that the account exists and is active in the restored copy, drops the scratch
DB, and logs tables, diffs, seconds and result. Pass = no DIFF lines (if users wrote after the dump, small
differences on busy tables are expected: run it right after a snapshot). Keep the `deploy.log` line as the proof.
A full sign-in on a restored copy is a manual step (needs a password the script must not hold).

## TLS renewal check (owner-run, monthly and after any nginx or certbot change)
Run on the server. None of these change anything except the reload in step 4.
1. Dry run of the renewal: `sudo certbot renew --dry-run`. Pass = "Congratulations, all simulated renewals succeeded".
2. The renewal timer is active and has a next run: `systemctl status certbot.timer` and
   `systemctl list-timers certbot.timer`. If certbot runs from cron instead, check `grep -r certbot /etc/cron.d`.
3. nginx picks up a new certificate: a deploy hook must reload it. Check
   `ls /etc/letsencrypt/renewal-hooks/deploy/` holds a script that runs `nginx -s reload` (or
   `systemctl reload nginx`, or `docker compose exec nginx nginx -s reload` when nginx runs in compose),
   or that the renewal file has `renew_hook`: `grep -H renew_hook /etc/letsencrypt/renewal/*.conf`.
4. Test the reload by hand once: `sudo nginx -t` then reload with the same command the hook uses.
5. Expiry seen from outside: `echo | openssl s_client -connect <domain>:443 -servername <domain> 2>/dev/null | openssl x509 -noout -enddate`.
   More than 30 days left is normal; less than 30 days means renewal is not working.
Record the date and result of step 1 and step 5 in `~/usam-deploy/deploy.log` by hand.

## Backup and restore (daily off-site, weekly restore test)
Snapshots taken by `deploy.sh` stay on the server. The off-site copy is `deploy/backup.sh`:
`pg_dump -Fc` piped to `gzip`, then encrypted with gpg or age, then `aws s3 cp` to a private bucket.
It refuses to upload anything unencrypted and keeps the encrypted file locally only when the upload fails.

Setup (owner, once). Names only, values stay on the server:
- `BACKUP_S3_URI` = `s3://<bucket>/<prefix>`. A private bucket with Block Public Access on and
  default encryption on.
- `BACKUP_GPG_RECIPIENT` (a gpg key id whose public key is imported on the server) or
  `BACKUP_AGE_RECIPIENT` (an age public key). Set exactly one. Keep the private key OFF the server.
- AWS access: an instance role (preferred) or a named profile limited to `s3:PutObject` on that prefix.
- 30-day retention: an S3 lifecycle rule on the prefix that expires objects after 30 days
  (set in the S3 console, "Management", "Lifecycle rules"). The script deletes nothing in S3.
- Ready-made files (owner installs them, nothing here runs by itself): `deploy/backup-lifecycle.json`
  is the 30-day expiry rule (edit `Prefix` to your backup prefix, then apply it with
  `aws s3api put-bucket-lifecycle-configuration --bucket <bucket> --lifecycle-configuration file://deploy/backup-lifecycle.json`).
  `deploy/systemd/usam-backup.service` and `.timer` run `backup.sh` daily at 03:15; copy them to
  `/etc/systemd/system/`, create `/etc/usam/backup.env` with the names above, then
  `systemctl enable --now usam-backup.timer`.
- The weekly restore test stays a manual step on purpose: it needs the private key, which must not
  live on the server. Put it in the owner's calendar.
- Or schedule daily with a cron line for the deploy user instead of the timer:
  `15 3 * * * EXPECTED_HOSTNAME=<hostname> BACKUP_S3_URI=<uri> BACKUP_GPG_RECIPIENT=<key id> /path/to/repo/deploy/backup.sh`
  Each run appends `backup name=<file> result=ok` (or `UPLOAD-FAILED`) to `deploy.log`.

Weekly restore test (owner or key holder, on the server, against a scratch database):
1. Download the newest object: `aws s3 ls <uri>/` then `aws s3 cp <uri>/<name> ~/usam-deploy/backups/`.
2. Decrypt and decompress to a custom-format dump on the server, using the private key brought in for
   this step only: for gpg `gpg --decrypt <name> | gunzip > ~/usam-deploy/backups/usam-restore.dump`,
   for age `age --decrypt -i <key file> <name> | gunzip > ~/usam-deploy/backups/usam-restore.dump`.
3. `EXPECTED_HOSTNAME=<hostname> deploy/restore-test.sh ~/usam-deploy/backups/usam-restore.dump`.
   It loads into `usam_restore_test` (never the live database), compares row counts and removes the scratch DB.
4. Delete the plain `usam-restore.dump` and remove the private key from the server.
Keep the `restore-test ... result=` line in `deploy.log` as the weekly proof.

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
- Last 14 dumps are kept (`KEEP_BACKUPS`), to bound disk use on a 50 GiB volume. Safety snapshots and
  dumps from failed deploys count too, but the dump named in the last `result=healthy` log line is never deleted.
  The snapshot just taken is never pruned. `KEEP_BACKUPS` must be a whole number of 1 or more; `0`, a
  negative number or text stops the script before any dump.
- Auto code rollback only when the release has no migrations, because old code on a new schema can fail worse.
- Health is checked in the `web` container, because nginx redirects port 80 to 443 and TLS state is unknown.
