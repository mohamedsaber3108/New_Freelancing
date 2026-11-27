# USAM — Deploy to a single EC2 instance (Docker, all-in-one)

One `docker compose up` runs the whole platform: **nginx (:80) → frontend SSR + Django API +
PostgreSQL + Redis + Celery worker + beat**. Verified locally end-to-end through nginx.

## 0. Instance (already created)
- Ubuntu Server 24.04 LTS, t3.large, 50 GiB gp3
- Security group inbound: SSH(22)=My IP, HTTP(80)=0.0.0.0/0, HTTPS(443)=0.0.0.0/0

## 1. Connect
```bash
# from the folder holding your .pem (Windows PowerShell or any terminal)
icacls Freelancing_Platform.pem /inheritance:r ; icacls Freelancing_Platform.pem /grant:r "$($env:USERNAME):(R)"   # Windows: lock down key perms
ssh -i Freelancing_Platform.pem ubuntu@<EC2_PUBLIC_IP>
```

## 2. Install Docker
```bash
sudo apt-get update
sudo apt-get install -y docker.io docker-compose-v2
sudo usermod -aG docker ubuntu
newgrp docker            # apply group without re-login
docker --version && docker compose version
```

## 3. Get the code onto the server
Use option A. Option B (tarball) bypasses the deploy log, snapshot and rollback scripts.
Option A — git (after you push to a remote):
```bash
git clone <your-repo-url> usam && cd usam
```
Option B — upload from your PC (no remote needed). From your PC, in the project folder:
```bash
# PowerShell — copies everything except node_modules/.output/.venv (large)
tar --exclude=node_modules --exclude=.output --exclude=backend/.venv --exclude=.git -czf usam.tgz .
scp -i Freelancing_Platform.pem usam.tgz ubuntu@<EC2_PUBLIC_IP>:~
# then on the server:
mkdir -p usam && tar -xzf usam.tgz -C usam && cd usam
```

## 4. Configure production secrets
```bash
cp backend/.env.production.example .env
nano .env
```
Set at minimum:
```
SECRET_KEY=<paste a fresh 50-char key>
ALLOWED_HOSTS=<EC2_PUBLIC_IP>          # or your domain
CORS_ALLOWED_ORIGINS=http://<EC2_PUBLIC_IP>
POSTGRES_PASSWORD=<a strong password>
SECURE_SSL_REDIRECT=False              # keep False until TLS is set up (step 7)
```
Generate a key locally: `python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"`
(Compose reads the root `.env` automatically for ${VARS}.)

## 5. Launch the whole stack
```bash
docker compose up -d --build          # builds backend + frontend, starts everything
docker compose ps                     # all services should be "running"/"healthy"
```
Migrations run automatically on the web container's boot.

## 6. Create the admin + seed reference data
```bash
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py seed_taxonomy
docker compose exec web python manage.py seed_catalog
# optional demo data:
docker compose exec web python manage.py seed_demo
```

Now browse: **http://<EC2_PUBLIC_IP>/**  (frontend) · **/api/docs/** (API) · **/<ADMIN_URL>/** (admin).

## 7. HTTPS (recommended, needs a domain)
Point an A record at the EC2 IP, then add TLS. Easiest: run certbot and switch nginx to 443,
or put an AWS Application Load Balancer / CloudFront with an ACM cert in front of port 80.
After TLS is live, set `SECURE_SSL_REDIRECT=True` in `.env` and `docker compose up -d`.

## Operations
- Logs:            `docker compose logs -f web` (or frontend/nginx/worker)
- Restart:         `docker compose restart web`
- Update deploy:   `deploy/deploy.sh <commit-sha>` (snapshot, health check, log). See `deploy/RUNBOOK.md`.
- Rollback:        `deploy/rollback.sh <commit-sha>`. Restore test: `deploy/restore-test.sh`.
- Stop:            `docker compose down`  (never add `-v` on a live server: it deletes the database volume)
- DB backup:       taken by `deploy/deploy.sh` before each release (custom-format dump, checked, mode 0600).

## Notes
- The frontend calls the API **same-origin** (`/api/v1`), proxied by nginx — no API URL is
  hardcoded, so the same image works on any IP/domain.
- Payments (`PAYMENT_GATEWAY=mock`) and AI (`AI_PROVIDER=deterministic`) work with no keys.
  Set `stripe` / `llm` + keys in `.env` to enable the real providers.
