#!/bin/bash
# gofmt, vet and every server test with the race detector, against a throwaway PostgreSQL.
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/../.." || exit 1
root=$(pwd -W 2>/dev/null || pwd)
docker network inspect tr-e2e >/dev/null 2>&1 || docker network create tr-e2e >/dev/null
docker run -d --rm --name tr-test-db --network tr-e2e -e POSTGRES_PASSWORD=test postgres:16 >/dev/null || exit 1
go() { docker run --rm --network tr-e2e -v "$root:/work" -v mmorpg-go:/go -e GOCACHE=/go/cache -e TEST_DATABASE_URL=postgres://postgres:test@tr-test-db:5432/postgres -w /work/server golang:1.27-bookworm sh -c "$1"; }
go 'test -z "$(gofmt -l .)" || { gofmt -l .; exit 1; }; go vet ./... && go test -race -count=1 ./...'
code=$?
docker stop -t 2 tr-test-db >/dev/null
exit $code
