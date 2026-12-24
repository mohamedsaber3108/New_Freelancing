# Owner actions: everything only the owner can do

Date: 2026-12-23. `main` = `c7858cf`. Names only: never write a key, password or token into this file, a chat or a pull request. Every variable name below was read from the code or docs on `main` with `git grep`; the file that defines it is named next to it.

Branch protection and closing pull requests are done by the Lead and are not listed. Turning on semantic search is in `docs/search-embeddings.md` (the Lead's C3 note); it is not repeated here.

## How to change a setting on the live server (used by every item below)

The live server is `ip-172-31-47-79` (instance `Freelancing_Platform`, eu-north-1, user `ubuntu`). The repository checkout is `/home/ubuntu/usam-git`. Settings live in `/home/ubuntu/usam-git/.env`.

Step 1. Open an SSH session to the server, then confirm you are on the right machine:

```bash
hostname # done
```
It must print `ip-172-31-47-79`. If it prints anything else, stop: you are on another server.

Step 2. Open the settings file and type each value inside the editor (never in chat). Add the line if the name is not there, change it if it is. Save with Ctrl+O, Enter, then leave with Ctrl+X:

```bash
nano /home/ubuntu/usam-git/.env # done
```

Step 3. Check the name is in the file (this prints only the names, not the values):

```bash
grep -o -E '^[A-Z_]+=' /home/ubuntu/usam-git/.env # done
```

Step 4. Restart the services that read the file (this is the same command as `DEPLOY.md` Step 7):

```bash
cd /home/ubuntu/usam-git && docker compose up -d web asgi worker-critical worker-default worker-ai worker-bulk beat # done
```

Step 5. Restart nginx so it finds the re-created containers (`DEPLOY.md`, end of Step 4):

```bash
cd /home/ubuntu/usam-git && docker compose restart nginx # done
```

Step 6. Check the site is up and the sha is the one you expect:

```bash
curl -s https://freelancing-platform.usamif.com/health/ready/ # done
```

Items that say "frontend build" need a rebuild of the frontend image, which is a deploy (`DEPLOY.md` Step 4), not only a restart.

---

## 1. MPGS test merchant from Bank of Alexandria

- Unlocks: real card payments (spec 06 task 13). Today the default gateway is `mock` (`backend/config/settings/base.py:436`), and no real MPGS call has ever been made (`docs/payments-mpgs-test.md`, every row NOT RUN).
- Needed from the bank: a test merchant id, API password, notification secret, gateway host name (host only, no `https://`), API version 100, and the test cards (success, decline, 3-D Secure pass and fail).
- Names to set (`backend/config/settings/base.py:456-475`, `docs/payments-config.md`):
  - `PAYMENT_GATEWAY=mpgs`
  - `MPGS_MERCHANT_ID`
  - `MPGS_API_PASSWORD`
  - `MPGS_NOTIFICATION_SECRET`
  - `MPGS_GATEWAY_HOST`
  - `MPGS_API_VERSION=100`
  - `PAYMENT_RETURN_URL`: `https://<public host>/checkout/return` (route `src/routes/checkout.return.tsx`)
  - `PAYMENT_NOTIFICATION_URL`: `https://<public host>/api/v1/finance/webhooks/mpgs` (`backend/apps/finance/urls.py:110`)
  - Optional, with defaults: `MPGS_INTERACTION_OPERATION` (`PURCHASE`), `MPGS_MERCHANT_NAME` (`USAM`), `MPGS_CURRENCIES` (`EGP`), `MPGS_ABANDON_AFTER_MINUTES` (60).
- Steps:
  1. Ask the bank for the items above. Do the first run on a staging host with a public HTTPS address (the gateway cannot call localhost). The staging host does not exist yet (see item 15). On the live host, only do this after the staging rows pass.
  2. In the bank's Merchant Administration: turn on webhook notifications, point them at the notification URL, and send the same secret in the header `X-Notification-Secret`.
  3. On the host, set the names above with "How to change a setting". Production refuses to start with `mpgs` and a missing value (`backend/tests/test_payments_mpgs.py::test_production_refuses_to_boot_with_mpgs_and_a_missing_value`), so a typo shows up at once as a failed start.
  4. Fund one small EGP milestone (for example 10.00) and run `docs/payments-mpgs-test.md` row by row (20 rows). Write what you saw in each row. Mark a row only when you saw the result.
  5. Only after every row passes, repeat steps 3 to 4 on the live host with production credentials.
- Check: row 1 "Success" shows "Payment received", intent `succeeded`, one escrow ledger posting.

## 2. The bank's bulk transfer file template

- Unlocks: weekly payouts by a file the bank accepts (spec 06 task 7). Today the file is a generic CSV with the columns `reference, destination_kind, destination_mask, amount, currency` (`backend/apps/billing/batches.py:163`). It carries a masked destination only and is not the Bank of Alexandria template. Velocity limits are not built (`batches.py:12`).
- Needed: the bank's bulk-transfer file template (column order, account number format, file type) and your decision to put full account numbers in the file.
- Steps: ask the bank for the template and a sample file; send both to the Lead. The Lead builds the exporter. No variable to set.

## 3. Elastic IP and DNS

- Unlocks: the site address survives a stop and start of the instance. On 2026-12-08 the site went down because the public IP changed (`docs/ops/OWNER_CHECKLIST.md` section 1).
- Needed: access to the AWS console (region eu-north-1) and to the DNS zone of `usamif.com`.
- Steps (`DEPLOY.md` Step 0 items 3 and 4):
  1. EC2, Elastic IPs: allocate one and associate it with `Freelancing_Platform`. It is free while attached to a running instance. Release no other address.
  2. DNS: set the A record `freelancing-platform` to the Elastic IP. Set the TTL to 300 first.
  3. Check from the server `ip-172-31-47-79`: `ALLOWED_HOSTS`, `FRONTEND_URL` and any allow-list that held the old address still match (`DEPLOY.md` line 38 says `ALLOWED_HOSTS` must also contain `web`).
  4. Test in a quiet window: stop and start the instance and confirm `https://freelancing-platform.usamif.com/health/ready/` answers again.
- Cloudflare and an outside uptime monitor are in `docs/ops/OWNER_CHECKLIST.md` sections 2 to 4.

## 4. AI key and monthly budget

- Unlocks: model answers for the Dalel engines (spec 05) and the AI recap and vetting scoring. All 12 engines are seeded as rule-based and disabled (`docs/ai-gateway.md`, migration `ai/0003_seed_engines`).
- Needed: an Anthropic key, or an OpenAI-compatible key and base URL; the monthly budget number you accept.
- Names: `ANTHROPIC_API_KEY` (`backend/config/settings/base.py:490`), or `AI_API_KEY` with `AI_BASE_URL` (`base.py:484-485`). Budget defaults are in `base.py:496-499`: `AI_BUDGET_USER_DAILY_USD` (0.5), `AI_BUDGET_ORG_MONTHLY_USD` (25), `AI_BUDGET_ENGINE_DAILY_USD` (10), `AI_BUDGET_GLOBAL_MONTHLY_USD` (300). Optional: `LANGFUSE_ENABLED` (default false).
- Steps:
  1. Set the key name on the server with "How to change a setting".
  2. Django admin (`/admin/`, or the path in `ADMIN_URL`): add an `AIPricing` row for the model (USD per million tokens). A model with no price is never called.
  3. Django admin: edit the engine's `AIEngineConfig`: `adapter` (`anthropic` or `openai_compatible`), `model`, then `enabled`. Switch on one engine first.
  4. Set the budgets on the admin Config page (`/admin/config`, the saved value `ai.budgets_usd` overrides the environment, `backend/apps/core/runtime_config.py:23`). Over a limit the user gets the rule-based answer and no model call is made.
- Note: `docs/ai-gateway.md` still says 20 to 32 eval cases per engine. Each of the 12 sets has 50 lines on `main`.

## 5. LiveKit (video calls)

- Unlocks: call rooms and consented recording (spec 07 task 11). Off by default.
- Needed: a LiveKit project, its URL, API key and secret; for recording, an S3 bucket for LiveKit Egress.
- Names (`backend/config/settings/base.py:577-588`, `docs/calls.md`): `CALLS_ENABLED=true`, `LIVEKIT_URL` (starts with `wss://`), `LIVEKIT_API_URL` (starts with `https://`), `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`. For recording: `CALL_RECORDING_BUCKET`, `CALL_RECORDING_REGION`, `CALL_RECORDING_ACCESS_KEY`, `CALL_RECORDING_SECRET`.
- Steps: create the LiveKit project, then set the names with "How to change a setting". Open one call between two test accounts. Never call a real server before that.

## 6. WhatsApp (Meta business account)

- Unlocks: WhatsApp notifications (spec 07 task 8) and lifecycle messages (spec 15 task 7). Off by default.
- Needed: a Meta business account, a WhatsApp Business phone number, and approved templates (utility templates in English and Arabic with one body variable each; marketing templates for lifecycle rules) (`docs/notifications.md`).
- Names (`backend/config/settings/base.py:564-572`): `WHATSAPP_ENABLED=true`, `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`; optional `WHATSAPP_API_VERSION` (`v21.0`), `WHATSAPP_API_BASE`, `WHATSAPP_TIMEOUT_SECONDS`; for lifecycle rules also `LIFECYCLE_WHATSAPP_ENABLED=true`.
- Steps: get the templates approved in Meta Business Manager, set the names, then in admin Growth, Lifecycle rules, type each rule's template name. A rule with no template name sends nothing.

## 7. Email through SES

- Unlocks: real email (spec 07 task 7, spec 15 task 7). Today the console backend prints and sends nothing (`EMAIL_BACKEND` default, `backend/config/settings/base.py:505`).
- Needed: an AWS SES verified domain (and the sender address on it), and production access (out of the SES sandbox).
- Names: `EMAIL_BACKEND=anymail.backends.amazon_ses.EmailBackend`, `AWS_SES_REGION`, `DEFAULT_FROM_EMAIL`, `ANYMAIL_WEBHOOK_SECRET` (turns the bounce webhook on), and `SITE_URL` for unsubscribe links. AWS credentials come from an instance role (`docs/notifications.md`).
- Steps: verify the domain in the SES console (add the DNS records SES shows), request production access, set the names, then point the SES event destination (SNS topic) at `https://<user>:<secret>@<host>/api/v1/webhooks/email/amazon_ses/tracking/` as in `docs/notifications.md`.

## 8. Backups to S3

- Unlocks: a daily off-site database backup and a 30-day retention rule (spec 01 task 9). Nothing is installed on the server today.
- Needed: a private S3 bucket (Block Public Access on, default encryption on), an instance role that may `s3:PutObject` on the backup prefix, and a gpg or age key pair whose private half stays off the server (`deploy/RUNBOOK.md`, "Backup and restore").
- Names: `BACKUP_S3_URI` (`s3://<bucket>/<prefix>`), and exactly one of `BACKUP_GPG_RECIPIENT` or `BACKUP_AGE_RECIPIENT` (`deploy/backup.sh:19-26`).
- Steps (on `ip-172-31-47-79`):
  1. Apply the 30-day rule: edit `Prefix` in `/home/ubuntu/usam-git/deploy/backup-lifecycle.json`, then run `aws s3api put-bucket-lifecycle-configuration` with that file (the exact line is in `deploy/RUNBOOK.md`).
  2. Create `/etc/usam/backup.env` with the three names above.
  3. Copy `deploy/systemd/usam-backup.service` and `usam-backup.timer` to `/etc/systemd/system/`, then run `sudo systemctl enable --now usam-backup.timer`. The timer runs `backup.sh` daily at 03:15.
  4. Run the weekly restore test with the private key (`deploy/restore-test.sh`); keep the `restore-test ... result=` line in `~/usam-deploy/deploy.log`.

## 9. Sentry and uptime monitoring

- Unlocks: error reports with the release set to the git sha (spec 13 task 6), and an outside check that the site is up.
- Needed: a Sentry (or GlitchTip) project for the backend and one for the frontend, each with a DSN; an uptime service account.
- Names: backend `SENTRY_DSN` (`backend/config/settings/production.py:91`). Frontend `VITE_SENTRY_DSN` is read when the frontend is built (`src/lib/sentry.ts:22`). `Dockerfile.frontend` and `docker-compose.yml` pass only `VITE_GIT_SHA` today, so a frontend DSN set in `.env` does not reach the build: this needs a small code change first (a build argument), which is the Lead's, not yours.
- Steps: create the projects, set `SENTRY_DSN` with "How to change a setting", then check an error arrives. Uptime monitor: follow `docs/ops/OWNER_CHECKLIST.md` section 3 (`/health/live/`, `/health/ready/`, the home page, alert after 2 failed checks).

## 10. Fee schedule and Freelancer Pro prices

- Unlocks: your own fee numbers and the Pro plan. The code uses 10% platform fee, 2.9% processing, 15% rush, and no Pro price (`backend/apps/finance/models.py:37-48`). No Pro price row is seeded on purpose (`test_no_price_rows_are_seeded`).
- Needed: the fee numbers and the Pro monthly and annual price with currency.
- Steps:
  1. Fees: admin Config page (`/admin/config`) edits the active fee schedule (`docs/admin-control-center.md`), or Django admin, Fee schedules (`FeeSchedule`).
  2. Pro price: Django admin, Freelancer plan prices (`FreelancerPlanPrice`): one row for `monthly` and one for `annual`, with `amount`, `currency` and `active` ticked.
  3. Switch Pro on: set `FREELANCER_PRO_ENABLED=true` (`backend/config/settings/base.py:709`) with "How to change a setting".
- Related owner switches, all off by default: `REFERRALS_ENABLED` (reward amount and currency first), `RANKING_EXPLORATION_SHARE` (default 0.0), `PORTFOLIO_IMPORT_ENABLED`, `FREELANCER_FEED_USE_INDEX`, `SEARCH_USE_INDEX`, `SEARCH_INDEXING_ENABLED`.

## 11. Legal wording

- Unlocks: contract signing. Signing is refused until a counsel approves the clauses (`backend/apps/engagement/admin.py:79`); every seeded clause is marked `LEGAL_REVIEW_REQUIRED`. The pricing FAQ wording also needs approval (`docs/faq-sources.md`).
- Needed: counsel-approved clause text in English and Arabic, escrow wording and the erasure rule.
- Steps: Django admin, Contract templates: open the template, edit each clause (`title_en`, `title_ar`, `body_en`, `body_ar`), set the clause `legal_status` to `approved`, then set the template `status` to `approved`. Until then contracts built from it cannot be signed.

## 12. Staff two-step verification (MFA)

- Unlocks: the enforcement on every staff route and the Django admin (spec 12 task 1). Off by default (`STAFF_MFA_REQUIRED`, `backend/config/settings/base.py:286`). Production refuses to start with it on and no key (`production.py:19`).
- Needed: a Fernet key for `MFA_ENCRYPTION_KEY`, and every staff user enrolled (`docs/staff-mfa-rollout.md`).
- Names: `MFA_ENCRYPTION_KEY`, `STAFF_MFA_REQUIRED`.
- Steps: follow `DEPLOY.md` Step 7 exactly: (1) add the key to `.env` with the guarded command; (2) restart with the Step 4 command above; (3) for each staff user run `python manage.py issue_mfa_enrol_code` with their email and send them the code; they enrol at `/admin-mfa`; (4) when the admin page "Staff MFA" says ready, set `STAFF_MFA_REQUIRED=true` and restart again. Keep a second enrolled admin so one lost phone is not a lockout.

## 13. Search performance host (spec 04 task 12)

- Unlocks: the recorded p95 under 600 ms. The test `test_postgres_first_page_p95_under_600ms_with_10k_providers_and_30k_services` is skipped without a real server.
- Needed: a production-size PostgreSQL host with pgvector (not the live one).
- Steps: on that host run `python manage.py seed_search_load --providers 10000 --services 30000`, run the test with `DATABASE_URL` pointing at it, and write the p95 in `docs/perf/capacity.md`.

## 14. ClamAV and upload storage

- Unlocks: virus scanning of uploads (spec 07 task 9) and S3 storage for uploads. Default scanner is a no-op (`FILES_SCANNER`, `backend/config/settings/base.py:599`).
- Needed: about 1.5 GB RAM for the `clamav` compose service (`docker-compose.yml:323`; `DEPLOY.md` says 2 GB, use the larger); for S3 uploads a bucket with CORS.
- Names: `FILES_SCANNER=apps.files.scanning.ClamScanner` with the `clamav` compose profile started; `FILES_BACKEND=s3` with `FILES_S3_BUCKET` and `FILES_S3_REGION`.

## 15. A staging host for k6 and the 500-socket test

- Unlocks: the measured numbers for specs 07 task 12 and 13 task 10, and the first MPGS run (item 1). Never run any load test against `freelancing-platform.usamif.com`: the scripts refuse it (`docs/perf/RUNBOOK.md`).
- Needed: a second host whose name contains `staging`, with PostgreSQL with pgvector, Redis, the web, asgi and worker services, and k6 (or the `grafana/k6` image) on a load generator. Payments must stay `mock` there.
- Names: the file `deploy/load/staging-throttles.override.yml` raises `THROTTLE_ANON`, `THROTTLE_AUTH_LOGIN`, `THROTTLE_SEARCH`, `THROTTLE_THREAD_POST`, `THROTTLE_PROPOSAL_WRITE` and `THROTTLE_PAYMENT` for the run. `THROTTLE_AUTH_REGISTER` is not raised on purpose.
- Steps: follow `docs/perf/RUNBOOK.md` Steps 0 to 6 (start web and asgi with `docker compose -f docker-compose.yml -f deploy/load/staging-throttles.override.yml up -d web asgi`, run the k6 scripts, `scripts/loadtest/ws_load.py` with `--staging-confirmed`, then put the normal throttles back). Write the numbers in `loadtest/RESULTS.md` and `docs/perf/capacity.md`. A scenario you did not run stays NOT RUN.

## 16. Other keys named in the docs (only if you want the feature)

| What | Names | Where |
|---|---|---|
| PostHog analytics forwarder | `POSTHOG_HOST`, `POSTHOG_PROJECT_KEY` (`base.py:693-694`) | off until both are set |
| Observability stack | compose profile `observability` (Prometheus, Grafana, Loki, vector); `pgbouncer` is in the profile `pooling` with `DB_USE_PGBOUNCER` | `deploy/observability/README.md`, `docs/ops/OBSERVABILITY_PLAN.md` |
| TLS expiry check | `PUBLIC_DOMAIN=freelancing-platform.usamif.com` | `DEPLOY.md` |
| Privacy retention job | enable `usam-privacy-retention` only after the erasure rule is approved: it deletes data | `DEPLOY.md` |
