#!/usr/bin/env bash
# NOTE: for the systemd host only. The Docker stack uses /deploy/rollback.sh (see deploy/RUNBOOK.md).
# USAM — one-command rollback to a previous commit (staging/first-live).
# Usage: ./deploy/rollback.sh [commit-sha]   (omit to see recent commits)
set -euo pipefail
cd "$(dirname "$0")/.."

if [ $# -lt 1 ]; then
  echo "Recent commits:"; git log --oneline -8
  echo "Re-run: ./deploy/rollback.sh <commit-sha>"; exit 0
fi

echo "==> Checking out $1"
git checkout "$1"
.venv/bin/pip install -r requirements/production.txt
.venv/bin/python manage.py migrate --noinput
.venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart usam usam-worker usam-beat
sudo nginx -t && sudo systemctl reload nginx
echo "==> Rolled back to $1"
