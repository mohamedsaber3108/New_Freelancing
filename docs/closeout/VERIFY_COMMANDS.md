# Freelancing: verify commands (2026-12-05)

Main is `db9c0096deb3887776d2b449f73bda8de15d8625`. Live sha is unknown. Domain: `freelancing-platform.usamif.com` (`deploy/nginx.conf:41`). Server: AWS `Freelancing_Platform`, instance `i-0c164e71c11cd899b`, eu-north-1, host `ip-172-31-47-79`. Names only for secrets. Paste one block at a time.

## 1. On a laptop

```bash
git fetch --all --prune
git branch -r --no-merged origin/main
git rev-parse origin/main
```
Expected: 7 branches (`freelancing/feat-admin-overview`, `feat-admin-shell`, `feat-admin-users`, `feat-staffapi`, `feat-ui01-motion-fonts`, `fix-back-navigation`, `fix-legal-perm-wildcard`). Main: `693312f55bbabd8a0021f5cea0b498de02f4be1e` (docs-only merge of PR 21 on top of code `db9c0096deb3887776d2b449f73bda8de15d8625`). Another sha means main moved: this closeout is out of date.

## 2. On the server: which sha is live

Read-only. This answers REMAINING P1-1. Send the output to chat-3.

```bash
hostname
```
Expected: `ip-172-31-47-79`.

```bash
cat /home/ubuntu/usam/DEPLOYED_SHA
```
Expected: one sha. The sheet part 1 reads this file. If it is missing, the folder has no record (the old folder has no `.git`).

```bash
git -C /home/ubuntu/usam-git rev-parse HEAD
```
Expected: `db9c0096deb3887776d2b449f73bda8de15d8625` if the git copy from the sheet was made. "not a git repository" or "No such file" means that copy does not exist.

```bash
docker compose -f /home/ubuntu/usam/docker-compose.yml ps --format '{{.Name}} {{.Status}}'
```
Expected: 7 containers Up, db and redis healthy. Which compose folder runs (usam or usam-git) shows in the container labels:

```bash
docker inspect -f '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' usam-web-1
```
Expected: the folder that runs. Send it.

Migrations (6 new ones are the db9c009 set):

```bash
docker compose -f /home/ubuntu/usam/docker-compose.yml exec -T web python manage.py showmigrations accounts engagement marketplace platform_shared
```
Expected if db9c009 is live: all `[X]`, including accounts 0003_staff_mfa, 0004_mfa_enrolment_code, engagement 0002_proposal, marketplace 0002_moderationdecision, platform_shared 0003_message, 0004_copy_conversation_messages. Some `[ ]` means an older build runs.

Compare with main, on the laptop:

```bash
git merge-base --is-ancestor <live sha> origin/main
```
Exit 0 means the live sha is in main. Then `git log --oneline <live sha>..origin/main` lists what live lacks. Empty means live equals main.

## 3. Public checks (any computer)

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://freelancing-platform.usamif.com/health/
```
Expected: `200`. On 2026-12-05 14:06 UTC chat-3 got 200 and body `{"status":"ready","checks":{"database":"ok"}}`.

```bash
curl -s https://freelancing-platform.usamif.com/health/ready/
```
Expected: `{"status":"ready"...}` (route exists in `backend/config/urls.py`).

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://freelancing-platform.usamif.com/
```
Expected: `200`. Title on 2026-12-04: "USAM -- tell us what you need to get done".

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://freelancing-platform.usamif.com/admin/login/
```
Expected: `200` (Django admin login). Not run by me.

```bash
curl -s -o /dev/null -w "%{http_code}\n" "https://freelancing-platform.usamif.com/api/v1/services"
```
Expected: `200` or a JSON list. A service stays hidden until staff approve it (PR 8). Not run by me.

TLS expiry (REMAINING P1-2, expected "not after" later than 2026-12-17, ideally renewed):

```bash
echo | openssl s_client -servername freelancing-platform.usamif.com -connect freelancing-platform.usamif.com:443 2>/dev/null | openssl x509 -noout -enddate
```
Expected: `notAfter=` a date after 2026-12-17. On or before it: renew now.

DNS:

```bash
dig +short freelancing-platform.usamif.com
```
Expected: `16.171.254.49` (the instance IP in the audit).

## 4. Build and test (from a clone of main)

Backend (CI file `.github/workflows/backend-ci.yml`), in `backend/`:

```bash
flake8 apps config
pytest -q
```
Expected: pytest 455 passed, 1 xfailed (PR 13 head, per PRS). Not run on the merge commit.

Frontend (`.github/workflows/frontend-ci.yml`), in the repo root:

```bash
npm run lint:ci
npm run typecheck
npm run test:guard
npm run build
```
Expected: all exit 0 with `VITE_USE_REAL_API=true` set for the last one. Without it the production build must fail (PR 6 guard).

## 5. Redeploy

No sheet covers live to main when a build is already running from git. `DEPLOY_NOW_db9c009_part1..3` (in `/home/ec2-user/projects/usam-ops-status/outputs/freelancing/`) covers the old tarball stack in `/home/ubuntu/usam` to main `db9c009`. Use it only after section 2 shows what is live. The audit `DEPLOY_AUDIT_2026-12-04.md` lists its gaps (section 4) (no domain, no DNS or TLS check, no restore test, other table names). Do not use it as is.

Order (full text in the sheets, each block has "You should see"):

1. Part 1: check host, env names (value 1 = set), disk, database dump with `pg_restore --list`, message count, tar of the folder, tag old images `rollback-db9c009`, snapshot every volume. Backup comes first. Stop at the first failed check.
2. Part 2: clone the deploy key copy at `db9c0096deb3887776d2b449f73bda8de15d8625`, copy `.env` and `certs`, check volumes `usam_pgdata`, `usam_media`, `usam_staticfiles`, `docker compose build`, `manage.py check`, stop the old stack, migrate (6 lines), `docker compose up -d`, health `RESULT 200`.
3. Part 3: logs have 0 Traceback, message count the same, test-account checks, then undo if needed.

Undo A (code only): retag `rollback-db9c009` images to `latest`, start the old folder with `docker compose up -d --no-build`, health must give `RESULT 200`. The 6 new migrations stay in the database. Undo B (database restore) only if data is damaged: it drops anything written after the dump. Last way back: the EBS snapshots. Never remove a volume.
