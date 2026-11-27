#!/usr/bin/env bash
# USAM full-stack quickstart via Docker. Brings up Postgres+Redis+web+worker+beat,
# runs migrations (automatic on web boot), and seeds demo data. Idempotent.
set -euo pipefail

for v in POSTGRES_PASSWORD SECRET_KEY; do
  if ! grep -Eq "^${v}=.+" .env 2>/dev/null; then
    echo "ERROR: ${v} is missing or empty in .env (repo root)." >&2
    echo "Copy .env.example to .env and set POSTGRES_PASSWORD and SECRET_KEY, then run again." >&2
    exit 1
  fi
done

echo "==> Building + starting the stack (db, redis, web, worker, beat)"
docker compose up -d --build

echo "==> Waiting for web to be ready"
for i in $(seq 1 40); do
  if curl -fsS http://localhost:8000/health/ready/ >/dev/null 2>&1; then
    echo "web is ready"; break
  fi
  sleep 3
done

echo "==> Seeding baseline + demo data"
docker compose exec -T web python manage.py seed_dev
docker compose exec -T web python manage.py seed_taxonomy
docker compose exec -T web python manage.py seed_catalog
docker compose exec -T web python manage.py seed_demo

cat <<'EOF'

USAM is up:
  API      http://localhost:8000/api/v1/
  Docs     http://localhost:8000/api/docs/
  Health   http://localhost:8000/health/ready/

Demo logins (password demo12345):
  demo.client@usam.local     (client: request, funded project, contract)
  demo.freelancer@usam.local (provider: services, reputation, retainer)

Point the frontend at it:  set VITE_API_URL=http://localhost:8000 (see backend/docs/FRONTEND_INTEGRATION.md)
Tear down:                  docker compose down        (add -v to wipe data)
EOF
