#!/usr/bin/env bash
# Deploy one git commit to this server (Docker compose stack). Safe to re-run.
#
#   EXPECTED_HOSTNAME=<server hostname> deploy/deploy.sh <commit-sha>
#
# Steps: host check, .env check, clean-tree check, commit must be on origin/main,
# pre-deploy DB snapshot, build + up, health check, auto code rollback on failure
# (only when the release has no migrations), one line in the deploy log.
# Environment (all optional except EXPECTED_HOSTNAME): DEPLOY_STATE_DIR, HEALTH_TIMEOUT,
# BACKUP_GPG_RECIPIENT, PUBLIC_HEALTH_URL, DEPLOY_ALLOW_BRANCH=1, FORCE=1.
# FIRST_DEPLOY=1 is needed only when no db container is running (real first install).
# Without it the script refuses, because it cannot take the pre-deploy snapshot.
set -euo pipefail
# shellcheck source=lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

[ $# -eq 1 ] || die "usage: deploy/deploy.sh <commit-sha>"
check_host
init_state
check_env_file
require_clean_tree

say "Fetching origin"
git -C "$REPO_DIR" fetch --tags origin
TARGET="$(git -C "$REPO_DIR" rev-parse --verify "$1^{commit}")" || die "unknown commit: $1"
PREVIOUS="$(current_sha)"

# Only code that passed review (merged to main) may ship, unless the owner allows a branch.
if [ "${DEPLOY_ALLOW_BRANCH:-0}" != "1" ]; then
  git -C "$REPO_DIR" merge-base --is-ancestor "$TARGET" origin/main \
    || die "$TARGET is not on origin/main. Set DEPLOY_ALLOW_BRANCH=1 only with owner approval."
fi

# Idempotent: same commit already running and healthy -> nothing to do.
if [ "$TARGET" = "$PREVIOUS" ] && [ "${FORCE:-0}" != "1" ] && health_ok; then
  say "$TARGET is already deployed and healthy. Nothing to do. (FORCE=1 to redeploy)"
  log_event "deploy sha=$TARGET result=noop"
  exit 0
fi

SCHEMA="$(schema_change "$PREVIOUS" "$TARGET")"
say "Release $TARGET (from $PREVIOUS). Schema change: $SCHEMA"

SNAPSHOT="none"
if db_running; then
  say "Pre-deploy snapshot"
  SNAPSHOT="$(snapshot_db)"
  say "Snapshot saved: $SNAPSHOT"
elif [ "${FIRST_DEPLOY:-0}" = "1" ]; then
  say "No running database container. FIRST_DEPLOY=1 is set, so no snapshot is taken."
else
  # Fail closed: a stopped db, or a clone in a different directory (new compose project,
  # new empty pgdata volume), must never turn into a deploy with no backup.
  die "the '$DB_SERVICE' container is not running, so no snapshot can be taken. Check: docker compose ps; docker compose config | head -n 3 (project name); docker volume ls | grep pgdata. Only on a real first install, set FIRST_DEPLOY=1."
fi

say "Building and starting $TARGET"
if apply_sha "$TARGET" && wait_healthy && public_health_ok; then
  log_event "deploy sha=$TARGET previous=$PREVIOUS schema_change=$SCHEMA snapshot=$SNAPSHOT result=healthy"
  say "Deploy OK: $TARGET is healthy"
  exit 0
fi

# Failure path.
log_event "deploy sha=$TARGET previous=$PREVIOUS schema_change=$SCHEMA snapshot=$SNAPSHOT result=FAILED"
if [ "$SCHEMA" = "yes" ]; then
  # Old code on a migrated schema can break worse. Stop and let a person decide.
  echo "FAILED. This release has migrations, so the code was NOT rolled back automatically." >&2
  echo "Restore: deploy/rollback.sh --restore '$SNAPSHOT' --yes-overwrite-live-db" >&2
  exit 1
fi
echo "FAILED. No migrations in this release. Rolling code back to $PREVIOUS" >&2
if apply_sha "$PREVIOUS" && wait_healthy; then
  log_event "rollback sha=$PREVIOUS reason=failed-deploy result=healthy"
  echo "Rolled back to $PREVIOUS and healthy." >&2
else
  log_event "rollback sha=$PREVIOUS reason=failed-deploy result=FAILED"
  echo "Rollback FAILED (checkout, build or health check). The site may be down. Check: docker compose logs web" >&2
fi
exit 1
