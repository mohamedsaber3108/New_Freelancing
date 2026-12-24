#!/usr/bin/env bash
# Offline test of deploy.sh / rollback.sh using a fake `docker` and a throwaway git repo.
# No network, no real Docker. Run:  bash deploy/tests/test-deploy.sh
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
FAILS=0
ok()   { echo "PASS: $1"; }
fail() { echo "FAIL: $1"; FAILS=$((FAILS + 1)); }

# Fake docker: records calls; health result comes from $STUB_HEALTH_FILE (0 = healthy).
mkdir -p "$T/bin"
cat > "$T/bin/docker" <<'EOF'
#!/usr/bin/env bash
echo "docker $*" >> "$STUB_CALLS"
case "$*" in *"up -d --build"*) echo "GIT_SHA=${GIT_SHA:-}" >> "$STUB_CALLS" ;; esac
case "$*" in
  *"ps --status running"*) [ -e "$STUB_DB_DOWN" ] || echo db; echo web ;;
  *"volume inspect"*)
    if [ -e "$STUB_VOLUME_ERR" ]; then echo "permission denied while trying to connect to the docker daemon" >&2; exit 1; fi
    [ -e "$STUB_VOLUME" ] || { echo "Error response from daemon: get x: No such volume" >&2; exit 1; } ;;
  *"config --images"*) cat "$STUB_IMAGES" ;;
  *"run --rm"*) cat "$STUB_VOLUME_LIST" ;;
  *pg_dump*) echo "DUMPDATA" ;;
  *pg_restore*--clean*) cat >/dev/null; [ -e "$STUB_RESTORE_FAIL" ] && exit 1 ;;
  *"python -c"*) exit "$(cat "$STUB_HEALTH_FILE")" ;;
esac
exit 0
EOF
chmod +x "$T/bin/docker"
export PATH="$T/bin:$PATH" STUB_CALLS="$T/calls" STUB_HEALTH_FILE="$T/health"
# Flag files: create to make the fake db "not running" / the fake pg_restore fail.
export STUB_DB_DOWN="$T/db-down" STUB_RESTORE_FAIL="$T/restore-fail"
# The fake pgdata volume exists when $STUB_VOLUME exists; its file listing is $STUB_VOLUME_LIST.
export STUB_VOLUME="$T/volume" STUB_VOLUME_LIST="$T/volume-list"
export STUB_VOLUME_ERR="$T/volume-err"   # create: `docker volume inspect` fails with a non-"No such volume" error
touch "$STUB_VOLUME"                      # live host: the project's pgdata volume exists
export STUB_IMAGES="$T/images"
printf 'postgres:16-alpine\nredis:7-alpine\n' > "$STUB_IMAGES"
echo 0 > "$STUB_HEALTH_FILE"; : > "$STUB_CALLS"

