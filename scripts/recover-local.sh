#!/usr/bin/env bash
# Disposable, synthetic recovery drill only. Never reads configured production URLs.
set -euo pipefail
unset DHARANA_RESTORE_PROBE DHARANA_RUN_PROVIDER OPENAI_API_KEY DHARANA_SEARCH_API_KEY
export GRAPHITI_TELEMETRY_ENABLED=false
POSTGRES_PASSWORD=$(openssl rand -hex 24)
export POSTGRES_PASSWORD
work=$(mktemp -d)
containers=()
cleanup() {
  for id in "${containers[@]}"; do docker rm -fv "$id" >/dev/null || true; done
  rm -f "$work"/{pg.dump,queue.rdb,graph.rdb,original,restored}
  rmdir "$work"
}
trap cleanup EXIT

# Use the same image IDs for both passes, even if tags move.
image() {
  docker image inspect "$1" >/dev/null 2>&1 || docker pull "$1" >&2
  docker image inspect --format '{{.Id}}' "$1"
}
postgres=$(image postgres:16-alpine)
redis=$(image redis:7-alpine)
falkor=$(image falkordb/falkordb:latest)
create() {
  created=$(docker create -p "127.0.0.1::$1" "${@:2}")
  containers+=("$created")
}
port() {
  local mapping number
  mapping=$(docker port "$1" "$2/tcp") || return 1
  [[ "$mapping" =~ ^127[.]0[.]0[.]1:([1-9][0-9]{0,4})$ ]] || return 1
  number=${BASH_REMATCH[1]}
  (( number <= 65535 )) || return 1
  echo "$number"
}
wait_ready() {
  for i in {1..60}; do
    if docker exec "$pg" pg_isready -h 127.0.0.1 -U postgres -d dharana_test >/dev/null &&
       docker exec "$queue" redis-cli ping | grep -qx PONG &&
       docker exec "$graph" redis-cli ping | grep -qx PONG; then return; fi
    sleep 1
  done
  echo 'Storage failed to start' >&2
  exit 1
}
start() {
  create 5432 -e POSTGRES_PASSWORD -e POSTGRES_DB=dharana_test "$postgres"
  pg=$created
  create 6379 "$redis"
  queue=$created
  create 6379 "$falkor"
  graph=$created
  if [[ "$1" == restore ]]; then
    docker cp "$work/queue.rdb" "$queue:$queue_file"
    docker cp "$work/graph.rdb" "$graph:$graph_file"
  fi
  docker start "$pg" "$queue" "$graph" >/dev/null
  wait_ready
  local pg_port queue_port graph_port
  pg_port=$(port "$pg" 5432)
  queue_port=$(port "$queue" 6379)
  graph_port=$(port "$graph" 6379)
  export DHARANA_POSTGRES_URL="postgresql+asyncpg://postgres:$POSTGRES_PASSWORD@127.0.0.1:$pg_port/dharana_test"
  export DHARANA_TEST_POSTGRES_URL="$DHARANA_POSTGRES_URL"
  export DHARANA_TEST_REDIS_URL="redis://127.0.0.1:$queue_port"
  export DHARANA_TEST_FALKORDB_URL="redis://127.0.0.1:$graph_port"
}
snapshot() {
  local dir file
  dir=$(docker exec "$1" redis-cli --raw CONFIG GET dir | tail -1)
  file=$(docker exec "$1" redis-cli --raw CONFIG GET dbfilename | tail -1)
  docker exec "$1" redis-cli SAVE | grep -qx OK
  docker cp "$1:$dir/$file" "$work/$2.rdb"
  echo "$dir/$file"
}
manifest() {
  docker exec "$pg" psql -XAt -v ON_ERROR_STOP=1 -U postgres -d dharana_test -c \
    'SELECT owner_id,id,status,content_sha256 FROM episodes ORDER BY owner_id,id'
  docker exec "$queue" redis-cli --raw XRANGE dharana:ingest - +
  docker exec "$graph" redis-cli --raw GRAPH.LIST | sort | while read -r group; do
    [[ -n "$group" ]] || continue
    echo "$group"
    docker exec "$graph" redis-cli --raw GRAPH.RO_QUERY "$group" \
      'MATCH ()-[e:RELATES_TO]->() RETURN e.fact,e.episodes ORDER BY e.fact' | sed '/^Query internal execution time:/d; /^Cached execution:/d; /^Graph version:/d'
  done
}

start original
uv run alembic upgrade head
uv run pytest -q tests/integration/test_readiness.py::test_concurrent_tenants
# No active writers after pytest exits. Capture a consistent paused stack.
manifest > "$work/original"
grep -q 'Database uses engine' "$work/original"
test "$(docker exec "$queue" redis-cli XLEN dharana:ingest)" = 8
docker exec "$pg" pg_dump -U postgres -Fc dharana_test > "$work/pg.dump"
queue_file=$(snapshot "$queue" queue)
graph_file=$(snapshot "$graph" graph)
docker stop "$pg" "$queue" "$graph" >/dev/null
start restore
docker exec -i "$pg" pg_restore -U postgres -d dharana_test --exit-on-error < "$work/pg.dump"
uv run alembic check
manifest > "$work/restored"
diff -u "$work/original" "$work/restored"
DHARANA_RESTORE_PROBE=synthetic-only uv run pytest -q tests/integration/test_readiness.py::test_restored_access
echo 'PASS restored episode ownership and hashes, queue entries and graph facts'
if [[ ${1:-} == --suite ]]; then
  uv run pytest -q
  uv run pytest tests/unit tests/integration -q
fi
