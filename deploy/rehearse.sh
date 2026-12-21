#!/bin/sh
# Run from the repository root. No published ports, host trust changes or live services.
set -eu
TLS_DIR=$(mktemp -d)
export TLS_DIR
export COMPOSE_PROJECT_NAME="dharana-test-$$"
export REALM_FILE="$TLS_DIR/dharana-realm.json"
PG_TEST_PASSWORD=$(openssl rand -hex 24)
export PG_TEST_PASSWORD
compose() { docker compose -f deploy/compose.yaml "$@"; }
cleanup() {
    compose down --volumes || echo "Check disposable project $COMPOSE_PROJECT_NAME" >&2
    rm -f "$REALM_FILE" "$TLS_DIR/fullchain.pem" "$TLS_DIR/privkey.pem"
    rmdir "$TLS_DIR"
}
trap cleanup EXIT
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=keycloak \
  -addext 'subjectAltName=DNS:keycloak,DNS:dharana.niteshagrawal.net' \
  -keyout "$TLS_DIR/privkey.pem" -out "$TLS_DIR/fullchain.pem" 2>/dev/null
# Only disposable files within the private temporary directory are mounted.
chmod 644 "$TLS_DIR/privkey.pem"
SMOKE_SECRET=$(openssl rand -hex 32)
export SMOKE_SECRET
uv run python deploy/smoke.py seed
compose build gateway
compose up -d --no-build
compose exec -T nginx nginx -t
printf '%s\n' "$SMOKE_SECRET" | compose exec -T gateway python /tmp/smoke.py
