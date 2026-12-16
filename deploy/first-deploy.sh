#!/usr/bin/env bash
# First start of the database on a NEW, EMPTY host. Run once, before deploy/deploy.sh.
#
#   EXPECTED_HOSTNAME=<hostname> EXPECTED_COMPOSE_PROJECT=<project> deploy/first-deploy.sh
#
# It proves the database is empty, then starts ONLY the db container. After that the normal
# deploy/deploy.sh <sha> runs: it finds the db, takes its snapshot and builds. deploy.sh has
# no way to skip the snapshot; this script is the only path onto a host with no db container.
#
# It refuses when: the compose project name is not the expected one, a db container is
# already running, the pgdata volume exists and holds PG_VERSION data, or emptiness cannot
# be checked. It never removes, recreates or overwrites a volume.
set -euo pipefail
# shellcheck source=lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

[ $# -eq 0 ] || die "usage: deploy/first-deploy.sh (no arguments)"
check_host
[ -n "${EXPECTED_COMPOSE_PROJECT:-}" ] \
  || die "set EXPECTED_COMPOSE_PROJECT to the compose project name you intend (see: docker compose config | head -n 3)."
init_state
check_env_file

PROJECT="$(compose_project_name)"
[ "$PROJECT" = "$EXPECTED_COMPOSE_PROJECT" ] \
  || die "compose project is '$PROJECT', expected '$EXPECTED_COMPOSE_PROJECT'. Wrong clone directory or COMPOSE_PROJECT_NAME. Nothing was started."

if db_running; then
  die "the '$DB_SERVICE' container is already running. This is not a first deploy. Use deploy/deploy.sh."
fi

# Fail closed on the image: exactly one postgres image must be named by the compose file
# (`postgres:...` or the pgvector build `pgvector/pgvector:pg16`, same Postgres major).
# None, or more than one, means the check below would be a guess. Nothing is started.
IMAGES="$(compose config --images 2>/dev/null | grep -iE '(^|/)(postgres|pgvector)([:@]|$)' | sort -u || true)"
[ -n "$IMAGES" ] || die "no postgres image found in the compose config, so the volume cannot be checked. Nothing was started."
[ "$(printf '%s\n' "$IMAGES" | wc -l)" -eq 1 ] \
  || die "more than one postgres image in the compose config, refusing to guess. Nothing was started."
IMAGE="$IMAGES"

VOLUME="${PROJECT}_pgdata"
if volume_exists "$VOLUME"; then
  LISTING="$(docker run --rm --pull never -v "$VOLUME:/pgdata:ro" --entrypoint ls "$IMAGE" -A /pgdata 2>/dev/null)" \
    || die "volume $VOLUME exists and could not be listed. Cannot prove it is empty. Nothing was started."
  if printf '%s\n' "$LISTING" | grep -qx 'PG_VERSION'; then
    die "volume $VOLUME already holds database data (PG_VERSION found). This host is not new. Use deploy/deploy.sh. Nothing was started."
  fi
  say "Volume $VOLUME exists but holds no PG_VERSION data."
else
  say "Volume $VOLUME does not exist."
fi

say "Starting only the '$DB_SERVICE' container (project $PROJECT)"
compose up -d "$DB_SERVICE"
log_event "first-deploy project=$PROJECT volume=$VOLUME result=db-started"
say "Done. Now run: EXPECTED_HOSTNAME=$EXPECTED_HOSTNAME deploy/deploy.sh <commit-sha>"
