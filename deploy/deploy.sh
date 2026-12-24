#!/usr/bin/env bash
# Deploy one git commit to this server (Docker compose stack). Safe to re-run.
#
#   EXPECTED_HOSTNAME=<server hostname> deploy/deploy.sh <commit-sha>
#
# Steps: host check, .env check, clean-tree check, commit must be on origin/main,
# pre-deploy DB snapshot, check out the commit, RE-RUN THIS SCRIPT FROM THE NEW CODE, build + up,
# restart nginx, health check, public checks, auto code rollback on failure
# (only when the release has no migrations), one line in the deploy log.
# Environment (all optional except EXPECTED_HOSTNAME): DEPLOY_STATE_DIR, HEALTH_TIMEOUT,
# BACKUP_GPG_RECIPIENT, PUBLIC_HEALTH_URL, DEPLOY_ALLOW_BRANCH=1, FORCE=1,
# DEPLOY_PREVIOUS=<sha> (say which commit was live, when HEAD was moved by hand first).
# The snapshot cannot be skipped. With no running db container the script refuses.
# A new empty host starts its db with deploy/first-deploy.sh (proves the db is empty).
#
# Why two passes: bash has already read lib.sh from the OLD commit when the new commit is checked
# out, so the build would run the old helpers (on 2026-12-23 that skipped the nginx restart and
# /ws/ returned 502). Pass 1 checks everything and takes the snapshot, then checks out the target
# and `exec`s deploy/deploy.sh of the target. Pass 2 (DEPLOY_REEXEC=1) builds with the target's own
# deploy.sh and lib.sh.
set -euo pipefail
# shellcheck source=lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

[ $# -eq 1 ] || die "usage: deploy/deploy.sh <commit-sha>"
check_host
check_compose_project
init_state
require_clean_tree

REEXEC="${DEPLOY_REEXEC:-0}"

say "Fetching origin"
git -C "$REPO_DIR" fetch --tags origin
TARGET="$(git -C "$REPO_DIR" rev-parse --verify "$1^{commit}")" || die "unknown commit: $1"

if [ "$REEXEC" = "1" ]; then
  # ---- Pass 2: running from the target commit's own scripts. ----
  [ "$(current_sha)" = "$TARGET" ] || die "pass 2: HEAD is not $TARGET. Run deploy/deploy.sh again from the start."
  PREVIOUS="${DEPLOY_PREVIOUS:-}"
  SNAPSHOT="${DEPLOY_SNAPSHOT:-}"
  SCHEMA="${DEPLOY_SCHEMA:-}"
  # The snapshot cannot be skipped: pass 2 only starts with a real dump written by pass 1.
  [ -n "$PREVIOUS" ] && git -C "$REPO_DIR" rev-parse --verify "$PREVIOUS^{commit}" >/dev/null 2>&1 \
    || die "pass 2: DEPLOY_PREVIOUS is not a commit. Run deploy/deploy.sh again from the start."
  case "$SNAPSHOT" in "$BACKUP_DIR"/*) ;; *) die "pass 2: no snapshot from pass 1. Run deploy/deploy.sh again from the start." ;; esac
  [ -s "$SNAPSHOT" ] || die "pass 2: the snapshot file is missing or empty. Run deploy/deploy.sh again from the start."
  case "$SCHEMA" in yes|no) ;; *) die "pass 2: DEPLOY_SCHEMA must be yes or no. Run deploy/deploy.sh again from the start." ;; esac
  db_running || die "the '$DB_SERVICE' container is not running. Nothing was built."
  # The .env check of the NEW code (it may know a rule the old code did not, for example
  # ALLOWED_HOSTS must contain web). Nothing is built yet and the site is untouched.
  if ! (check_env_file); then
    echo "Nothing was built and the running site was not touched. The code is checked out at $TARGET." >&2
    echo "Fix .env, then run deploy/deploy.sh $TARGET again. To go back to the old code first: git -C $REPO_DIR checkout --detach $PREVIOUS" >&2
    exit 1
  fi
else
  # ---- Pass 1: checks and snapshot with the scripts that are on disk now. ----
  check_env_file
  PREVIOUS="${DEPLOY_PREVIOUS:-$(current_sha)}"
  git -C "$REPO_DIR" rev-parse --verify "$PREVIOUS^{commit}" >/dev/null 2>&1 || die "DEPLOY_PREVIOUS is not a commit: $PREVIOUS"
  PREVIOUS="$(git -C "$REPO_DIR" rev-parse --verify "$PREVIOUS^{commit}")"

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

  # Fail closed, no bypass: a stopped db, or a clone in a different directory (new compose
  # project, new empty pgdata volume), must never turn into a deploy with no backup.
  db_running || die "the '$DB_SERVICE' container is not running, so no snapshot can be taken. Nothing was built. Check: docker compose ps; docker compose config | head -n 3 (project name); docker volume ls | grep pgdata. On a NEW empty host only, run deploy/first-deploy.sh first."
  say "Pre-deploy snapshot"
  SNAPSHOT="$(snapshot_db)"
  say "Snapshot saved: $SNAPSHOT"

  # Switch to the new code and run ITS deploy.sh and lib.sh for the build.
  git -C "$REPO_DIR" checkout --detach "$TARGET" || die "checkout of $TARGET failed. Nothing was built."
  if [ ! -f "$REPO_DIR/deploy/deploy.sh" ]; then
    git -C "$REPO_DIR" checkout --detach "$PREVIOUS" || true
    die "$TARGET has no deploy/deploy.sh. Went back to $PREVIOUS. Nothing was built."
  fi
  say "Running deploy/deploy.sh from $TARGET (its own lib.sh does the build)"
  export DEPLOY_REEXEC=1 DEPLOY_PREVIOUS="$PREVIOUS" DEPLOY_SNAPSHOT="$SNAPSHOT" DEPLOY_SCHEMA="$SCHEMA"
  exec bash "$REPO_DIR/deploy/deploy.sh" "$TARGET"
fi

say "Building and starting $TARGET"
if apply_sha "$TARGET" && wait_healthy && public_health_ok && public_smoke_ok; then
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
