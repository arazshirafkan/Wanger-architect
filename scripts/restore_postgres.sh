#!/usr/bin/env bash
set -Eeuo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: restore_postgres.sh <encrypted-backup.gpg> <backup.sha256>" >&2
  exit 2
fi
encrypted_file="$(realpath "$1")"
checksum_file="$(realpath "$2")"
: "${PGHOST:?PGHOST is required}"
: "${PGDATABASE:?PGDATABASE must name a new empty restore database}"
: "${PGUSER:?PGUSER is required}"
: "${BACKUP_PASSPHRASE_FILE:?BACKUP_PASSPHRASE_FILE is required}"
: "${RESTORE_ENVIRONMENT:?Set RESTORE_ENVIRONMENT=staging explicitly}"
: "${RESTORE_TARGET_LABEL:?Set RESTORE_TARGET_LABEL=isolated-staging explicitly}"
: "${RESTORE_CONFIRM:?Explicit restore confirmation is required}"

if [[ "$RESTORE_ENVIRONMENT" != "staging" || "$RESTORE_TARGET_LABEL" != "isolated-staging" ]]; then
  echo "Refusing restore: only an isolated staging restore target is accepted." >&2
  exit 2
fi
if [[ "$RESTORE_CONFIRM" != "RESTORE_TO_EMPTY_STAGING_DATABASE" ]]; then
  echo "RESTORE_CONFIRM did not match the required safety phrase." >&2
  exit 2
fi
if [[ "$PGDATABASE" != *_restore ]]; then
  echo "Refusing restore: PGDATABASE must end in _restore." >&2
  exit 2
fi
if [[ "${APP_ENV:-}" != "test" ]] && {
  [[ "${APP_ENV:-}" != "staging" ]] || [[ "$PGDATABASE" != *staging*_restore ]]
}; then
  echo "Refusing restore: APP_ENV must be staging and target name must identify staging." >&2
  exit 2
fi
if [[ ! -s "$encrypted_file" || ! -s "$checksum_file" || ! -s "$BACKUP_PASSPHRASE_FILE" ]]; then
  echo "Backup, checksum or passphrase file is missing/empty." >&2
  exit 2
fi
for command in psql pg_restore gpg sha256sum; do
  command -v "$command" >/dev/null || { echo "Missing required command: $command" >&2; exit 2; }
done

(
  cd "$(dirname "$encrypted_file")"
  sha256sum --check "$(basename "$checksum_file")"
)

existing_objects="$(psql -X -A -t -v ON_ERROR_STOP=1 \
  -c "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname NOT IN ('pg_catalog','information_schema') AND c.relkind IN ('r','p','v','m','S','f');")"
if [[ "$existing_objects" != "0" ]]; then
  echo "Refusing restore: target database is not empty." >&2
  exit 2
fi

umask 077
plain_file="$(mktemp "${TMPDIR:-/tmp}/wanger-pg-restore.XXXXXX")"
cleanup() { rm -f "$plain_file"; }
trap cleanup EXIT

gpg --batch --yes --pinentry-mode loopback \
  --passphrase-file "$BACKUP_PASSPHRASE_FILE" \
  --decrypt --output "$plain_file" "$encrypted_file"
pg_restore --single-transaction --exit-on-error --no-owner --no-acl --dbname="$PGDATABASE" "$plain_file"
echo "Restore completed into isolated database: $PGDATABASE"