# origin + clone with the deploy scripts committed.
git init -q --bare "$T/origin.git"
git clone -q "$T/origin.git" "$T/repo" 2>/dev/null
git -C "$T/repo" config user.email t@example.com
git -C "$T/repo" config user.name test
git -C "$T/repo" checkout -q -b main
mkdir -p "$T/repo/deploy" "$T/repo/backend/apps/x/migrations"
cp "$SRC"/deploy/*.sh "$T/repo/deploy/"
echo a > "$T/repo/backend/apps/x/migrations/0001_a.py"
git -C "$T/repo" add -A
git -C "$T/repo" commit -q -m one
git -C "$T/repo" push -q origin main
SHA1="$(git -C "$T/repo" rev-parse HEAD)"
printf 'SECRET_KEY=%s\nPOSTGRES_PASSWORD=pw\nALLOWED_HOSTS=h,web\nCORS_ALLOWED_ORIGINS=http://h\n' \
  "0123456789012345678901234567890123456789" > "$T/repo/.env"

export DEPLOY_STATE_DIR="$T/state" HEALTH_TIMEOUT=3
D="$T/repo/deploy/deploy.sh"

# 1. refuses without EXPECTED_HOSTNAME
if "$D" "$SHA1" >/dev/null 2>&1; then fail "runs without EXPECTED_HOSTNAME"; else ok "refuses without EXPECTED_HOSTNAME"; fi
# 2. refuses on the wrong host
if EXPECTED_HOSTNAME=nope "$D" "$SHA1" >/dev/null 2>&1; then fail "runs on wrong host"; else ok "refuses on wrong host"; fi
export EXPECTED_HOSTNAME="$(hostname)"
# 3. happy path
if FORCE=1 "$D" "$SHA1" >/dev/null 2>&1 && grep -q "result=healthy" "$T/state/deploy.log"; then ok "deploys and logs healthy"; else fail "deploy happy path"; fi
if grep -q "pg_dump" "$T/calls" && ls "$T"/state/backups/usam-* >/dev/null 2>&1; then ok "snapshot taken"; else fail "snapshot taken"; fi
# nginx keeps the old address of a re-created service (502 on every page), so it is restarted
# after the stack is started, and before the health check reads the public URL.
UPN="$(grep -n "up -d" "$T/calls" | head -n1 | cut -d: -f1)"
RSN="$(grep -n "restart nginx" "$T/calls" | head -n1 | cut -d: -f1)"
if [ -n "$UPN" ] && [ -n "$RSN" ] && [ "$RSN" -gt "$UPN" ]; then ok "nginx restarted after up -d"; else fail "nginx restarted after up -d"; fi
if grep -q "down" "$T/calls" || grep -q -- "-v" "$T/calls"; then fail "a down or volume flag was used"; else ok "no down and no volume flag"; fi
# /health/ reports GIT_SHA; the build must get the deployed commit, not a stale .env value.
if grep -qx "GIT_SHA=$SHA1" "$T/calls"; then ok "GIT_SHA set to the deployed commit"; else fail "GIT_SHA set to the deployed commit"; fi
# 4. idempotent
if "$D" "$SHA1" >/dev/null 2>&1 && grep -q "result=noop" "$T/state/deploy.log"; then ok "second run is a no-op"; else fail "idempotent rerun"; fi
# 5. commit not on main refused
git -C "$T/repo" checkout -q -b side
echo b > "$T/repo/f"; git -C "$T/repo" add f; git -C "$T/repo" commit -q -m side
SIDE="$(git -C "$T/repo" rev-parse HEAD)"
git -C "$T/repo" checkout -q --detach "$SHA1"
if "$D" "$SIDE" >/dev/null 2>&1; then fail "deploys commit not on main"; else ok "refuses commit not on main"; fi
# 6. failed health, no migrations -> auto code rollback
git -C "$T/repo" checkout -q main
echo c > "$T/repo/g"; git -C "$T/repo" add g; git -C "$T/repo" commit -q -m two
git -C "$T/repo" push -q origin main
SHA2="$(git -C "$T/repo" rev-parse HEAD)"
git -C "$T/repo" checkout -q --detach "$SHA1"
echo 1 > "$STUB_HEALTH_FILE"
if "$D" "$SHA2" >/dev/null 2>&1; then fail "reports failure"; else ok "failed health exits non-zero"; fi
grep -q "result=FAILED" "$T/state/deploy.log" && ok "failure logged" || fail "failure logged"
[ "$(git -C "$T/repo" rev-parse HEAD)" = "$SHA1" ] && ok "code rolled back to previous" || fail "code rolled back to previous"
# 7. failed health, with migrations -> no auto rollback
git -C "$T/repo" checkout -q main
echo d > "$T/repo/backend/apps/x/migrations/0002_b.py"; git -C "$T/repo" add backend; git -C "$T/repo" commit -q -m three
git -C "$T/repo" push -q origin main
SHA3="$(git -C "$T/repo" rev-parse HEAD)"
git -C "$T/repo" checkout -q --detach "$SHA1"
"$D" "$SHA3" >"$T/out7" 2>&1 || true
[ "$(git -C "$T/repo" rev-parse HEAD)" = "$SHA3" ] && ok "migration release is not auto rolled back" || fail "migration release is not auto rolled back"
# 8. restore needs explicit confirmation
DUMP="$(ls "$T"/state/backups/usam-* | head -n1)"
if "$T/repo/deploy/rollback.sh" --restore "$DUMP" "$SHA1" >/dev/null 2>&1; then fail "restore without confirm"; else ok "restore needs --yes-overwrite-live-db"; fi

# 9. db container not running -> refuse, nothing built, and the old FIRST_DEPLOY=1 flag is no bypass
echo 0 > "$STUB_HEALTH_FILE"
touch "$STUB_DB_DOWN"
: > "$STUB_CALLS"
if FORCE=1 DEPLOY_ALLOW_BRANCH=1 "$D" "$SHA1" >"$T/out9" 2>&1; then fail "deploys with db not running"; else ok "refuses when db is not running"; fi
grep -q "first-deploy.sh" "$T/out9" && ok "refusal names first-deploy.sh" || fail "refusal names first-deploy.sh"
grep -q "up -d" "$T/calls" && fail "built although db was not running" || ok "nothing built when refused"
if FIRST_DEPLOY=1 FORCE=1 DEPLOY_ALLOW_BRANCH=1 "$D" "$SHA1" >/dev/null 2>&1; then fail "old FIRST_DEPLOY=1 flag still bypasses"; else ok "old FIRST_DEPLOY=1 flag does not bypass"; fi
grep -q "up -d" "$T/calls" && fail "built with old flag and db down" || ok "nothing built with old flag"
# 9b. first-deploy.sh: empty-db proof. The repo dir is named "repo", so the project is "repo".
F="$T/repo/deploy/first-deploy.sh"
: > "$STUB_CALLS"
if "$F" >/dev/null 2>&1; then fail "first-deploy without EXPECTED_COMPOSE_PROJECT"; else ok "first-deploy needs EXPECTED_COMPOSE_PROJECT"; fi
if EXPECTED_COMPOSE_PROJECT=other "$F" >/dev/null 2>&1; then fail "first-deploy wrong project"; else ok "first-deploy refuses wrong project name"; fi
touch "$STUB_VOLUME"; echo PG_VERSION > "$STUB_VOLUME_LIST"
if EXPECTED_COMPOSE_PROJECT=repo "$F" >"$T/out9b" 2>&1; then fail "first-deploy over a volume with data"; else ok "first-deploy refuses a volume holding PG_VERSION"; fi
grep -q "PG_VERSION" "$T/out9b" && ok "refusal says why" || fail "refusal says why"
grep -q "up -d" "$T/calls" && fail "started although volume had data" || ok "nothing started over live data"
: > "$STUB_VOLUME_LIST"
if EXPECTED_COMPOSE_PROJECT=repo "$F" >/dev/null 2>&1 && grep -q "up -d db" "$T/calls"; then ok "first-deploy starts db on an empty existing volume"; else fail "first-deploy empty volume"; fi
rm -f "$STUB_VOLUME"; : > "$STUB_CALLS"
if EXPECTED_COMPOSE_PROJECT=repo "$F" >/dev/null 2>&1 && grep -q "up -d db" "$T/calls"; then ok "first-deploy starts db when no volume exists"; else fail "first-deploy no volume"; fi
# 9c. postgres image missing or ambiguous -> fail closed, with and without a volume, nothing started
for mode in none two; do
  if [ "$mode" = none ]; then printf 'redis:7-alpine\n' > "$STUB_IMAGES"; else printf 'postgres:16\npostgres:15\n' > "$STUB_IMAGES"; fi
  for vol in no yes; do
    if [ "$vol" = yes ]; then touch "$STUB_VOLUME"; : > "$STUB_VOLUME_LIST"; else rm -f "$STUB_VOLUME"; fi
    : > "$STUB_CALLS"
    if EXPECTED_COMPOSE_PROJECT=repo "$F" >"$T/out9c" 2>&1; then fail "first-deploy image $mode volume $vol"; else ok "first-deploy refuses image=$mode volume=$vol"; fi
    grep -q "postgres image" "$T/out9c" && ok "refusal names the image problem ($mode/$vol)" || fail "image refusal message ($mode/$vol)"
    grep -q "up -d" "$T/calls" && fail "started with image $mode" || ok "nothing started with image $mode"
  done
done
# 9d. the pgvector image (Postgres 16 plus the vector extension) counts as the one postgres image
rm -f "$STUB_VOLUME"; : > "$STUB_CALLS"; printf 'pgvector/pgvector:pg16\nredis:7-alpine\n' > "$STUB_IMAGES"
if EXPECTED_COMPOSE_PROJECT=repo "$F" >/dev/null 2>&1 && grep -q "up -d db" "$T/calls"; then ok "first-deploy accepts the pgvector image"; else fail "first-deploy pgvector image"; fi
rm -f "$STUB_VOLUME"; printf 'postgres:16-alpine\nredis:7-alpine\n' > "$STUB_IMAGES"
rm -f "$STUB_DB_DOWN"; : > "$STUB_CALLS"
if EXPECTED_COMPOSE_PROJECT=repo "$F" >/dev/null 2>&1; then fail "first-deploy with db running"; else ok "first-deploy refuses when db already runs"; fi
grep -q "up -d" "$T/calls" && fail "started with db running" || ok "nothing started with db running"
touch "$STUB_VOLUME"
# 10. restore failure path (C2): app stays stopped, loud message, safety snapshot named, no rebuild
touch "$STUB_RESTORE_FAIL"
: > "$STUB_CALLS"
if "$T/repo/deploy/rollback.sh" --restore "$DUMP" --yes-overwrite-live-db "$SHA1" >"$T/out10" 2>&1; then fail "restore failure exits 0"; else ok "restore failure exits non-zero"; fi
grep -q "STOPPED" "$T/out10" && grep -q "UNKNOWN" "$T/out10" && ok "failure says app stopped, db unknown" || fail "failure message"
grep -q "Safety snapshot of the database before this restore: .*usam-" "$T/out10" && ok "failure names safety snapshot" || fail "safety snapshot named"
grep -q "RESTORE-FAILED" "$T/state/deploy.log" && ok "failure logged" || fail "restore failure logged"
grep -q "up -d" "$T/calls" && fail "rebuilt after failed restore" || ok "no rebuild after failed restore"
rm -f "$STUB_RESTORE_FAIL"
# 11. restore success path
if "$T/repo/deploy/rollback.sh" --restore "$DUMP" --yes-overwrite-live-db "$SHA1" >"$T/out11" 2>&1; then ok "restore success path"; else fail "restore success path"; cat "$T/out11"; fi

# 13. KEEP_BACKUPS below 1 or not a number is rejected before any dump; the newest snapshot survives KEEP_BACKUPS=1
BEFORE="$(ls "$T"/state/backups/ | wc -l)"
: > "$STUB_CALLS"
for kb in 0 abc -1; do
  if KEEP_BACKUPS="$kb" FORCE=1 "$D" "$SHA1" >"$T/out13" 2>&1; then fail "KEEP_BACKUPS=$kb accepted"; else ok "KEEP_BACKUPS=$kb rejected"; fi
  grep -q "KEEP_BACKUPS" "$T/out13" && ok "KEEP_BACKUPS=$kb message names the variable" || fail "KEEP_BACKUPS=$kb message"
done
grep -q "pg_dump" "$T/calls" && fail "dump taken despite bad KEEP_BACKUPS" || ok "no dump with bad KEEP_BACKUPS"
[ "$(ls "$T"/state/backups/ | wc -l)" = "$BEFORE" ] && ok "bad KEEP_BACKUPS deleted nothing" || fail "bad KEEP_BACKUPS deleted files"
KEEP_BACKUPS=1 FORCE=1 "$D" "$SHA1" >"$T/out13b" 2>&1 || true
NEWEST="$(grep -o 'Snapshot saved: .*' "$T/out13b" | cut -d' ' -f3-)"
[ -n "$NEWEST" ] && [ -s "$NEWEST" ] && ok "KEEP_BACKUPS=1 keeps the snapshot just taken" || fail "KEEP_BACKUPS=1 removed the new snapshot"
# 14. docker volume inspect: "No such volume" = missing, any other error = fail closed
touch "$STUB_VOLUME_ERR"; : > "$STUB_CALLS"
if FORCE=1 "$D" "$SHA1" >"$T/out14" 2>&1; then fail "deploy with volume inspect error"; else ok "deploy fails closed on volume inspect error"; fi
grep -q "volume inspect" "$T/out14" && ok "error names volume inspect" || fail "volume inspect error message"
if EXPECTED_COMPOSE_PROJECT=repo "$F" >"$T/out14b" 2>&1; then fail "first-deploy with volume inspect error"; else ok "first-deploy fails closed on volume inspect error"; fi
grep -q "up -d" "$T/calls" && fail "started or built after volume inspect error" || ok "nothing started after volume inspect error"
rm -f "$STUB_VOLUME_ERR"
# 15. wrong directory: project name must match EXPECTED_COMPOSE_PROJECT or an existing pgdata volume
rm -f "$STUB_VOLUME"; : > "$STUB_CALLS"
if FORCE=1 "$D" "$SHA1" >"$T/out15" 2>&1; then fail "deploy with no pgdata volume"; else ok "deploy refuses when project has no pgdata volume"; fi
grep -q "Wrong directory" "$T/out15" && ok "refusal says wrong directory" || fail "wrong directory message"
if "$T/repo/deploy/rollback.sh" "$SHA1" >/dev/null 2>&1; then fail "rollback with no pgdata volume"; else ok "rollback refuses when project has no pgdata volume"; fi
if "$T/repo/deploy/restore-test.sh" "$DUMP" >/dev/null 2>&1; then fail "restore-test with no pgdata volume"; else ok "restore-test refuses when project has no pgdata volume"; fi
if EXPECTED_COMPOSE_PROJECT=other FORCE=1 "$D" "$SHA1" >/dev/null 2>&1; then fail "deploy with wrong EXPECTED_COMPOSE_PROJECT"; else ok "deploy refuses a different EXPECTED_COMPOSE_PROJECT"; fi
grep -q "up -d" "$T/calls" && fail "built from wrong directory" || ok "nothing built from wrong directory"
if EXPECTED_COMPOSE_PROJECT=repo FORCE=1 "$D" "$SHA1" >/dev/null 2>&1; then ok "matching EXPECTED_COMPOSE_PROJECT is accepted"; else fail "matching EXPECTED_COMPOSE_PROJECT refused"; fi
touch "$STUB_VOLUME"

# 16. backup.sh: encrypted off-site backup. Fake gpg and a fake S3 CLI record their use.
printf '%s\n' '#!/usr/bin/env bash' 'out=""; while [ $# -gt 0 ]; do [ "$1" = "--output" ] && out="$2"; shift; done' 'cat > "$out"' > "$T/bin/gpg"
printf '%s\n' '#!/usr/bin/env bash' 'echo "aws $*" >> "$STUB_CALLS"' '[ -e "$STUB_UPLOAD_FAIL" ] && exit 1' 'exit 0' > "$T/bin/aws"
chmod +x "$T/bin/gpg" "$T/bin/aws"
export STUB_UPLOAD_FAIL="$T/upload-fail"
B="$T/repo/deploy/backup.sh"
touch "$STUB_VOLUME"; : > "$STUB_CALLS"
if "$B" >/dev/null 2>&1; then fail "backup without BACKUP_S3_URI"; else ok "backup needs BACKUP_S3_URI"; fi
if BACKUP_S3_URI=s3://b/p "$B" >/dev/null 2>&1; then fail "backup without an encryption recipient"; else ok "backup refuses without gpg or age recipient"; fi
grep -q "s3 cp" "$T/calls" && fail "uploaded without encryption" || ok "nothing uploaded without encryption"
if BACKUP_S3_URI=/tmp/x BACKUP_GPG_RECIPIENT=k "$B" >/dev/null 2>&1; then fail "backup to a non-s3 target"; else ok "backup refuses a non-s3 target"; fi
if BACKUP_S3_URI=s3://b/p BACKUP_GPG_RECIPIENT=k BACKUP_AGE_RECIPIENT=a "$B" >/dev/null 2>&1; then fail "backup with two recipients"; else ok "backup refuses two recipients"; fi
: > "$STUB_CALLS"
if BACKUP_S3_URI=s3://b/p/ BACKUP_GPG_RECIPIENT=k "$B" >"$T/out16" 2>&1; then ok "backup runs with gpg"; else fail "backup happy path"; cat "$T/out16"; fi
grep -q "s3 cp .*usam-daily-.*dump.gz.gpg s3://b/p/usam-daily-" "$T/calls" && ok "backup uploads the encrypted file" || fail "backup upload call"
grep -q "backup name=.*result=ok" "$T/state/deploy.log" && ok "backup logged" || fail "backup logged"
ls "$T"/state/offsite/usam-daily-* >/dev/null 2>&1 && fail "local copy kept after upload" || ok "local encrypted copy removed after upload"
touch "$STUB_UPLOAD_FAIL"
if BACKUP_S3_URI=s3://b/p BACKUP_GPG_RECIPIENT=k "$B" >/dev/null 2>&1; then fail "backup upload failure exits 0"; else ok "failed upload exits non-zero"; fi
ls "$T"/state/offsite/usam-daily-* >/dev/null 2>&1 && ok "failed upload keeps the encrypted file" || fail "failed upload lost the file"
rm -f "$STUB_UPLOAD_FAIL" "$T"/state/offsite/usam-daily-*
touch "$STUB_DB_DOWN"; : > "$STUB_CALLS"
if BACKUP_S3_URI=s3://b/p BACKUP_GPG_RECIPIENT=k "$B" >/dev/null 2>&1; then fail "backup with db down"; else ok "backup refuses when db is down"; fi
rm -f "$STUB_DB_DOWN"
bash -n "$B" && ok "backup.sh passes bash -n" || fail "backup.sh syntax"

# 12. RUNBOOK has the named first-deploy rollback and it never touches a volume
RB="$SRC/deploy/RUNBOOK.md"
SEC="$(sed -n '/^### Rollback of a FAILED first deploy/,/^## Deploy/p' "$RB")"
printf '%s\n' "$SEC" | grep -q 'docker compose rm -f' && printf '%s\n' "$SEC" | grep -q 'docker compose stop db' \
  && ok "RUNBOOK names the failed-first-deploy rollback steps" || fail "RUNBOOK failed-first-deploy rollback missing"
if printf '%s\n' "$SEC" | grep -E '^[0-9]+\. .*(down -v|volume rm|volume prune)' >/dev/null; then fail "rollback step touches a volume"; else ok "rollback steps never touch a volume"; fi
grep -q 'exactly one image' "$RB" && ok "RUNBOOK states the postgres image rule" || fail "RUNBOOK image rule missing"

# 17. The build runs the NEW commit's lib.sh and deploy.sh (two passes), and the public checks.
# 2026-12-23: bash had already read the old lib.sh, so the new restart_edge never ran (/ws/ = 502).
rm -f "$STUB_DB_DOWN" "$STUB_VOLUME_ERR" "$STUB_RESTORE_FAIL"; touch "$STUB_VOLUME"
echo 0 > "$STUB_HEALTH_FILE"
printf '%s\n' '#!/usr/bin/env bash' 'echo "curl $*" >> "$STUB_CALLS"' 'for a in "$@"; do last="$a"; done' \
  'case "$last" in' '  */sitemap.xml) printf "%s" "${STUB_SITEMAP_CODE:-200}" ;;' \
  '  */ws/) printf "%s" "${STUB_WS_CODE:-101}" ;;' 'esac' 'exit 0' > "$T/bin/curl"
