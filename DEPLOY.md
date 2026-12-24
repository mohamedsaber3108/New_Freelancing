# DEPLOY: USAM Freelancing

Copy of the owner runbook. Source of truth: `docs/master-transformation/06_DEPLOY_AND_ROLLBACK.md`. The assistant never deploys; the owner runs every block.


Date: 2026-12-15. Server: `Freelancing_Platform`, instance `i-0c164e71c11cd899b`, eu-north-1, host `ip-172-31-47-79`, user `ubuntu`. Domain: `freelancing-platform.usamif.com`.
Nothing here was run by the assistant. Paste one block at a time. Stop when a block prints `STOP`. No block uses `exit`, so your SSH session stays open.
Compose project on the live host is `usam` (containers `usam-web-1`, `usam-db-1`, volume `usam_pgdata`).

## What this release contains

All work from the USAM Kiro Pack (specs 01 to 15) and the earlier PRs, integrated on `freelancing/integration-wave6` and released through one PR into `main`: [PR 75](https://github.com/mohamedsaber3108/New_Freelancing/pull/75). That PR holds waves 1 to 8 and every fix up to PR 74. Merge only PR 75.

Every new provider and feature is OFF by default: payments stay `mock`, AI engines stay rule-based,
search index, embeddings, referrals, analytics forwarder, lifecycle messages, WhatsApp, fraud scan and
message notifications are off. Staff turn them on later in the admin console.

New on the server after this deploy:

| Item | What |
|---|---|
| Containers | 11: db, redis, web, asgi (new, WebSockets), worker-critical, worker-default, worker-ai, worker-bulk (replace the old single worker), beat, frontend, nginx |
| nginx | new `/ws/` location for WebSockets (in `deploy/nginx.conf`) |
| Migrations | new tables and indexes, a ledger unique constraint and partial unique index, FSM/data migrations, `search.0001_extensions`, and the pgvector image change. Step 2b checks ledger duplicates before migrating |
| Python | Django 5.2.20 and the pinned packages in `backend/requirements/base.txt` |
| db image | `pgvector/pgvector:pg16` (Postgres 16 + vector extension; do the collation check in Step 3b) |

New `.env` names (values never in chat; all optional unless marked):

| Name | Needed | Value |
|---|---|---|
| `NUM_PROXIES` | yes | `1` |
| `GIT_SHA` | yes | set by the deploy step below |
| `PUBLIC_DOMAIN` | recommended | `freelancing-platform.usamif.com` (turns on the TLS expiry check) |
| `MFA_ENCRYPTION_KEY` | before staff enrol | Step 7 |
| `STAFF_MFA_REQUIRED` | later | `true` only after every staff user enrolled |
| `API_INTERNAL_URL` | already in compose | page meta for SEO |
| `ALLOWED_HOSTS` | yes, edit | must also contain `web` (the frontend server calls the API by that name), for example `freelancing-platform.usamif.com,web` |

## Manual items only you can do

| Item | What to provide |
|---|---|
| Payments | Paymob sandbox keys and the USD/settlement decisions; production stays on `mock` until then |
| AI | `AI_API_KEY` / provider choice and monthly budget |
| Legal | counsel-approved contract clauses, escrow wording and erasure rule |
| Fees and Pro | fee schedule numbers, Pro monthly/annual price, then `FREELANCER_PRO_ENABLED=true` |
| Calls and messaging | LiveKit URL/key/secret; WhatsApp Business templates and token; SES domain for email |
| Staging | a host for the k6 and 500-socket runs; do not run the load tests on live |
| Backups and files | S3 backup bucket/IAM/timer, upload bucket/CORS, and the ClamAV profile (2 GB RAM) if antivirus is required |
| Observability | Sentry DSNs, Grafana alert channel, PostHog host/key, Cloudflare/uptime monitor, and the observability compose profile |
| Referrals | reward amount and currency, then `REFERRALS_ENABLED=true` |
| Embedding model | model download/inference is verified; the default build (`PRELOAD_EMBEDDING_MODEL=true`) needs 4 GB free; `PRELOAD_EMBEDDING_MODEL=false` in `.env` builds without it (Step 1) |
| Privacy retention | enable `usam-privacy-retention` only after the erasure rule is approved; it deletes data |

The full list is in `PROGRESS.md` under `Needs from me`.

## Step 0. Owner, in the AWS console and GitHub (before anything else)

1. Check the TLS certificate (Step 1 has the command). On 2026-12-16 the live certificate was valid until 2027-03-05. If it ends within 14 days, renew it first with `deploy/EC2_DEPLOY.md` section 7.
2. EC2, Volumes: create a snapshot of every volume of `Freelancing_Platform`. Wait until it says Completed.
3. EC2, Elastic IPs: allocate one and associate it with `Freelancing_Platform`. It is free while attached to a running instance.
4. DNS: set the A record `freelancing-platform` to the Elastic IP. Set TTL to 300.
5. GitHub: wait for every check on [PR 75](https://github.com/mohamedsaber3108/New_Freelancing/pull/75) (`freelancing/integration-wave6` into `main`) to pass, then merge it. Do NOT merge PR 66 or the older integration PRs: their base is another integration branch, not `main`. After PR 75 is merged, close PRs 26 to 74 that are still open, without merging: their work is already inside PR 75.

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

### Disk space the host needs (check before every deploy)

The deploy builds a new backend image and a new frontend image next to the running ones, so the
old and the new images are on disk at the same time. Free space needed before the deploy:

| Item | Size |
|---|---|
| Backend image, `PRELOAD_EMBEDDING_MODEL=true` (default) | 3.81 GB on disk (951 MB compressed). Measured in the `Docker build` workflow, run 51086405211, `fea8842` |
| Backend image, `PRELOAD_EMBEDDING_MODEL=false` | 1.19 GB on disk (269 MB compressed). Same run |
| Frontend image | 409 MB on disk (102 MB compressed). Same run |
| Part of the default backend image that is the embedding model | 2.6 GB on disk (3.81 GB minus 1.19 GB): the weights (about 470 MB) plus CPU torch and its libraries |
| Headroom | 2x the sum of the new images (build layers and the old images stay until pruned) |

The seven backend services (web, asgi, beat, four workers) are built from one Dockerfile, so
their layers are shared and counted once. Observed on the EC2 host on 2026-12-22: `/` went from
45.9% to 55.8% of 47.35 GB (about 4.7 GB) after `docker compose build` of this release.

Rule: free space on `/` must be at least 2 x (backend image + frontend image) from the table
(default image: 2 x (3.81 + 0.41) = about 8.5 GB; slim image: 2 x (1.19 + 0.41) = about 3.2 GB).
If you deploy a newer commit, read the sizes from its `Docker build` job summary instead.
Check it right before Step 4:

```bash
df -h / | tail -1
```
Write down the `Avail` value. If it is below the rule, do not deploy: run `docker image prune -f`
(unused images only, no data) and check again. If it is still too small, either grow the EBS volume
(AWS console) or deploy the slim image below.

### Slim image: `PRELOAD_EMBEDDING_MODEL=false`

The default backend image contains the semantic-search model (about 470 MB of weights plus CPU
torch; 2.6 GB on disk together). To build without it, add this line to `/home/ubuntu/usam-git/.env` before Step 4:

```bash
grep -q '^PRELOAD_EMBEDDING_MODEL=' /home/ubuntu/usam-git/.env || echo 'PRELOAD_EMBEDDING_MODEL=false' >> /home/ubuntu/usam-git/.env
```
Effect: every backend service (web, asgi, workers, beat) is built without the model. Search keeps
working with keyword search (full text and trigram); a semantic search request returns keyword
results and the response says `mode_fallback: true`. The readiness check stays `200` and reports
`embeddings: no_encoder` when the search embeddings flag is on. Tested in
`backend/tests/test_embedding_baked.py` (`test_slim_image_semantic_search_falls_back_to_keyword_results`).
To go back to the model image, delete that line and deploy again.

```bash
echo | openssl s_client -connect freelancing-platform.usamif.com:443 -servername freelancing-platform.usamif.com 2>/dev/null | openssl x509 -noout -enddate
```
Expected: a date at least 14 days away (it was 2027-03-05 on 2026-12-16). If sooner, renew first (certbot step in `deploy/EC2_DEPLOY.md`, section 7).

## Step 2. On the server: database backup (own copy, before the script's copy)

```bash
mkdir -p ~/usam-deploy/backups && chmod 700 ~/usam-deploy ~/usam-deploy/backups
```

```bash
BK=~/usam-deploy/backups/manual-$(date -u +%Y%m%dT%H%M%SZ).dump; if docker exec usam-db-1 pg_dump -U usam -Fc usam > "$BK" && [ -s "$BK" ] && docker exec -i usam-db-1 pg_restore --list < "$BK" > /dev/null; then echo "OK backup: $BK"; ls -l "$BK"; else rm -f "$BK"; echo "STOP: backup failed. Do not continue."; fi
```
Expected: `OK backup:` and a file larger than 0 bytes. Write the path down: it is your rollback file.

## Step 2b. On the server: check the ledger has no duplicates (read only)

The release adds a unique rule on ledger entries. If the live database already has duplicates, that migration stops.

```bash
docker exec -i usam-db-1 psql -U usam -d usam -t -c "select count(*) from (select kind, reference from finance_ledger_transaction group by kind, reference having count(*) > 1) d;"
```
Expected: `0`. Any other number: STOP and send it to the assistant. Nothing has changed yet.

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
grep -q '^COMPOSE_PROJECT_NAME=' /home/ubuntu/usam-git/.env || echo 'COMPOSE_PROJECT_NAME=usam' >> /home/ubuntu/usam-git/.env; grep -q '^NUM_PROXIES=' /home/ubuntu/usam-git/.env || echo 'NUM_PROXIES=1' >> /home/ubuntu/usam-git/.env; grep -q '^PUBLIC_DOMAIN=' /home/ubuntu/usam-git/.env || echo 'PUBLIC_DOMAIN=freelancing-platform.usamif.com' >> /home/ubuntu/usam-git/.env; grep -E '^(COMPOSE_PROJECT_NAME|NUM_PROXIES|PUBLIC_DOMAIN)=' /home/ubuntu/usam-git/.env; grep -E '^ALLOWED_HOSTS=.*web' /home/ubuntu/usam-git/.env > /dev/null && echo "ALLOWED_HOSTS has web" || echo "EDIT: add ,web to ALLOWED_HOSTS in .env with nano"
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

## Step 3b. On the server: switch the db image and check collation (once)

This release changes the db image to `pgvector/pgvector:pg16`. The old EBS snapshot and the manual backup above are your rollback. This step starts the new image on the existing volume before the app deploy. Do it in a quiet window: `REINDEX` locks writes.

```bash
cd /home/ubuntu/usam-git && git fetch origin && SHA=$(git rev-parse origin/main) && echo "DB target $SHA" && git checkout --detach "$SHA" && docker compose pull db && docker compose up -d db
```
Expected: `usam-db-1` starts or is recreated on the same `usam_pgdata` volume. The running old app loses its database connection, so expect a short outage. No app container is intentionally restarted, but check `docker compose ps` and the site afterwards.

```bash
cd /home/ubuntu/usam-git && for i in $(seq 1 30); do if docker compose exec -T db pg_isready -U usam > /dev/null 2>&1; then echo "OK db ready"; break; fi; sleep 2; done
```
Expected: `OK db ready`.

```bash
cd /home/ubuntu/usam-git && docker compose exec -T db psql -U usam -d usam -tAc "SHOW lc_collate"
```
If the answer is `C` or `POSIX`, continue. If it is `en_US.utf8` or another locale, run this once:

```bash
cd /home/ubuntu/usam-git && docker compose exec -T db psql -U usam -d usam -c "REINDEX DATABASE usam;"
```
Expected: `REINDEX`. Migration `search.0001_extensions` creates `vector`, `pg_trgm` and `unaccent` in Step 4.

## Step 3c. Optional: staging load run (only when a staging host exists)

The k6 scripts in `deploy/load/` check the release against the targets (p95 under 800 ms, errors
under 1%). They refuse any address that is not localhost or does not contain `staging`, so they
cannot hit the live site by mistake. Run them from the repository folder on any machine with Docker.
Do not run them against production.

```bash
cd /home/ubuntu/usam-git && read -r -p "Staging address, for example https://staging.yoursite.com : " STAGING && for s in catalog search register; do docker run --rm -i -v "$PWD/deploy/load:/load:ro" grafana/k6 run -e BASE_URL="$STAGING" /load/$s.js || { echo "STOP: $s.js failed its thresholds. Do not deploy; send the output."; break; }; done
```
Expected: each script ends with `thresholds ... ✓` for every line. `register.js` takes about 3 minutes
(it makes one test account every 13 seconds because registration is throttled). `auth.js` and
`flows.js` need a staging test user and seeded ids: see `docs/perf/capacity.md`.
If a script fails, stop and send the output. After a clean run, add the figures to
`docs/perf/capacity.md` (date, commit, host size, RPS at the threshold); until a run is recorded
there, the capacity page says "not measured".

## Step 4. On the server: deploy

Before you run this step, confirm both:

1. The EBS snapshot from Step 0 says Completed, and the manual backup from Step 2 printed `OK backup:`.
   Take them BEFORE `migrate`: `deploy/deploy.sh` runs the migrations, and a migration cannot be
   undone by a code rollback. If either is missing, go back to Step 0 or Step 2 now.
2. `df -h / | tail -1` shows enough free space for the rule in "Disk space the host needs" (Step 1).

```bash
cd /home/ubuntu/usam-git && git fetch origin && SHA=$(git rev-parse origin/main) && echo "Deploying $SHA" && git log --oneline -8 origin/main
```
Check the top line is the merge of PR 75.

```bash
cd /home/ubuntu/usam-git && SHA=$(git rev-parse origin/main) && (grep -q '^GIT_SHA=' .env && sed -i "s/^GIT_SHA=.*/GIT_SHA=$SHA/" .env || echo "GIT_SHA=$SHA" >> .env) && EXPECTED_HOSTNAME=ip-172-31-47-79 EXPECTED_COMPOSE_PROJECT=usam FORCE=1 PUBLIC_HEALTH_URL=https://freelancing-platform.usamif.com/health/ready/ deploy/deploy.sh "$SHA"
```
What it does: checks host and `.env` (`ALLOWED_HOSTS` must contain `web`, or it stops before building), takes its own database snapshot (in `~/usam-deploy/backups`), checks out the commit, then **runs the deploy script of that commit** (so the new `lib.sh` is used, not the old one that was loaded before the checkout), builds, starts, restarts nginx, applies all pending migrations (including `search.0001_extensions`), waits for `/health/ready/`, checks the public `/sitemap.xml` (must be 200) and a `/ws/` handshake (must not be a 5xx), and writes `~/usam-deploy/deploy.log`. It prints `Deploy OK` on success.

If you moved the checkout by hand before running the script (for example `git checkout --detach <sha>` to get the newest scripts), tell it which commit was live: `DEPLOY_PREVIOUS=<live sha> deploy/deploy.sh <sha>`. Without it, "previous" would be the new commit and a rollback would go nowhere. (2026-12-23: the first deploy of this release ran the old `lib.sh`, nginx was not restarted and `/ws/` returned 502 until `docker compose restart nginx`; and `ALLOWED_HOSTS` lacked `web`, so `/sitemap.xml` returned 503.) It will print `Schema change: yes`. The first build after this release takes longer (new Python packages).
The build takes several minutes and needs free disk. If it prints `FAILED`, go to Rollback.

After `up`, the script restarts nginx (`compose restart nginx`). nginx looks up `frontend`, `web` and `asgi` only when it starts. A container that compose re-creates gets a new address, and a running nginx keeps calling the old one. That gave a 502 on every page while `/health/` stayed 200 (2026-12-22, after a manual `docker compose build` and `up -d`: the nginx log said `connect() failed (111: Connection refused) ... upstream: "http://172.18.0.3:3000/"`). If you ever re-create a service by hand, run `docker compose restart nginx` afterwards. It keeps the container and all data.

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
docker compose -f /home/ubuntu/usam-git/docker-compose.yml exec -T web python manage.py showmigrations --plan | grep -c "\[ \]"
```
Expected: `0` (no migration left unapplied).

```bash
curl -s https://freelancing-platform.usamif.com/health/ready/
```
Expected: `"status":"ready"` and `"sha":` equal to the sha you deployed.

```bash
docker compose -f /home/ubuntu/usam-git/docker-compose.yml logs --tail=20 asgi worker-critical beat
```
Expected: no `Error` or `Traceback` lines. Beat logs `DatabaseScheduler`.

Security check (the fixed holes). Both must be refused:

```bash
curl -s -o /dev/null -w "fund without login: %{http_code}\n" -X POST https://freelancing-platform.usamif.com/api/v1/engagement/fund -H 'Content-Type: application/json' -d '{"checkoutId":"00000000-0000-0000-0000-000000000000"}'
```
Expected: `401` or `403`.

```bash
curl -s -o /dev/null -w "webhook unsigned: %{http_code}\n" -X POST https://freelancing-platform.usamif.com/api/v1/webhooks/stripe -H 'Content-Type: application/json' -d '{"type":"payment_intent.succeeded","data":{"object":{"id":"x"}}}'
```
Expected: `503` when `STRIPE_WEBHOOK_SECRET` is unset, or `400` when it is set and the signature is bad. Never `200`.

Browser check (you, 5 minutes), in a private window: the home page has no "6 days / 94% / 38" strip; `/admin-mfa` opens; sign in as a freelancer, open Settings, change the headline, Save, reload: it stays; Analytics shows `No data yet` instead of `0%`; Messages opens without an error.

## Step 6. After success

```bash
mkdir -p /home/ubuntu/usam-deploy && if [ -f /home/ubuntu/usam/DEPLOYED_SHA ]; then cp /home/ubuntu/usam/DEPLOYED_SHA /home/ubuntu/usam-deploy/DEPLOYED_SHA; fi && mv /home/ubuntu/usam /home/ubuntu/usam-old-tarball && echo "OK old folder renamed (kept, not deleted)"
```
Before future deploys, read the live SHA from `/home/ubuntu/usam-deploy/DEPLOYED_SHA` (or the deploy log), not from the renamed folder. Also check that no backup timer or certbot renewal writes into `usam-old-tarball/certs`; point them at `usam-git`.
From now on deploy only from `/home/ubuntu/usam-git`. Keep `usam-old-tarball` for at least 14 days.

## Step 7. Staff two-step verification (after the deploy, one person at a time)

1. Generate a key on the server and add it to `.env` only if no key line exists (do not paste it in chat):
```bash
cd /home/ubuntu/usam-git && if grep -q '^MFA_ENCRYPTION_KEY=' .env; then echo "MFA key line already exists; keeping it"; else python3 -c "import base64,os;print('MFA_ENCRYPTION_KEY='+base64.urlsafe_b64encode(os.urandom(32)).decode())" >> .env && echo "OK key added"; fi
```
2. Recreate the web and realtime containers so they read the key:
```bash
cd /home/ubuntu/usam-git && docker compose up -d web asgi worker-critical worker-default worker-ai worker-bulk beat
```
3. For each staff user, issue a one-time setup code:
```bash
cd /home/ubuntu/usam-git && read -r -p "Staff email: " STAFF_EMAIL && docker compose exec -T web python manage.py issue_mfa_enrol_code "$STAFF_EMAIL"
```
The user opens `/admin-mfa`, enters email, password and the code, adds the key to an authenticator app, types the 6-digit code, and saves the recovery codes.
4. Only after every staff user has enrolled, set `STAFF_MFA_REQUIRED=true` in `.env` and run `docker compose up -d web asgi worker-critical worker-default worker-ai worker-bulk beat` again. Before that, staff can still sign in without a code.

## Rollback

Code only (does not undo migrations or the pgvector image). Use it for an application bug with unchanged data:

```bash
cd /home/ubuntu/usam-git && PREV=$(tail -n 5 ~/usam-deploy/deploy.log | grep -o 'previous=[0-9a-f]*' | tail -n 1 | cut -d= -f2); echo "Previous sha: $PREV"
```
If it prints a sha:

```bash
cd /home/ubuntu/usam-git && PREV=$(tail -n 5 ~/usam-deploy/deploy.log | grep -o 'previous=[0-9a-f]*' | tail -n 1 | cut -d= -f2) && EXPECTED_HOSTNAME=ip-172-31-47-79 EXPECTED_COMPOSE_PROJECT=usam deploy/rollback.sh "$PREV"
```

If data, indexes or the pgvector migration look wrong, do not rely on code-only rollback. Restore the database and use the pre-3b snapshot as described in `deploy/RUNBOOK.md`; that also handles the db image change.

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
| Postgres migration `platform_shared 0005` | Superseded by the release migration set; CI runs all migrations on the pgvector PostgreSQL service. Live data was not tested |
| Live pgvector collation/REINDEX and extension migration | CI uses the pgvector image; the live volume, collation and reindex were not tested on the server |
| Real payment, AI, LiveKit, WhatsApp and ClamAV services | Need owner accounts/services; adapters and flags are tested with mocks or a fake clamd socket |
| Docker image build | No Docker on this host. `.github/workflows/docker-ci.yml` builds both backend variants and the frontend image and starts db, redis, web and the workers; until that workflow has a green run, the image build is not verified. The ClamAV compose profile was not started |
| Browser, RTL and e2e checks of the new screens | 824 axe checks and 393 node tests passed. A full click-through against the real backend was not run; Paymob sandbox and staging load runs remain blocked |
