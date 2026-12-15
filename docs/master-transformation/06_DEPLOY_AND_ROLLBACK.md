# Deploy and rollback: Freelancing (owner runs every step)

Date: 2026-12-12. Server: `Freelancing_Platform`, instance `i-0c164e71c11cd899b`, eu-north-1, host `ip-172-31-47-79`, user `ubuntu`. Domain: `freelancing-platform.usamif.com`.
Nothing here was run by the assistant. Paste one block at a time. Stop when a block prints `STOP`. No block uses `exit`, so your SSH session stays open.
Compose project on the live host is `usam` (containers `usam-web-1`, `usam-db-1`, volume `usam_pgdata`).

## What this release contains

| PR | Change | Needs on the server |
|---|---|---|
| 26 | Docs only | nothing |
| 27 | `restart: unless-stopped` on db, redis, web, worker, beat | containers are recreated |
| 29 | Funding needs login, server price, no double funding, unsigned Stripe webhook refused (503) | nothing |
| 30 | Staff two-step screen `/admin-mfa`, code field on sign-in. Compose now passes `MFA_ENCRYPTION_KEY` and `STAFF_MFA_REQUIRED` from `.env` | `MFA_ENCRYPTION_KEY` in `.env` before first staff enrolment (Step 7) |
| 31 | Freelancer settings are saved. Replaces PR 28 (close 28) | one migration: `platform_shared 0005` (adds one table) |
| 32 | Real analytics, honest empty pages | nothing |
| 33 | A milestone is accepted once, only by the client. Client requests are private. Milestones of funded orders become funded | one data migration: `engagement 0003` (changes `payment` on old milestones, no table change) |
| 34 | No invented numbers on the site. Case studies marked Example. Honest pricing FAQ | nothing |

## Step 0. Owner, in the AWS console (before anything else)

1. EC2, Volumes: create a snapshot of every volume of `Freelancing_Platform`. Wait until it says Completed.
2. EC2, Elastic IPs: allocate one and associate it with `Freelancing_Platform`. It is free while attached to a running instance.
3. DNS: set the A record `freelancing-platform` to the Elastic IP. Set TTL to 300.
4. GitHub: merge PRs 26, 27, 29, 30, 31, 32, 33, 34 in this order, one at a time. Close PR 28 without merging. After each merge, if GitHub says the branch is behind main, press Update branch and wait for it to finish.

## Step 1. On the server: read only

```bash
hostname
```
Expected: `ip-172-31-47-79`.

```bash
cat /home/ubuntu/usam/DEPLOYED_SHA 2>/dev/null || echo "no DEPLOYED_SHA file"
```

```bash
docker compose -f /home/ubuntu/usam/docker-compose.yml ps --format '{{.Name}} {{.Status}}'
```
Expected: 7 containers `Up`. If db or redis are not Up: `sudo docker start usam-db-1 usam-redis-1`, wait 15 seconds, then `sudo docker start usam-web-1 usam-worker-1 usam-beat-1`.

```bash
df -h / | tail -1
```
Expected: less than 80% used. At 89% the last deploy nearly filled the disk. If above 80%: `docker image prune -f` (removes unused images only, no data).

```bash
echo | openssl s_client -connect freelancing-platform.usamif.com:443 -servername freelancing-platform.usamif.com 2>/dev/null | openssl x509 -noout -enddate
```
Expected: a date after 2026-12-17. If it is on or before that date, renew the certificate before the deploy (certbot step in `deploy/EC2_DEPLOY.md`, section 7).

## Step 2. On the server: database backup (own copy, before the script's copy)

```bash
mkdir -p ~/usam-deploy/backups && chmod 700 ~/usam-deploy ~/usam-deploy/backups
```

```bash
BK=~/usam-deploy/backups/manual-$(date -u +%Y%m%dT%H%M%SZ).dump; if docker exec usam-db-1 pg_dump -U usam -Fc usam > "$BK" && [ -s "$BK" ] && docker exec -i usam-db-1 pg_restore --list < "$BK" > /dev/null; then echo "OK backup: $BK"; ls -l "$BK"; else rm -f "$BK"; echo "STOP: backup failed. Do not continue."; fi
```
Expected: `OK backup:` and a file larger than 0 bytes. Write the path down: it is your rollback file.

## Step 3. On the server: get the code as a git checkout (once)

The old folder `/home/ubuntu/usam` has no `.git`. The scripts need a git checkout. This block clones next to it. It changes nothing on the running site.

Prerequisite: a read-only deploy key for the repo at `~/.ssh/freelancing_deploy`. Check:

```bash
ls -l ~/.ssh/freelancing_deploy
```
If the file is missing: GitHub, repo Settings, Deploy keys, add a read-only key, and place the private half on the server with mode 600. Do not paste a key into any chat.