chmod +x "$T/bin/curl"
export PUBLIC_HEALTH_URL="https://h.example/health/ready/" SMOKE_TRIES=2 SMOKE_WAIT=0

# 17a. .env without "web" in ALLOWED_HOSTS: refused before anything is built
git -C "$T/repo" checkout -q main
cp "$T/repo/.env" "$T/env.keep"
sed -i 's/^ALLOWED_HOSTS=.*/ALLOWED_HOSTS=h/' "$T/repo/.env"
: > "$STUB_CALLS"
if FORCE=1 "$D" "$SHA3" >"$T/out17a" 2>&1; then fail "deploys with ALLOWED_HOSTS lacking web"; else ok "refuses ALLOWED_HOSTS without web"; fi
grep -q "ALLOWED_HOSTS has no 'web'" "$T/out17a" && ok "message names ALLOWED_HOSTS and web" || fail "ALLOWED_HOSTS message"
grep -q "up -d" "$T/calls" && fail "built with ALLOWED_HOSTS lacking web" || ok "nothing built without web in ALLOWED_HOSTS"
sed -i 's/^ALLOWED_HOSTS=.*/ALLOWED_HOSTS=h, web/' "$T/repo/.env"
if FORCE=1 "$D" "$SHA3" >"$T/out17a2" 2>&1; then ok "ALLOWED_HOSTS with web (and a space) is accepted"; else fail "ALLOWED_HOSTS with web refused"; cat "$T/out17a2"; fi
cp "$T/env.keep" "$T/repo/.env"

