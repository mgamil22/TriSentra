#!/usr/bin/env bash
set -euo pipefail

if (( EUID != 0 )); then
    echo 'Run this script with sudo on the dedicated Ubuntu VM.' >&2
    exit 1
fi

vm_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_dir="$(cd -- "$vm_dir/../.." && pwd)"
umask 022

apt-get update
apt-get install -y nginx postgresql python3-venv openssl curl rsync
systemctl enable --now postgresql
id trisentra >/dev/null 2>&1 || useradd --system --user-group --no-create-home trisentra

install -d -m 0755 /opt/trisentra
rsync -a --delete --chown=root:root --exclude=__pycache__ "$repo_dir/app/" /opt/trisentra/app/
rsync -a --delete --chown=root:root "$repo_dir/database/" /opt/trisentra/database/
python3 -m venv /opt/trisentra/.venv
/opt/trisentra/.venv/bin/pip install -r "$repo_dir/requirements.txt" 'gunicorn>=23,<24'

install -d -m 0700 /etc/trisentra
if [[ ! -f /etc/trisentra/app.env ]]; then
    (
        umask 077
        printf 'DATABASE_URL=postgresql://trisentra_runtime:%s@127.0.0.1:5432/trisentra\n' "$(openssl rand -hex 24)"
        printf 'SECRET_KEY=%s\n' "$(openssl rand -hex 32)"
        printf 'TRISENTRA_SECURE_COOKIES=0\nTRISENTRA_TIME_ZONE=Africa/Cairo\n'
    ) > /etc/trisentra/app.env
fi
if [[ ! -f /etc/trisentra/demo-passphrase ]]; then
    (umask 077; openssl rand -hex 12 > /etc/trisentra/demo-passphrase)
fi
source /etc/trisentra/app.env
runtime_password="${DATABASE_URL#postgresql://trisentra_runtime:}"
runtime_password="${runtime_password%%@*}"

cd /opt/trisentra
TRISENTRA_DB_PASSWORD="$runtime_password" runuser -u postgres -- psql -X -v ON_ERROR_STOP=1 <<'SQL'
\getenv runtime_password TRISENTRA_DB_PASSWORD
SELECT 'CREATE ROLE trisentra_runtime LOGIN'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'trisentra_runtime') \gexec
ALTER ROLE trisentra_runtime PASSWORD :'runtime_password';
SELECT 'CREATE DATABASE trisentra'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'trisentra') \gexec
SQL

runuser -u postgres -- env DATABASE_URL=postgresql:///trisentra SECRET_KEY="$SECRET_KEY" \
    TRISENTRA_DEMO_PASSPHRASE="$(< /etc/trisentra/demo-passphrase)" \
    /opt/trisentra/.venv/bin/flask --app app init-login-monitor
runuser -u postgres -- psql -X -d trisentra -v ON_ERROR_STOP=1 \
    -f /opt/trisentra/database/awareness_quiz.sql \
    -f /opt/trisentra/database/awareness_quiz_seed.sql \
    -f - < "$vm_dir/runtime-grants.sql"

install -m 0644 "$vm_dir/trisentra.service" /etc/systemd/system/trisentra.service
install -m 0644 "$vm_dir/nginx.conf" /etc/nginx/sites-available/trisentra
ln -sfn /etc/nginx/sites-available/trisentra /etc/nginx/sites-enabled/trisentra
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl daemon-reload
systemctl enable --now trisentra nginx
systemctl restart trisentra
systemctl reload nginx
curl --fail --silent --show-error --retry 5 --retry-all-errors --max-time 5 --output /dev/null http://127.0.0.1/login
echo 'TriSentra login is reachable through Nginx. Read the synthetic passphrase with sudo cat /etc/trisentra/demo-passphrase.'
