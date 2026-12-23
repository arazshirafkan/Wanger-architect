#!/usr/bin/env bash
set -Eeuo pipefail

: "${PGHOST:?PGHOST is required}"
: "${PGDATABASE:?PGDATABASE is required}"
: "${PGUSER:?PGUSER is required}"
: "${BACKUP_DIR:?BACKUP_DIR must point outside the database provider and repository}"
: "${BACKUP_PASSPHRASE_FILE:?BACKUP_PASSPHRASE_FILE is required}"
: "${BACKUP_ENVIRONMENT:?Set BACKUP_ENVIRONMENT=staging explicitly}"

if [[ "$BACKUP_ENVIRONMENT" != "staging" ]]; then
  echo "Refusing backup: only isolated staging databases are accepted by this helper." >&2
  exit 2
fi
if [[ ! -s "$BACKUP_PASSPHRASE_FILE" ]]; then
  echo "Backup passphrase file is missing or empty." >&2
  exit 2
fi
for command in pg_dump gpg sha256sum; do
  command -v "$command" >/dev/null || { echo "Missing required command: $command" >&2; exit 2; }
done

umask 077
mkdir -p "$BACKUP_DIR"
timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
label="${BACKUP_LABEL:-wanger-architect-staging}"
plain_file="$(mktemp "${TMPDIR:-/tmp}/wanger-pg-backup.XXXXXX")"
encrypted_file="$BACKUP_DIR/$label-$timestamp.dump.gpg"
checksum_file="$encrypted_file.sha256"
cleanup() { rm -f "$plain_file"; }
trap cleanup EXIT

pg_dump --format=custom --no-owner --no-acl --file "$plain_file"
gpg --batch --yes --pinentry-mode loopback \
  --passphrase-file "$BACKUP_PASSPHRASE_FILE" \
  --symmetric --cipher-algo AES256 --output "$encrypted_file" "$plain_file"
(
  cd "$BACKUP_DIR"
  sha256sum "$(basename "$encrypted_file")" > "$(basename "$checksum_file")"
)
chmod 600 "$encrypted_file" "$checksum_file"
printf 'Encrypted staging backup created: %s\n' "$encrypted_file"
printf 'SHA-256 sidecar created: %s\n' "$checksum_file"
printf 'Store both artifacts outside the database provider; retain the passphrase separately.\n'
