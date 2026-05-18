#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
# shellcheck source=/dev/null
source .venv/bin/activate

pip install -q -r requirements.txt
pip install -q -e .

if [[ "${USE_POSTGRES:-true}" == "true" ]]; then
  echo "Starting Postgres (docker compose)…"
  docker compose up -d postgres
  echo "Waiting for Postgres…"
  for i in $(seq 1 30); do
    if docker compose exec -T postgres pg_isready -U vcal -d virtual_card_auto_lock >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done
fi

echo ""
echo "  Admin UI:  http://127.0.0.1:8000/admin/"
echo "  API docs:  http://127.0.0.1:8000/docs"
echo ""

exec uvicorn virtual_card_auto_lock.main:app --host 127.0.0.1 --port 8000 --reload
