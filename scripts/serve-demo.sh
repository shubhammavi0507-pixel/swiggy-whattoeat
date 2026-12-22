#!/bin/bash
set -eu
umask 077
export API_BASE_URL=http://127.0.0.1:8100
export CATALOGUE_PROVIDER=fixture INTENT_PROVIDER=local
unset GEMINI_API_KEY SUPABASE_URL SUPABASE_ANON_KEY SUPABASE_PUBLISHABLE_KEY GROUP_DATABASE_URL
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8100 --no-access-log &
api=$!
HOSTNAME=0.0.0.0 node apps/web/server.js &
web=$!
trap 'kill "$api" "$web" 2>/dev/null || true; wait' EXIT
trap 'exit 0' TERM INT
wait -n "$api" "$web"
exit 1
