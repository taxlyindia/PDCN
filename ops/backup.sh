#!/usr/bin/env bash
# Nightly backup: PostgreSQL dump + uploaded files, keeps the newest $KEEP_DAYS days.
# Cron example (02:30 daily):  30 2 * * * /opt/crm/ops/backup.sh >> /var/log/crm-backup.log 2>&1
set -euo pipefail
BACKUP_DIR="${BACKUP_DIR:-/var/backups/crm}"
KEEP_DAYS="${KEEP_DAYS:-14}"
APP_DIR="${APP_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
ENV_FILE="${ENV_FILE:-$APP_DIR/backend/.env}"
STAMP="$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"

# DATABASE_URL from .env (postgresql[+psycopg2]://user:pass@host:port/db)
DB_URL="$(grep -E '^DATABASE_URL=' "$ENV_FILE" | head -1 | cut -d= -f2- | sed 's#postgresql+psycopg2#postgresql#')"
[ -n "$DB_URL" ] || { echo "DATABASE_URL not found in $ENV_FILE"; exit 1; }

pg_dump --format=custom --no-owner "$DB_URL" -f "$BACKUP_DIR/db-$STAMP.dump"
UPLOADS="${UPLOAD_DIR:-$APP_DIR/backend/uploads}"
[ -d "$UPLOADS" ] && tar -czf "$BACKUP_DIR/uploads-$STAMP.tar.gz" -C "$(dirname "$UPLOADS")" "$(basename "$UPLOADS")"

find "$BACKUP_DIR" -type f \( -name 'db-*.dump' -o -name 'uploads-*.tar.gz' \) -mtime +"$KEEP_DAYS" -delete
echo "[$(date -Is)] backup ok: db-$STAMP.dump"
# Tip: copy $BACKUP_DIR off the server too (rclone/rsync/S3) - a backup on the same disk is not a backup.
