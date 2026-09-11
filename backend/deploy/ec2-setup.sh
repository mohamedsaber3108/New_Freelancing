#!/usr/bin/env bash
# USAM — idempotent EC2 bootstrap (Ubuntu 22.04). Staging/first-live target.
# NOTE: production should use managed PostgreSQL (RDS) + managed Redis + S3 (see
# USAM_IMPLEMENTATION_PLAN/12_OBSERVABILITY_SRE_DEVOPS_PLAN.md). Edit REPO_URL/domain.
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/your-org/usam.git}"
APP_DIR="/var/www/usam"

echo "==> System packages"
sudo apt-get update && sudo apt-get upgrade -y
sudo apt-get install -y python3.12 python3.12-venv python3-pip git nginx \
     postgresql postgresql-contrib redis-server certbot python3-certbot-nginx ufw

echo "==> Firewall"
sudo ufw allow 22 && sudo ufw allow 80 && sudo ufw allow 443 && sudo ufw --force enable

echo "==> App user + dir"
id usam >/dev/null 2>&1 || sudo useradd -m -s /bin/bash usam
sudo mkdir -p "$APP_DIR" && sudo chown -R usam:usam "$APP_DIR"

echo "==> Clone / update repo"
if [ -d "$APP_DIR/.git" ]; then (cd "$APP_DIR" && sudo -u usam git pull); else sudo -u usam git clone "$REPO_URL" "$APP_DIR"; fi

echo "==> Python venv + deps"
cd "$APP_DIR/backend"
sudo -u usam python3.12 -m venv .venv
sudo -u usam .venv/bin/pip install --upgrade pip
sudo -u usam .venv/bin/pip install -r requirements/production.txt

echo "==> .env (fill in real values before first deploy)"
[ -f .env ] || sudo -u usam cp .env.example .env

echo "==> Migrate + collectstatic"
sudo -u usam .venv/bin/python manage.py migrate --noinput
sudo -u usam .venv/bin/python manage.py collectstatic --noinput

echo "==> systemd services"
sudo cp deploy/gunicorn.service   /etc/systemd/system/usam.service
sudo cp deploy/usam-worker.service /etc/systemd/system/usam-worker.service
sudo cp deploy/usam-beat.service   /etc/systemd/system/usam-beat.service
sudo systemctl daemon-reload
sudo systemctl enable --now usam usam-worker usam-beat

echo "==> Nginx"
sudo cp deploy/nginx.conf /etc/nginx/sites-available/usam
sudo ln -sf /etc/nginx/sites-available/usam /etc/nginx/sites-enabled/usam
sudo nginx -t && sudo systemctl reload nginx

echo "==> Done. Next: ./deploy/ssl-setup.sh (after DNS points to this host)."
