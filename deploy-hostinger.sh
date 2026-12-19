#!/usr/bin/env bash
# ══════════════════════════════════════════════════════════════
#  PDCN CRM - one-command deploy for a Hostinger VPS (Ubuntu 22/24)
#  Usage (as root, from the folder that contains backend/ and frontend/):
#      sudo bash deploy-hostinger.sh pdcn.cloud you@example.com
#  Re-run any time to update code: it keeps .env, the database and uploads.
# ══════════════════════════════════════════════════════════════
set -euo pipefail

DOMAIN="${1:-pdcn.cloud}"
EMAIL="${2:-}"                      # for Let's Encrypt expiry notices
SRC="$(cd "$(dirname "$0")" && pwd)"
APP_DIR="/opt/pdcn-crm"
BACKEND="$APP_DIR/backend"
SERVICE="pdcn-crm"
APP_USER="pdcn"
DB_NAME="pdcn_crm"
DB_USER="pdcn_crm"
CRED_FILE="/root/pdcn-credentials.txt"
PORT="${PDCN_PORT:-8010}"          # local port; must be free (other apps share this VPS)
ENABLE_UFW="${ENABLE_UFW:-0}"      # set 1 only if you want this script to turn the firewall on

if ss -ltn | awk '{print $4}' | grep -q ":$PORT\$" && ! systemctl is-active --quiet pdcn-crm; then
  echo "Port $PORT is already used by another app. Re-run with PDCN_PORT=<free port>."; exit 1
fi

[ "$(id -u)" -eq 0 ] || { echo "Run as root (sudo)."; exit 1; }
[ -d "$SRC/backend" ] && [ -d "$SRC/frontend" ] || { echo "Run from the folder containing backend/ and frontend/."; exit 1; }

echo "[1/8] System packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3 python3-venv python3-pip postgresql postgresql-contrib nginx certbot python3-certbot-nginx ufw rsync curl

echo "[2/8] App user and files"
id "$APP_USER" >/dev/null 2>&1 || useradd --system --home "$APP_DIR" --shell /usr/sbin/nologin "$APP_USER"
mkdir -p "$APP_DIR"
rsync -a --delete \
  --exclude 'backend/.env' --exclude 'backend/venv' --exclude 'backend/uploads' \
  --exclude '__pycache__' --exclude '.pytest_cache' --exclude 'tests' \
  "$SRC/backend" "$SRC/frontend" "$SRC/ops" "$APP_DIR/"
mkdir -p "$BACKEND/uploads"

echo "[3/8] PostgreSQL database"
systemctl enable --now postgresql
PGPORT="$(su postgres -c "psql -tAc 'SHOW port'")"
NEW_DB=0
if ! su postgres -c "psql -tAc \"SELECT 1 FROM pg_roles WHERE rolname='$DB_USER'\"" | grep -q 1; then
  DB_PASS="$(python3 -c 'import secrets;print(secrets.token_urlsafe(24))')"
  su postgres -c "psql -qc \"CREATE ROLE $DB_USER LOGIN PASSWORD '$DB_PASS'\""
  su postgres -c "psql -qc \"CREATE DATABASE $DB_NAME OWNER $DB_USER\""
  NEW_DB=1
fi

echo "[4/8] Environment file"
if [ ! -f "$BACKEND/.env" ]; then
  [ "$NEW_DB" = 1 ] || { echo "Database exists but .env is missing; restore .env first."; exit 1; }
  gen() { python3 -c 'import secrets;print(secrets.token_urlsafe(48))'; }
  ADMIN_PASS="$(python3 -c 'import secrets;print(secrets.token_urlsafe(14))')"
  cat > "$BACKEND/.env" <<ENV