# 17b. a commit whose lib.sh differs: the build must use ITS lib.sh
git -C "$T/repo" checkout -q main
printf '\nrestart_edge() { echo "docker NEWLIB-restart-edge" >> "$STUB_CALLS"; compose restart nginx; }\n' >> "$T/repo/deploy/lib.sh"
git -C "$T/repo" add deploy/lib.sh; git -C "$T/repo" commit -q -m newlib
git -C "$T/repo" push -q origin main
SHA4="$(git -C "$T/repo" rev-parse HEAD)"
git -C "$T/repo" checkout -q --detach "$SHA1"
: > "$STUB_CALLS"
if FORCE=1 "$D" "$SHA4" >"$T/out17b" 2>&1; then ok "two-pass deploy succeeds"; else fail "two-pass deploy"; cat "$T/out17b"; fi
grep -q "NEWLIB-restart-edge" "$T/calls" && ok "the build ran the new commit's lib.sh" || fail "the build ran the OLD lib.sh"
[ "$(git -C "$T/repo" rev-parse HEAD)" = "$SHA4" ] && ok "HEAD is the new commit" || fail "HEAD is not the new commit"
grep -q "Public checks OK" "$T/out17b" && ok "public checks ran and passed" || fail "public checks did not run"
grep -q "previous=$SHA1" "$T/state/deploy.log" && ok "log keeps the previous sha" || fail "previous sha not logged"
grep -q "sitemap.xml" "$T/calls" && grep -q "/ws/" "$T/calls" && ok "sitemap and websocket were requested" || fail "sitemap or websocket not requested"

