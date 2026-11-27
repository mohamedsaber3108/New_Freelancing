#!/usr/bin/env bash
# Prove a backup restores. Loads a dump into a SCRATCH database on the same host,
# compares row counts with the live database, optionally checks one user, removes the scratch DB.
# The live database is only read. The dump never leaves the server.
#
#   EXPECTED_HOSTNAME=<hostname> deploy/restore-test.sh [dump-file]    # default: newest dump
#   RESTORE_TEST_EMAIL=<user email> ...                                # also check this user exists and is active
#
# Row counts match exactly only if nobody wrote since the dump. Run it right after deploy.sh
# takes a snapshot, or accept small differences on busy tables and read the DIFF lines.
set -euo pipefail
# shellcheck source=lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

check_host
check_compose_project
init_state
SCRATCH="usam_restore_test"
DUMP="${1:-$(latest_dump)}"
[ -n "$DUMP" ] && [ -f "$DUMP" ] || die "no dump found. Run deploy.sh first or pass a file."
db_running || die "database container is not running"

psql_live() { compose exec -T "$DB_SERVICE" psql -U "$DB_USER" -d "$1" -At -c "$2"; }

cleanup() { compose exec -T "$DB_SERVICE" dropdb -U "$DB_USER" --if-exists "$SCRATCH" >/dev/null 2>&1 || true; }
trap cleanup EXIT

START="$(date +%s)"
say "Creating scratch database $SCRATCH"
cleanup
compose exec -T "$DB_SERVICE" createdb -U "$DB_USER" "$SCRATCH"

say "Restoring $DUMP"
read_dump "$DUMP" | compose exec -T "$DB_SERVICE" pg_restore -U "$DB_USER" -d "$SCRATCH" --no-owner \
  || die "pg_restore failed"

say "Comparing row counts (live vs restored)"
TABLES="$(psql_live "$DB_NAME" "select tablename from pg_tables where schemaname='public' order by 1")"
[ -n "$TABLES" ] || die "live database has no tables"
DIFFS=0; N=0
for t in $TABLES; do
  live="$(psql_live "$DB_NAME" "select count(*) from \"$t\"")"
  rest="$(psql_live "$SCRATCH" "select count(*) from \"$t\"" 2>/dev/null || echo MISSING)"
  N=$((N + 1))
  if [ "$live" != "$rest" ]; then
    DIFFS=$((DIFFS + 1)); echo "DIFF $t live=$live restored=$rest"
  fi
done

USERCHECK="skipped"
if [ -n "${RESTORE_TEST_EMAIL:-}" ]; then
  # Email goes in as a psql variable, never into the SQL text.
  active="$(compose exec -T "$DB_SERVICE" psql -U "$DB_USER" -d "$SCRATCH" -At -v "e=$RESTORE_TEST_EMAIL" \
    -c "select is_active from accounts_user where email = :'e'" || true)"
  if [ "$active" = "t" ]; then USERCHECK="ok"; else USERCHECK="FAILED"; fi
  echo "user check: $USERCHECK"
fi

SECS=$(( $(date +%s) - START ))
RESULT="ok"; { [ "$DIFFS" -eq 0 ] && [ "$USERCHECK" != "FAILED" ]; } || RESULT="CHECK"
say "Tables: $N, differing: $DIFFS, user check: $USERCHECK, took ${SECS}s, result: $RESULT"
log_event "restore-test dump=$(basename "$DUMP") tables=$N diffs=$DIFFS user_check=$USERCHECK seconds=$SECS result=$RESULT"
[ "$RESULT" = "ok" ]
