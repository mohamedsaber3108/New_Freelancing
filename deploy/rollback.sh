#!/usr/bin/env bash
# Roll back the Docker compose stack on this server.
#
#   deploy/rollback.sh                      # show recent log lines and exit
#   deploy/rollback.sh <commit-sha>         # code only: check out that commit, rebuild, health check
#   deploy/rollback.sh --restore <dump> --yes-overwrite-live-db [<commit-sha>]
#       # also load the dump into the LIVE database (use when the release had migrations).
#       # Everything written after the dump is lost. Take a fresh snapshot first if you can.
#
# Code-only rollback does not undo migrations. deploy.sh prints "Schema change: yes/no".
set -euo pipefail
# shellcheck source=lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

check_host
init_state

if [ $# -eq 0 ]; then
  echo "Recent deploy log:"; tail -n 10 "$LOG_FILE"
  echo "Re-run: deploy/rollback.sh <commit-sha>"
  exit 0
fi
check_compose_project

DUMP=""; CONFIRM=0; TARGET_ARG=""
while [ $# -gt 0 ]; do
  case "$1" in
    --restore) DUMP="${2:?--restore needs a dump file}"; shift 2 ;;
    --yes-overwrite-live-db) CONFIRM=1; shift ;;
    *) TARGET_ARG="$1"; shift ;;
  esac
done

if [ -n "$DUMP" ]; then
  [ -f "$DUMP" ] || die "dump not found: $DUMP"
  [ "$CONFIRM" = "1" ] || die "restoring replaces the live database. Add --yes-overwrite-live-db to confirm."
fi

require_clean_tree
[ -n "$TARGET_ARG" ] || die "give the commit sha to roll back to (see: tail $LOG_FILE)"
TARGET="$(git -C "$REPO_DIR" rev-parse --verify "$TARGET_ARG^{commit}")" || die "unknown commit: $TARGET_ARG"
FROM="$(current_sha)"

if [ -n "$DUMP" ]; then
  say "Taking a safety snapshot of the current database first"
  SAFETY="$(snapshot_db)"
  say "Safety snapshot: $SAFETY"
  say "Stopping app services"
  compose stop web asgi worker-critical worker-default worker-ai worker-bulk beat
  say "Loading $DUMP into $DB_NAME"
  # Handle the exit code on purpose: pg_restore can exit non-zero (even on warnings) after
  # it has already changed the database, and the app is stopped at this point.
  RESTORE_RC=0
  read_dump "$DUMP" | compose exec -T "$DB_SERVICE" pg_restore -U "$DB_USER" -d "$DB_NAME" --clean --if-exists --no-owner \
    || RESTORE_RC=$?
  if [ "$RESTORE_RC" -ne 0 ]; then
    log_event "rollback restore=$DUMP safety=$SAFETY result=RESTORE-FAILED rc=$RESTORE_RC"
    {
      echo "RESTORE FAILED (exit $RESTORE_RC)."
      echo "The app (web, worker, beat) is STOPPED. The database state is UNKNOWN (partly restored)."
      echo "Safety snapshot of the database before this restore: $SAFETY"
      echo "Next: read the pg_restore errors above. Re-run with the same dump, or restore the safety snapshot:"
      echo "  deploy/rollback.sh --restore '$SAFETY' --yes-overwrite-live-db $TARGET"
    } >&2
    exit 1
  fi
fi

say "Checking out $TARGET and rebuilding"
apply_sha "$TARGET"
if wait_healthy && public_health_ok; then
  log_event "rollback sha=$TARGET from=$FROM restore=${DUMP:-none} result=healthy"
  say "Rollback OK: $TARGET is healthy"
else
  log_event "rollback sha=$TARGET from=$FROM restore=${DUMP:-none} result=FAILED"
  die "rollback is not healthy. Check: docker compose logs web"
fi