```bash
if [ -d /home/ubuntu/usam-git/.git ]; then echo "usam-git already exists, skipping clone"; else GIT_SSH_COMMAND='ssh -i ~/.ssh/freelancing_deploy -o IdentitiesOnly=yes' git clone git@github.com:mohamedsaber3108/New_Freelancing.git /home/ubuntu/usam-git && echo "OK cloned"; fi
```

```bash
cp -n /home/ubuntu/usam/.env /home/ubuntu/usam-git/.env && cp -an /home/ubuntu/usam/certs /home/ubuntu/usam-git/certs && echo "OK env and certs copied"
```

```bash
grep -q '^COMPOSE_PROJECT_NAME=' /home/ubuntu/usam-git/.env || echo 'COMPOSE_PROJECT_NAME=usam' >> /home/ubuntu/usam-git/.env; grep -q '^NUM_PROXIES=' /home/ubuntu/usam-git/.env || echo 'NUM_PROXIES=1' >> /home/ubuntu/usam-git/.env; grep -E '^(COMPOSE_PROJECT_NAME|NUM_PROXIES)=' /home/ubuntu/usam-git/.env
```
Expected: `COMPOSE_PROJECT_NAME=usam` and `NUM_PROXIES=1`. This keeps the same database volume (`usam_pgdata`). A different project name would start an empty database.

Check the names the script needs are present (values are not printed):

```bash
for n in SECRET_KEY POSTGRES_PASSWORD ALLOWED_HOSTS CORS_ALLOWED_ORIGINS MFA_ENCRYPTION_KEY; do if grep -qE "^$n=.+" /home/ubuntu/usam-git/.env; then echo "present: $n"; else echo "MISSING: $n"; fi; done
```
`MFA_ENCRYPTION_KEY` may be missing: it is only needed before staff enrol (Step 7). The other four must be present. If one is missing, STOP and add it to `/home/ubuntu/usam-git/.env` with `nano`.

Point the checkout at the commit that is live now, so the script sees the real schema change:

```bash
cd /home/ubuntu/usam-git && git fetch origin && LIVE=$(cat /home/ubuntu/usam/DEPLOYED_SHA 2>/dev/null); if [ -n "$LIVE" ] && git cat-file -e "$LIVE^{commit}" 2>/dev/null; then git checkout --detach "$LIVE" && echo "OK at $LIVE"; else git checkout --detach 0492079f9714d48f7c5957b04b3e88d5fef2c2ea && echo "OK at fallback 0492079 (no usable DEPLOYED_SHA)"; fi
```

## Step 4. On the server: deploy

```bash
cd /home/ubuntu/usam-git && git fetch origin && SHA=$(git rev-parse origin/main) && echo "Deploying $SHA" && git log --oneline -8 origin/main
```
Check the top lines are the merges of PRs 26 to 34 (28 is closed, not merged).

```bash
cd /home/ubuntu/usam-git && SHA=$(git rev-parse origin/main) && EXPECTED_HOSTNAME=ip-172-31-47-79 EXPECTED_COMPOSE_PROJECT=usam FORCE=1 PUBLIC_HEALTH_URL=https://freelancing-platform.usamif.com/health/ready/ deploy/deploy.sh "$SHA"
```
What it does: checks host and `.env`, takes its own database snapshot (in `~/usam-deploy/backups`), builds, starts, migrates (`platform_shared 0005`), waits for `/health/ready/`, writes `~/usam-deploy/deploy.log`. It prints `Deploy OK` on success. It will print `Schema change: yes`.
The build takes several minutes and needs free disk. If it prints `FAILED`, go to Rollback.

## Step 5. Check it worked

```bash
docker compose -f /home/ubuntu/usam-git/docker-compose.yml ps --format '{{.Name}} {{.Status}} {{.Image}}'
```
Expected: 11 containers `Up`.

```bash
docker inspect -f '{{.Name}} {{.HostConfig.RestartPolicy.Name}}' usam-db-1 usam-redis-1 usam-web-1 usam-asgi-1 usam-worker-critical-1 usam-worker-default-1 usam-worker-ai-1 usam-worker-bulk-1 usam-beat-1 usam-frontend-1 usam-nginx-1
```
Expected: `unless-stopped` for all eleven. The old `usam-worker-1` is gone: the deploy removes it (`--remove-orphans`, containers only, never volumes).

```bash
docker compose -f /home/ubuntu/usam-git/docker-compose.yml exec -T web python manage.py showmigrations platform_shared
```
Expected: `[X] 0005_freelancer_preferences`.

