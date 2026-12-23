#!/usr/bin/env bash
# Shared helpers for deploy.sh, rollback.sh, restore-test.sh. Source it, do not run it.
# Runs ON THE SERVER, inside a git checkout of this repo. Needs: git, docker compose, bash.

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# State lives outside the repo: dumps and the deploy log must never be committed.
STATE_DIR="${DEPLOY_STATE_DIR:-$HOME/usam-deploy}"
BACKUP_DIR="$STATE_DIR/backups"
LOG_FILE="$STATE_DIR/deploy.log"
HEALTH_TIMEOUT="${HEALTH_TIMEOUT:-120}"   # seconds to wait for /health/ready/
KEEP_BACKUPS="${KEEP_BACKUPS:-14}"
DB_SERVICE="${DB_SERVICE:-db}"
DB_USER="${DB_USER:-usam}"
DB_NAME="${DB_NAME:-usam}"

die() { echo "ERROR: $*" >&2; exit 1; }
say() { echo "==> $*"; }

compose() { docker compose --project-directory "$REPO_DIR" "$@"; }

init_state() {
  umask 077
  mkdir -p "$BACKUP_DIR"
  chmod 700 "$STATE_DIR" "$BACKUP_DIR"
  touch "$LOG_FILE"
}

# One line per event: time, user, host, action, sha, result.
log_event() {
  printf '%s | user=%s | host=%s | %s\n' \
    "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$(id -un)" "$(hostname)" "$*" >> "$LOG_FILE"
}

# Host-name check before every release: refuse to run on the wrong machine.
check_host() {
  if [ -z "${EXPECTED_HOSTNAME:-}" ]; then
    die "set EXPECTED_HOSTNAME to this server's hostname (output of: hostname). Refusing to run without it."
  fi
  [ "$(hostname)" = "$EXPECTED_HOSTNAME" ] \
    || die "hostname is '$(hostname)', expected '$EXPECTED_HOSTNAME'. Wrong server."
}

# Names only. Values are never printed.
check_env_file() {
  local f="$REPO_DIR/.env" name val
  [ -f "$f" ] || die "$f missing. Copy backend/.env.production.example to .env and fill it in."
  for name in SECRET_KEY POSTGRES_PASSWORD ALLOWED_HOSTS CORS_ALLOWED_ORIGINS; do
    val="$(grep -E "^${name}=" "$f" | tail -n1 | cut -d= -f2- || true)"
    [ -n "$val" ] || die ".env: $name is missing or empty"
  done
  val="$(grep -E '^SECRET_KEY=' "$f" | tail -n1 | cut -d= -f2-)"
  [ "${#val}" -ge 32 ] || die ".env: SECRET_KEY is shorter than 32 characters"
}

require_clean_tree() {
  [ -z "$(git -C "$REPO_DIR" status --porcelain --untracked-files=no)" ] \
    || die "working tree has local changes. Live-only edits must be saved to a branch first, never overwritten."
}

current_sha() { git -C "$REPO_DIR" rev-parse HEAD; }

# 0 = ready. Runs inside the web container so it does not depend on TLS or nginx.
# The Host header is the first ALLOWED_HOSTS entry (Django rejects other hosts).
health_ok() {
  compose exec -T web python -c '
import os, sys, urllib.request
h = os.environ.get("ALLOWED_HOSTS", "localhost").split(",")[0].strip().lstrip(".")
if h in ("", "*"):
    h = "localhost"
req = urllib.request.Request("http://127.0.0.1:8000/health/ready/", headers={"Host": h})
try:
    sys.exit(0 if urllib.request.urlopen(req, timeout=5).status == 200 else 1)
except Exception:
    sys.exit(1)
' >/dev/null 2>&1
}

wait_healthy() {
  local waited=0
  while [ "$waited" -lt "$HEALTH_TIMEOUT" ]; do
    if health_ok; then return 0; fi
    sleep 3; waited=$((waited + 3))
  done
  return 1
}

# Optional second check through the public edge (nginx + TLS). Set PUBLIC_HEALTH_URL.
public_health_ok() {
  [ -z "${PUBLIC_HEALTH_URL:-}" ] && return 0
  curl -fsS --max-time 10 "$PUBLIC_HEALTH_URL" >/dev/null
}

# Is the db container running? (false on a new host: see first-deploy.sh)
db_running() {
  [ -n "$(compose ps --status running --services 2>/dev/null | grep -x "$DB_SERVICE" || true)" ]
}

# Compose project name as compose will compute it: COMPOSE_PROJECT_NAME (env, then .env),
# else the lower-cased clone directory name with characters outside [a-z0-9_-] removed.
compose_project_name() {
  local n="${COMPOSE_PROJECT_NAME:-}"
  if [ -z "$n" ] && [ -f "$REPO_DIR/.env" ]; then
    n="$(grep -E '^COMPOSE_PROJECT_NAME=' "$REPO_DIR/.env" | tail -n1 | cut -d= -f2- || true)"
  fi
  [ -n "$n" ] || n="$(basename "$REPO_DIR" | tr 'A-Z' 'a-z' | tr -cd 'a-z0-9_-')"
  echo "$n"
}

