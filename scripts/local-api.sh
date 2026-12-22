#!/bin/sh
set -eu
reader=$(sed -n 's/^WTE_READER_PASSWORD=//p' .env.db)
export CATALOGUE_PROVIDER=postgres
export DATABASE_URL="postgresql://wte_reader:$reader@127.0.0.1:55432/whattoeat"
groups=$(sed -n 's/^WTE_GROUP_PASSWORD=//p' .env.db)
if [ -n "$groups" ]; then
  export GROUP_DATABASE_URL="postgresql://wte_groups:$groups@127.0.0.1:55432/whattoeat"
fi
exec pnpm api
