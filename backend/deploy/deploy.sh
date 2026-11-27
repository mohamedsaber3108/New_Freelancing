#!/usr/bin/env bash
# NOTE: for the systemd host only. The Docker stack uses /deploy/deploy.sh (see deploy/RUNBOOK.md).
# USAM — one-command deploy (staging/first-live). Run on the server in backend/.
set -euo pipefail

cd "$(dirname "$0")/.."

echo "==> Pulling latest"
git pull origin main

echo "==> Installing dependencies"
.venv/bin/pip install -r requirements/production.txt

echo "==> Running migrations"
.venv/bin/python manage.py migrate --noinput

echo "==> Collecting static"
.venv/bin/python manage.py collectstatic --noinput

echo "==> Restarting services"
sudo systemctl restart usam usam-worker usam-beat
sudo nginx -t && sudo systemctl reload nginx

echo "==> Health check"
curl -fsS http://127.0.0.1:8000/health/ready/ >/dev/null && echo "OK: ready" || (echo "FAIL: not ready"; exit 1)
echo "==> Deploy complete"