APP_NAME=PDCN CRM
APP_ENV=production
DEBUG=false
SECRET_KEY=$(gen)
JWT_SECRET_KEY=$(gen)
DATABASE_URL=postgresql://$DB_USER:$DB_PASS@127.0.0.1:$PGPORT/$DB_NAME
FRONTEND_URL=https://$DOMAIN
EXTRA_CORS_ORIGINS_STR=https://www.$DOMAIN
UPLOAD_DIR=$BACKEND/uploads
SUPER_ADMIN_EMAIL=${EMAIL:-admin@$DOMAIN}
SUPER_ADMIN_PASSWORD=$ADMIN_PASS
SUPER_ADMIN_NAME=Super Admin
ENABLE_DEMO=true
WHATSAPP_NUMBER=
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
ENV
  umask 077
  printf 'PDCN CRM super admin\nURL:      https://%s/templates/login.html\nEmail:    %s\nPassword: %s\n(change it after first login; delete this file afterwards)\n' \
    "$DOMAIN" "${EMAIL:-admin@$DOMAIN}" "$ADMIN_PASS" > "$CRED_FILE"
  echo "  Created .env. Super admin login saved to $CRED_FILE (root only)."
fi
chown -R "$APP_USER:$APP_USER" "$APP_DIR"
chmod 600 "$BACKEND/.env"

echo "[5/8] Python environment, migrations, super admin"
cd "$BACKEND"
[ -d venv ] || python3 -m venv venv
venv/bin/pip install -q --upgrade pip
venv/bin/pip install -q -r requirements.txt gunicorn
chown -R "$APP_USER:$APP_USER" "$APP_DIR"
su -s /bin/bash "$APP_USER" -c "cd $BACKEND && venv/bin/python migrate.py"
if [ ! -f "$BACKEND/.seed_done" ]; then
  su -s /bin/bash "$APP_USER" -c "cd $BACKEND && venv/bin/python seed.py" && touch "$BACKEND/.seed_done" && chown "$APP_USER:$APP_USER" "$BACKEND/.seed_done"
fi

echo "[6/8] systemd service"
cat > /etc/systemd/system/$SERVICE.service <<UNIT
[Unit]
Description=PDCN CRM
After=network.target postgresql.service

[Service]
User=$APP_USER
Group=$APP_USER
WorkingDirectory=$BACKEND
EnvironmentFile=$BACKEND/.env
ExecStart=$BACKEND/venv/bin/gunicorn main:app --workers 2 --worker-class uvicorn.workers.UvicornWorker --bind 127.0.0.1:$PORT --access-logfile - --error-logfile -
Restart=always
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now $SERVICE
systemctl restart $SERVICE

echo "[7/8] nginx + firewall"
cat > /etc/nginx/sites-available/$SERVICE <<NGINX
server {
    listen 80;
    server_name $DOMAIN www.$DOMAIN;
    client_max_body_size 20M;
    location /static/ {
        alias $APP_DIR/frontend/static/;
        expires 7d;
    }
    location / {
        proxy_pass http://127.0.0.1:$PORT;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_read_timeout 60s;
    }
}
NGINX
ln -sf /etc/nginx/sites-available/$SERVICE /etc/nginx/sites-enabled/$SERVICE
# existing sites (e.g. taxlyhrms.com) and the default server are left untouched
nginx -t && systemctl reload nginx
if [ "$ENABLE_UFW" = 1 ]; then ufw allow OpenSSH >/dev/null; ufw allow 'Nginx Full' >/dev/null; ufw --force enable >/dev/null; else echo '  (firewall left unchanged)'; fi

echo "[8/8] HTTPS certificate + nightly backup"
CERT_ARGS=(--nginx -d "$DOMAIN" -d "www.$DOMAIN" --redirect --non-interactive --agree-tos)
[ -n "$EMAIL" ] && CERT_ARGS+=(-m "$EMAIL") || CERT_ARGS+=(--register-unsafely-without-email)
certbot "${CERT_ARGS[@]}" || echo "  !! Certificate failed - check DNS points here, then re-run this script."
chmod +x "$APP_DIR/ops/backup.sh"
echo "30 2 * * * root APP_DIR=$APP_DIR $APP_DIR/ops/backup.sh >> /var/log/pdcn-backup.log 2>&1" > /etc/cron.d/pdcn-backup

sleep 3
echo; echo "Health: $(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:$PORT/health) (expect 200)"
echo "Open https://$DOMAIN"
[ -f "$CRED_FILE" ] && echo "Super admin login: cat $CRED_FILE"
echo "Logs: journalctl -u $SERVICE -f"
