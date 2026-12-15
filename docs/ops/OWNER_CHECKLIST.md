# Owner checklist: things only the account owner can do

Names and steps only. Never paste keys, tokens or passwords into this file, a chat or a PR.
Tick each box and write the date next to it.

## 1. Elastic IP (do first)

Why: on 2026-12-08 the site went down after the EC2 instance was stopped and started. The
public IP changed from 16.171.254.49 to 56.228.28.183, and DNS still pointed at the old
address. An Elastic IP stays attached across stop/start.

- [ ] AWS console, region of the instance: EC2 > Elastic IPs > Allocate Elastic IP address.
- [ ] Associate it with the production instance (network interface of the instance).
- [ ] Point the DNS A record (and `www`) at the Elastic IP. Lower the TTL to 300 s first.
- [ ] Update `ALLOWED_HOSTS`, `FRONTEND_URL` and any allow-list that held the old IP.
- [ ] Release no other address. An Elastic IP that is allocated but not attached is billed.
- [ ] Test: stop and start the instance in a quiet window and confirm the site still resolves.

## 2. Cloudflare onboarding

Design intent (spec 13): proxied DNS, SSL mode Full (strict), cache `/assets/*` and public
SSR routes, bypass `/api/*` and `/ws/*`.

- [ ] Create a Cloudflare account with 2FA on. Add the domain (Free plan is enough).
- [ ] Copy the DNS records Cloudflare scans. Check each one against the registrar zone.
- [ ] At the registrar, replace the nameservers with the two Cloudflare ones. Wait for "Active".
- [ ] SSL/TLS mode: start on **Full**. Switch to **Full (strict)** once the origin
      certificate is valid (Let's Encrypt or a Cloudflare Origin CA certificate on nginx).
- [ ] DNS records for the site and `www`: set to **Proxied** (orange cloud), pointing at the
      Elastic IP from section 1.
- [ ] Cache Rules, in this order:
  1. `/api/*` and `/ws/*`: Bypass cache.
  2. `/assets/*`: Eligible for cache, Edge TTL 1 month (files are content-hashed).
  3. Public pages: respect origin headers (the API sends `s-maxage` on public catalog lists
     only for anonymous requests; HTML routes are left to defaults).
- [ ] Turn on Always Use HTTPS and Automatic HTTPS Rewrites.
- [ ] Origin firewall: allow ports 80/443 from Cloudflare ranges only once the proxy works.
      Port 22 stays restricted to the owner's address.
- [ ] Websockets are on by default for proxied hostnames; test the realtime features.

## 3. External uptime monitor

An outside monitor catches the "host is up but unreachable from the internet" case that
caused the 2026-12-08 outage. It must run off the server.

- [ ] Create an account with a free uptime service (UptimeRobot, Better Stack or similar).
- [ ] Monitor 1: HTTPS GET `/health/live/` on the public domain, every 5 minutes, expect
      HTTP 200 and the text `live`.
- [ ] Monitor 2: HTTPS GET `/health/ready/` every 5 minutes, expect HTTP 200 and `ready`.
      A 503 means the database check failed.
- [ ] Monitor 3: the home page, expect HTTP 200.
- [ ] Monitor 4 (if offered): certificate expiry alert at 14 days.
- [ ] Alert after 2 failed checks in a row (avoids one-off blips).
- [ ] Optional: a public status page.
- [ ] After a deploy, compare the `sha` field in `/health/ready/` with the commit you shipped.

## 4. Alert channels

- [ ] Pick at least two independent channels, for example email plus a phone push app
      (Telegram, Slack or the monitor's own mobile app).
- [ ] Add both to the uptime monitor, and later to Sentry/GlitchTip and Grafana alerts
      (see `docs/ops/OBSERVABILITY_PLAN.md`).
- [ ] Send a test alert to each channel and confirm a person reads it.
- [ ] Write down who is on call and the escalation order. Keep that list outside this repo.

## 5. Production environment variables to set (names only)

| Name | Purpose |
|------|---------|
| `GIT_SHA` | Commit id shown by `/health/`. Set it at deploy time. |
| `PUBLIC_DOMAIN` | Host for the TLS expiry check. Empty disables it. |
| `CATALOG_CACHE_TTL` | Seconds to cache anonymous catalog lists. Default 60, 0 turns it off. |
| `LOG_FORMAT` | `json` (default) or `verbose`. |
| `SENTRY_DSN` | Optional. Error reporting is off while empty. |

## 6. TLS expiry check

The command exits non-zero when the certificate has fewer than 14 days left (or cannot be
read):

```
python manage.py check_tls_expiry              # uses PUBLIC_DOMAIN
python manage.py check_tls_expiry example.org --min-days 14
```

If `PUBLIC_DOMAIN` is set, Celery beat also runs it twice a day (task
`usam.core.check_tls_expiry`) and writes an error log line when the date is near. With
Cloudflare proxied, the check sees Cloudflare's edge certificate; to watch the origin
certificate, point the check at the origin host name. As a fallback, run it from cron on the
host, for example daily at 06:00:

```
0 6 * * * docker compose exec -T backend python manage.py check_tls_expiry || echo "TLS expiry" | mail -s "TLS expiry" you@example.org
```

Replace the mail target with your own alert channel.
