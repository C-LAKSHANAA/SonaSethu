#!/bin/sh
# One-command local start (macOS / Linux). From the repo root:
#   sh infra/up.sh            ledger, agents, web, postgres with demo data
#   sh infra/up.sh --fixtures web on C's built-in demo data (full demo, J-1042, no backend needed)
#   sh infra/up.sh --mock     web against the Prism mock of contracts/openapi.yaml
#   sh infra/up.sh --fresh    wipe the database first (reload schema and demo data)
#   sh infra/up.sh --down     stop everything
set -eu
cd "$(dirname "$0")/.."
COMPOSE="docker compose -f infra/docker-compose.yml --env-file infra/.env"
MOCK=0; FRESH=0; FIXTURES=0
for a in "$@"; do
  case "$a" in
    --mock) MOCK=1 ;;
    --fixtures) FIXTURES=1 ;;
    --fresh) FRESH=1 ;;
    --down) [ -f infra/.env ] && $COMPOSE --profile mock down; exit 0 ;;
    *) echo "unknown option $a"; exit 2 ;;
  esac
done
command -v docker >/dev/null || { echo "Docker is not installed or not running."; exit 1; }

secret() { od -An -tx1 -N24 /dev/urandom | tr -d ' \n'; }
if [ ! -f infra/.env ]; then
  sed -e "s/^DB_PASSWORD=$/DB_PASSWORD=$(secret)/" -e "s/^JWT_SECRET=$/JWT_SECRET=$(secret)/" \
      -e "s/^AGENT_TOKEN=$/AGENT_TOKEN=$(secret)/" -e "s/^CREDENTIAL_SECRET=$/CREDENTIAL_SECRET=$(secret)/" \
      infra/.env.example > infra/.env
  echo "Made infra/.env with new local secrets (never commit it)."
fi

[ "$FRESH" = 1 ] && $COMPOSE --profile mock down -v
if [ "$MOCK" = 1 ]; then
  $COMPOSE --env-file infra/env/mock.env --profile mock up -d --build
elif [ "$FIXTURES" = 1 ]; then
  $COMPOSE --env-file infra/env/fixtures.env up -d --build
else
  $COMPOSE up -d --build
fi

printf "Waiting for the services"
for i in $(seq 1 60); do
  if curl -fs http://localhost:8000/health >/dev/null 2>&1 && curl -fs http://localhost:3000/login >/dev/null 2>&1; then
    echo; echo "SonaSetu is up:"
    if [ "$FIXTURES" = 1 ]; then echo "  web     http://localhost:3000   (C's demo data: log in as +919000000001, Ravi Jewellers)"
    elif [ "$MOCK" = 1 ]; then echo "  web     http://localhost:3000   (answers come from the mock)"
    else echo "  web     http://localhost:3000   (live ledger: screens work as A's endpoints land)"; fi
    echo "  ledger  http://localhost:8000/docs"
    echo "  agents  http://localhost:8100/status"
    [ "$MOCK" = 1 ] && echo "  mock    http://localhost:4010"
    $COMPOSE logs postgres 2>/dev/null | grep -q "SonaSetu WARNING" && \
      echo "NOTE: contracts/schema.sql loaded with errors; see docs/contract-requests/D-004.md"
    exit 0
  fi
  printf "."; sleep 5
done
echo; echo "Not up after 5 minutes. See: $COMPOSE logs"; exit 1