# 17c. public checks fail: /sitemap.xml = 503, or /ws/ = 502
if STUB_SITEMAP_CODE=503 FORCE=1 "$D" "$SHA4" >"$T/out17c" 2>&1; then fail "deploy OK with sitemap 503"; else ok "sitemap 503 fails the deploy"; fi
grep -q "sitemap.xml returned '503'" "$T/out17c" && ok "failure names sitemap and 503" || fail "sitemap failure message"
if STUB_WS_CODE=502 FORCE=1 "$D" "$SHA4" >"$T/out17d" 2>&1; then fail "deploy OK with ws 502"; else ok "websocket 502 fails the deploy"; fi
grep -q "websocket handshake" "$T/out17d" && ok "failure names the websocket" || fail "websocket failure message"
if STUB_WS_CODE=403 FORCE=1 "$D" "$SHA4" >"$T/out17e" 2>&1; then ok "a refused handshake (403) is not a 5xx"; else fail "ws 403 treated as failure"; fi
unset PUBLIC_HEALTH_URL

# 17d. pass 2 cannot be entered by hand without a snapshot written by pass 1
: > "$STUB_CALLS"
if DEPLOY_REEXEC=1 DEPLOY_PREVIOUS="$SHA1" DEPLOY_SNAPSHOT=/nonexistent DEPLOY_SCHEMA=no "$D" "$SHA4" >"$T/out17f" 2>&1; then fail "pass 2 without a snapshot"; else ok "pass 2 refuses without a snapshot"; fi
grep -q "no snapshot from pass 1" "$T/out17f" && ok "message says to start again" || fail "pass 2 refusal message"
grep -q "up -d" "$T/calls" && fail "built in pass 2 without a snapshot" || ok "nothing built without a snapshot"

[ "$FAILS" -eq 0 ] || { echo "--- test 7 output"; cat "$T/out7"; }
echo "failures: $FAILS"
[ "$FAILS" -eq 0 ]
