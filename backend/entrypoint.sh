#!/usr/bin/env bash
# USAM backend entrypoint. Role is chosen by the first arg: web | worker | beat | migrate.
set -euo pipefail

ROLE="${1:-web}"

wait_for_db() {
  python - <<'PY'
import os, time, sys
import dj_database_url
from urllib.parse import urlparse
url = os.environ.get("DATABASE_URL", "")
if not url:
    sys.exit(0)  # SQLite / no external DB
import socket
p = urlparse(url)
host, port = p.hostname, p.port or 5432
for _ in range(60):
    try:
        socket.create_connection((host, port), timeout=2).close()
        print(f"database reachable at {host}:{port}")
        sys.exit(0)
    except OSError:
        print(f"waiting for database {host}:{port} ...")
        time.sleep(2)
print("database not reachable, giving up")
sys.exit(1)
PY
}

case "$ROLE" in
  web)
    wait_for_db
    python manage.py migrate --noinput
    python manage.py collectstatic --noinput
    exec gunicorn config.wsgi:application \
      --bind 0.0.0.0:8000 --workers "${GUNICORN_WORKERS:-3}" \
      --timeout "${GUNICORN_TIMEOUT:-60}" --access-logfile - --error-logfile -
    ;;
  asgi)
    # WebSocket service (Spec 07). Migrations are run by `web`; this role never migrates.
    wait_for_db
    exec daphne -b 0.0.0.0 -p 8001 --proxy-headers --access-log - config.asgi:application
    ;;
  worker)
    wait_for_db
    exec celery -A config worker -l info -Q "${CELERY_QUEUES:-critical,default,ai,bulk}" \
      --concurrency "${CELERY_CONCURRENCY:-4}"
    ;;
  beat)
    wait_for_db
    exec celery -A config beat -l info
    ;;
  migrate)
    wait_for_db
    exec python manage.py migrate --noinput
    ;;
  *)
    exec "$@"
    ;;
esac
