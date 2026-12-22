#!/bin/sh
# Run in a separate, disposable cluster. Never attach the development volume.
set -eu
export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
container=$(docker run --rm -d -e POSTGRES_PASSWORD -p 127.0.0.1::5432 postgres:17-alpine)
trap 'docker stop "$container" >/dev/null' EXIT
port=$(docker port "$container" 5432/tcp | cut -d: -f2)
attempt=0
until docker exec "$container" pg_isready -h 127.0.0.1 -U postgres >/dev/null; do
  attempt=$((attempt+1))
  if [ "$attempt" -ge 45 ]; then exit 1; fi
  sleep 1
done
export TEST_DATABASE_URL="postgresql://postgres:${POSTGRES_PASSWORD}@127.0.0.1:${port}/postgres"
uv run --project apps/api pytest -q apps/api/tests/test_postgres.py
