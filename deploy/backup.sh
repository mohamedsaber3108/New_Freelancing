#!/usr/bin/env bash
# Daily off-site backup: pg_dump -> gzip -> encrypt (gpg or age) -> aws s3 cp.
# Runs ON THE SERVER from a cron or systemd timer (see RUNBOOK.md, "Backup and restore").
# Never uploads an unencrypted dump. Retention (30 days) is an S3 lifecycle rule, not this script.
#
#   EXPECTED_HOSTNAME=<hostname> BACKUP_S3_URI=s3://<bucket>/<prefix> \
#     BACKUP_GPG_RECIPIENT=<key id>   (or BACKUP_AGE_RECIPIENT=<age public key>) \
#     deploy/backup.sh
#
# Names only. AWS access comes from the instance role or the usual AWS_* variables or AWS_PROFILE;
# this script never reads or prints a secret value.
set -euo pipefail
# shellcheck source=lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

check_host
check_compose_project
init_state
[ -n "${BACKUP_S3_URI:-}" ] || die "set BACKUP_S3_URI (s3://<bucket>/<prefix>)"
case "$BACKUP_S3_URI" in s3://*) ;; *) die "BACKUP_S3_URI must start with s3://" ;; esac
if [ -n "${BACKUP_GPG_RECIPIENT:-}" ] && [ -n "${BACKUP_AGE_RECIPIENT:-}" ]; then
  die "set only one of BACKUP_GPG_RECIPIENT and BACKUP_AGE_RECIPIENT"
fi
if [ -n "${BACKUP_GPG_RECIPIENT:-}" ]; then ENC=gpg; EXT=gpg
elif [ -n "${BACKUP_AGE_RECIPIENT:-}" ]; then ENC=age; EXT=age
else die "set BACKUP_GPG_RECIPIENT or BACKUP_AGE_RECIPIENT. Refusing to upload an unencrypted dump."; fi
command -v "$ENC" >/dev/null 2>&1 || die "$ENC is not installed"
command -v aws >/dev/null 2>&1 || die "aws CLI is not installed"
db_running || die "database container is not running"

WORK="$STATE_DIR/offsite"
mkdir -p "$WORK"; chmod 700 "$WORK"
NAME="usam-daily-$(date -u +%Y%m%dT%H%M%SZ).dump.gz.$EXT"
OUT="$WORK/$NAME"
# The encrypted file only ever exists under its final name after every stage succeeded.
trap 'rm -f "$OUT.part"' EXIT

say "Dumping, compressing and encrypting ($ENC)"
if [ "$ENC" = gpg ]; then
  compose exec -T "$DB_SERVICE" pg_dump -U "$DB_USER" -Fc "$DB_NAME" | gzip -9 \
    | gpg --batch --yes --encrypt --recipient "$BACKUP_GPG_RECIPIENT" --output "$OUT.part" \
    || die "dump, compress or encrypt failed. Nothing was uploaded."
else
  compose exec -T "$DB_SERVICE" pg_dump -U "$DB_USER" -Fc "$DB_NAME" | gzip -9 \
    | age --encrypt --recipient "$BACKUP_AGE_RECIPIENT" --output "$OUT.part" \
    || die "dump, compress or encrypt failed. Nothing was uploaded."
fi
[ -s "$OUT.part" ] || die "encrypted backup is empty. Nothing was uploaded."
mv "$OUT.part" "$OUT"

say "Uploading $NAME"
if ! aws s3 cp "$OUT" "${BACKUP_S3_URI%/}/$NAME" --only-show-errors; then
  log_event "backup name=$NAME result=UPLOAD-FAILED"
  die "upload failed. The encrypted file is kept at $OUT for a retry."
fi
rm -f "$OUT"
log_event "backup name=$NAME enc=$ENC result=ok"
say "Backup uploaded: ${BACKUP_S3_URI%/}/$NAME"
