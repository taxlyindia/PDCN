#!/usr/bin/env bash
# Usage: ops/restore.sh /var/backups/crm/db-YYYYmmdd-HHMMSS.dump   (restores INTO the DB in backend/.env)
set -euo pipefail
DUMP="${1:?path to .dump file}"
APP_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DB_URL="$(grep -E '^DATABASE_URL=' "$APP_DIR/backend/.env" | head -1 | cut -d= -f2- | sed 's#postgresql+psycopg2#postgresql#')"
read -r -p "This REPLACES data in the target database. Type YES to continue: " ok
[ "$ok" = "YES" ] || exit 1
pg_restore --clean --if-exists --no-owner -d "$DB_URL" "$DUMP"
echo "restore finished - restart the app"
