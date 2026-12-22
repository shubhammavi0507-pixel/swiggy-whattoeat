#!/bin/sh
# Run a built demo image privately, with a simulated HTTPS origin.
set -eu
container=$(docker run -d --rm --memory=512m -p 127.0.0.1::3000 "${1:-wte-demo}")
trap 'docker stop "$container" >/dev/null' EXIT
port=$(docker port "$container" 3000/tcp)
port=${port##*:}
url=http://127.0.0.1:$port
attempt=0
until curl -fs "$url/api/health" >/dev/null; do
  attempt=$((attempt+1))
  if [ "$attempt" -ge 45 ]; then docker logs "$container"; exit 1; fi
  sleep 1
done
status() {
  curl -sS -o /dev/null -w '%{http_code}' -H "Host: demo.example" \
    -H "Origin: $1" -H 'X-WTE: 1' -H 'Content-Type: application/json' \
    -d '{}' "$url/api/account?action=$2"
}
test "$(status https://demo.example demo)" = 200
test "$(status https://other.example demo)" = 403
test "$(status https://demo.example register)" = 403
test "$(status https://demo.example login)" = 403
curl -fsS "$url/api/catalogue" >/dev/null
curl -fsS "$url/menu.png" >/dev/null
echo 'Health, guest access, origin checks, catalogue and image passed'