```bash
docker compose -f /home/ubuntu/usam-git/docker-compose.yml exec -T web python manage.py showmigrations engagement
```
Expected: `[X] 0003_milestones_of_funded_orders_are_funded`.

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://freelancing-platform.usamif.com/health/ready/
```
Expected: `200`.

Security check (the fixed holes). Both must be refused:

```bash
curl -s -o /dev/null -w "fund without login: %{http_code}\n" -X POST https://freelancing-platform.usamif.com/api/v1/engagement/fund -H 'Content-Type: application/json' -d '{"checkoutId":"00000000-0000-0000-0000-000000000000"}'
```
Expected: `401` or `403`.

```bash
curl -s -o /dev/null -w "webhook unsigned: %{http_code}\n" -X POST https://freelancing-platform.usamif.com/api/v1/webhooks/stripe -H 'Content-Type: application/json' -d '{"type":"payment_intent.succeeded","data":{"object":{"id":"x"}}}'
```
Expected: `503`.

Browser check (you, 3 minutes): open the site in a private window, sign in as a freelancer, open Settings, change the headline, press Save settings, reload: the headline stays. Open Analytics: you see `No data yet` instead of `0%`.

## Step 6. After success

```bash
mv /home/ubuntu/usam /home/ubuntu/usam-old-tarball && echo "OK old folder renamed (kept, not deleted)"
```
From now on deploy only from `/home/ubuntu/usam-git`. Keep `usam-old-tarball` for at least 14 days.

## Step 7. Staff two-step verification (after the deploy, one person at a time)

1. Generate a key on the server and add it to `.env` (do not paste it in chat):
```bash
cd /home/ubuntu/usam-git && python3 -c "import base64,os;print('MFA_ENCRYPTION_KEY='+base64.urlsafe_b64encode(os.urandom(32)).decode())" >> .env && echo "OK key added"
```
2. Recreate the web container so it reads the key:
```bash
cd /home/ubuntu/usam-git && docker compose up -d web worker-critical worker-default worker-ai worker-bulk beat
```
3. For each staff user, issue a one-time setup code:
```bash
cd /home/ubuntu/usam-git && docker compose exec -T web python manage.py issue_mfa_enrol_code STAFF_EMAIL_HERE
```
Replace `STAFF_EMAIL_HERE` with the staff email. The user opens `/admin-mfa`, enters email, password and the code, adds the key to an authenticator app, types the 6-digit code, and saves the recovery codes.
4. Only after every staff user has enrolled, set `STAFF_MFA_REQUIRED=true` in `.env` and run `docker compose up -d web worker-critical worker-default worker-ai worker-bulk beat` again. Before that, staff can still sign in without a code.

## Rollback

Code only (this release has one new table, which old code ignores, so code rollback is safe):

```bash
cd /home/ubuntu/usam-git && PREV=$(tail -n 5 ~/usam-deploy/deploy.log | grep -o 'previous=[0-9a-f]*' | tail -n 1 | cut -d= -f2); echo "Previous sha: $PREV"
```
If it prints a sha:

```bash
cd /home/ubuntu/usam-git && PREV=$(tail -n 5 ~/usam-deploy/deploy.log | grep -o 'previous=[0-9a-f]*' | tail -n 1 | cut -d= -f2) && EXPECTED_HOSTNAME=ip-172-31-47-79 EXPECTED_COMPOSE_PROJECT=usam deploy/rollback.sh "$PREV"
```

Code and data (only if data is damaged; anything written after the backup is lost; get the owner's OK first):

```bash
ls -1t ~/usam-deploy/backups | head -5
```
Pick the file you want, then:
```bash
cd /home/ubuntu/usam-git && EXPECTED_HOSTNAME=ip-172-31-47-79 EXPECTED_COMPOSE_PROJECT=usam deploy/rollback.sh --restore ~/usam-deploy/backups/FILE_NAME_HERE --yes-overwrite-live-db PREVIOUS_SHA_HERE
```
Replace `FILE_NAME_HERE` and `PREVIOUS_SHA_HERE` with real values. The user-upload volume `usam_media` is not in any dump. The EBS snapshot from Step 0 covers it.

Emergency, site down and the scripts fail: start the old containers by hand.
```bash
sudo docker start usam-db-1 usam-redis-1
```
Wait 15 seconds, then:
```bash
sudo docker start usam-web-1 usam-asgi-1 usam-worker-critical-1 usam-worker-default-1 usam-worker-ai-1 usam-worker-bulk-1 usam-beat-1 usam-frontend-1 usam-nginx-1
```
If those names do not exist (you are still on the old build), use:
```bash
sudo docker start usam-web-1 usam-worker-1 usam-beat-1 usam-frontend-1 usam-nginx-1
```

## Not verified by the assistant

| Item | Why |
|---|---|
| The live sha and the state of `/home/ubuntu/usam` | No server access from the assistant's host |
| That the deploy key exists on the server | Only the server can show it |
| `deploy/deploy.sh` on the real host | Only tested offline (`deploy/tests/test-deploy.sh`), not run today |
| Postgres migration `platform_shared 0005` | Tested on SQLite only. It adds one table, no data change |
| Browser, RTL and e2e checks of the new screens | Not run |
