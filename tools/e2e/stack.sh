#!/bin/bash
# Throwaway server and database for client tests: stack.sh up|down. Never touches the real deployment.
# The containers delete themselves when stopped.
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/../.." || exit 1
docker stop -t 3 tr-e2e-server tr-e2e-db >/dev/null 2>&1
[ "$1" = up ] || exit 0
docker build -q -t mmorpg-server:e2e -f server/Dockerfile . >/dev/null || exit 1
docker network inspect tr-e2e >/dev/null 2>&1 || docker network create tr-e2e >/dev/null
docker run -d --rm --name tr-e2e-db --network tr-e2e -e POSTGRES_PASSWORD=test postgres:16 >/dev/null
docker run -d --rm --name tr-e2e-server --network tr-e2e -e DATABASE_URL=postgres://postgres:test@tr-e2e-db:5432/postgres mmorpg-server:e2e >/dev/null
for _ in $(seq 40); do
  docker logs tr-e2e-server 2>&1 | grep -q "server ready" && exit 0
  sleep .5
done
docker logs tr-e2e-server
exit 1
