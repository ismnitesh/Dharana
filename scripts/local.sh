#!/bin/sh
# Launch from either CLI or directly. Reserve stdout for MCP when bridging.
set -eu
umask 077
cd "$(dirname "$0")/.."
state="$HOME/.local/share/dharana-local"
case "${1:-}" in
  up|down|status|bridge|check) ;;
  *) echo "Usage: $0 up|down|status|bridge|check" >&2; exit 2 ;;
esac
case "$(docker context inspect --format '{{.Endpoints.docker.Host}}')" in
  unix://*) ;;
  *) echo 'Select a local Docker socket first.' >&2; exit 1 ;;
esac
if [ "$1" = up ] && [ ! -d "$state" ]; then
  mkdir -p "$(dirname "$state")"
  mkdir "$state"
  openssl rand -hex 24 > "$state/postgres"
  openssl rand -hex 32 > "$state/client"
fi
if [ ! -s "$state/client" ] || [ ! -s "$state/postgres" ]; then
  echo "Missing local credentials. Restore $state with its matching volumes." >&2
  exit 1
fi
# Refresh older generated imports without rotating the persistent client.
if [ "$1" = up ]; then
  export REALM_FILE="$state/realm.new"
  uv run --frozen python deploy/smoke.py seed
  chmod 644 "$REALM_FILE"
  mv "$REALM_FILE" "$state/realm.json"
fi
if [ ! -s "$state/realm.json" ]; then
  echo "Missing local identity. Check $state and run sh scripts/local.sh up." >&2
  exit 1
fi
export REALM_FILE="$state/realm.json" TLS_DIR="$state"
PG_TEST_PASSWORD=$(cat "$state/postgres")
export PG_TEST_PASSWORD
compose() {
  SMOKE_SECRET=$(cat "$state/client") docker compose --env-file /dev/null \
    -p dharana-local -f deploy/compose.yaml -f deploy/local.yaml "$@"
}
bridge() {
  { cat "$state/client"; cat; } | compose exec -T gateway python /tmp/local_bridge.py
}
case "$1" in
  up)
    if ! openssl x509 -checkend 86400 -noout -in "$state/fullchain.pem" >/dev/null 2>&1; then
      openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj /CN=keycloak \
        -addext 'subjectAltName=DNS:keycloak' -keyout "$state/privkey.pem" \
        -out "$state/fullchain.pem" 2>/dev/null
      chmod 644 "$state/privkey.pem" "$state/fullchain.pem"
      compose stop gateway keycloak
    fi
    compose build gateway
    compose up -d --no-build keycloak worker
    bridge </dev/null
    ;;
  down) compose down ;;
  status) compose ps -a ;;
  bridge) bridge ;;
  check) shift; .venv/bin/python scripts/check-local.py "$@" ;;
esac