# 0 = volume exists, 1 = docker says "No such volume". Any other docker error (daemon down,
# permission, ...) is NOT "missing": the script stops (fail closed).
volume_exists() {
  local err
  if err="$(docker volume inspect "$1" 2>&1 >/dev/null)"; then return 0; fi
  case "$err" in
    *"No such volume"*) return 1 ;;
  esac
  die "docker volume inspect $1 failed (not a 'No such volume' answer): ${err:-no output}. Nothing was changed."
}

# Wrong-directory guard for a live host. The compose project name derived from the clone
# directory (or COMPOSE_PROJECT_NAME) must equal EXPECTED_COMPOSE_PROJECT when that is set;
# otherwise its pgdata volume must already exist. A new directory means a new project and a
# new EMPTY database, which must never get a deploy, restore or "backup of nothing".
check_compose_project() {
  local p
  p="$(compose_project_name)"
  if [ -n "${EXPECTED_COMPOSE_PROJECT:-}" ]; then
    [ "$p" = "$EXPECTED_COMPOSE_PROJECT" ] \
      || die "compose project is '$p', expected '$EXPECTED_COMPOSE_PROJECT'. Wrong directory? Nothing was changed."
    return 0
  fi
  volume_exists "${p}_pgdata" \
    || die "compose project '$p' has no volume ${p}_pgdata. Wrong directory? Run from the live clone, or set EXPECTED_COMPOSE_PROJECT=<project>. Nothing was changed."
}

# pg_dump custom format, checked with pg_restore --list. Prints the file path.
# BACKUP_GPG_RECIPIENT set -> file is encrypted (.gpg). Unset -> 0600 file in a 0700 dir.
snapshot_db() {
  local ts out
  # Checked before pg_dump: 0 or junk would prune the snapshot taken here.
  case "$KEEP_BACKUPS" in ''|*[!0-9]*) die "KEEP_BACKUPS must be a whole number >= 1 (got '$KEEP_BACKUPS')" ;; esac
  [ "$KEEP_BACKUPS" -ge 1 ] || die "KEEP_BACKUPS must be >= 1 (got '$KEEP_BACKUPS'). The newest snapshot is never pruned."
  ts="$(date -u +%Y%m%dT%H%M%SZ)"
  out="$BACKUP_DIR/usam-$ts.dump"
  compose exec -T "$DB_SERVICE" pg_dump -U "$DB_USER" -Fc "$DB_NAME" > "$out" \
    || { rm -f "$out"; die "pg_dump failed"; }
  [ -s "$out" ] || { rm -f "$out"; die "pg_dump produced an empty file"; }
  compose exec -T "$DB_SERVICE" pg_restore --list < "$out" >/dev/null \
    || { rm -f "$out"; die "dump failed the pg_restore --list check"; }
  if [ -n "${BACKUP_GPG_RECIPIENT:-}" ]; then
    gpg --batch --yes --encrypt --recipient "$BACKUP_GPG_RECIPIENT" --output "$out.gpg" "$out" \
      || die "gpg encryption failed (plain dump kept at $out)"
    rm -f "$out"
    out="$out.gpg"
  fi
  # Keep only the newest KEEP_BACKUPS files, but never delete the snapshot just taken ($out)
  # or the dump named in the last healthy deploy log line (the last known-good restore point).
  local protect
  protect="$(grep 'result=healthy' "$LOG_FILE" 2>/dev/null | grep -o 'snapshot=[^ ]*' | tail -n1 | cut -d= -f2- || true)"
  { ls -1t "$BACKUP_DIR"/usam-* 2>/dev/null | grep -vxF -- "${protect:-/nonexistent}" \
      | grep -vxF -- "$out" | tail -n +"$((KEEP_BACKUPS + 1))" | xargs -r rm -f --; } || true
  echo "$out"
}

# Print a dump (decrypting if needed) to stdout.
read_dump() {
  case "$1" in
    *.gpg) gpg --batch --decrypt "$1" ;;
    *) cat "$1" ;;
  esac
}

latest_dump() { ls -1t "$BACKUP_DIR"/usam-* 2>/dev/null | head -n1; }

# "yes" if migration files differ between two commits, else "no".
schema_change() {
  if [ -n "$(git -C "$REPO_DIR" diff --name-only "$1" "$2" -- 'backend/apps/*/migrations/*.py')" ]; then
    echo yes
  else
    echo no
  fi
}

# Check out a commit and rebuild/restart the stack.
apply_sha() {
  # && so that a failed checkout never builds the old tree, even when the caller uses `if`.
  # --remove-orphans stops and removes containers of services that no longer exist (the old
  # single `worker`). It never touches volumes.
  git -C "$REPO_DIR" checkout --detach "$1" && compose up -d --build --remove-orphans \
    && restart_edge
}

# nginx resolves the names in `upstream` blocks (frontend, web, asgi) once, when it starts. A
# service that compose re-creates gets a new address, and a running nginx keeps the old one:
# every page returns 502 while /health/ still works (seen on 2026-12-22, frontend re-created
# and nginx left running for 13 days). So nginx is restarted after every `up`. A restart keeps
# the container and its volumes and drops no data; it takes about one second.
restart_edge() {
  compose restart nginx
}
