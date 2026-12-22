#!/bin/sh
# Local development only. Use a dedicated Compose volume and random hex secrets.
set -eu
if [ ! -f .env.db ]; then
  umask 077
  admin=$(openssl rand -hex 24)
  reader=$(openssl rand -hex 24)
  groups=$(openssl rand -hex 24)
  (set -C; printf 'POSTGRES_PASSWORD=%s\nWTE_READER_PASSWORD=%s\nWTE_GROUP_PASSWORD=%s\n' "$admin" "$reader" "$groups" > .env.db)
fi
# Read known keys without evaluating local files as shell scripts.
POSTGRES_PASSWORD=$(sed -n 's/^POSTGRES_PASSWORD=//p' .env.db)
reader=$(sed -n 's/^WTE_READER_PASSWORD=//p' .env.db)
case "$reader" in ''|*[!a-f0-9]*) echo "Invalid local reader secret" >&2; exit 1;; esac
export POSTGRES_PASSWORD
docker compose up -d --wait db
run_sql() {
  docker compose exec -T db psql -X -v ON_ERROR_STOP=1 -U postgres -d whattoeat "$@"
}
if [ "$(run_sql -Atc "select to_regnamespace('wte') is null")" = t ]; then
  # Older local configurations predate the group service. Only provision a
  # missing credential when initializing an empty schema.
  if ! grep -q '^WTE_GROUP_PASSWORD=' .env.db; then
    groups=$(openssl rand -hex 24)
    chmod 600 .env.db
    if [ -n "$(tail -c 1 .env.db)" ]; then printf '\n' >> .env.db; fi
    printf 'WTE_GROUP_PASSWORD=%s\n' "$groups" >> .env.db
  fi
  groups=$(sed -n 's/^WTE_GROUP_PASSWORD=//p' .env.db)
  case "$groups" in ''|*[!a-f0-9]*) echo "Missing group secret in .env.db" >&2; exit 1;; esac
  cat supabase/migrations/*.sql | run_sql -1 -f -
  printf '%s\n%s\n' "$groups" "$groups" | run_sql -c '\password wte_groups'
  printf '%s\n%s\n' "$reader" "$reader" | run_sql -c '\password wte_reader'
fi
run_sql -c 'select 1 from wte.orders limit 0' >/dev/null
MIGRATION_DATABASE_URL="postgresql://postgres:$POSTGRES_PASSWORD@127.0.0.1:55432/whattoeat" \
  uv run --directory apps/api python -m app.catalogue.store
