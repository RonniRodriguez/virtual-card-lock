# Virtual Card Auto Lock

Policy-driven auto-lock for virtual card programs — expiration, lost/stolen, and overdraft. Includes **PostgreSQL persistence** and a **web admin UI**.

**Repository:** https://github.com/RonniRodriguez/virtual-card-auto-lock

## Features

| Trigger | Behavior |
|--------|----------|
| **Expiration** | Locks cards past `expiration_date` (+ optional grace days) |
| **Lost / stolen** | Locks when reported via API or admin UI |
| **Overdraft** | Locks when balance drops below threshold |

- **Self-serve onboarding** — configure policies per program via API or admin
- **PostgreSQL** — durable storage (Docker Compose for local dev)
- **Admin UI** — http://127.0.0.1:8000/admin/
- **Audit trail** — `LockEvent` records for every lock

## Quick start

```bash
cd "Virtual Card Auto Lock"
./scripts/run_server.sh
```

This will:
1. Create a venv and install dependencies
2. Start Postgres via Docker
3. Run the API on http://127.0.0.1:8000

Open **http://127.0.0.1:8000/admin/** for the admin console, or **/docs** for Swagger.

### Manual setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && pip install -e .
cp .env.example .env

docker compose up -d postgres
uvicorn virtual_card_auto_lock.main:app --reload
```

### Run without Postgres (in-memory, for tests)

```bash
USE_POSTGRES=false uvicorn virtual_card_auto_lock.main:app --reload
```

### Tests & demo

```bash
pytest -q
python scripts/demo.py   # uses in-memory store
```

## Architecture

```
Browser (/admin) ──▶ FastAPI ──▶ Services ──▶ Policy Engine
                              └──▶ PostgresStore ──▶ PostgreSQL
```

## Project layout

```
src/virtual_card_auto_lock/
  policies/          # Expiration, lost/stolen, overdraft rules
  stores/            # Postgres + in-memory implementations
  db/                # SQLAlchemy models and session
  static/admin/      # Admin UI (HTML/CSS/JS)
docker-compose.yml   # Local Postgres
```

## Environment

| Variable | Default |
|----------|---------|
| `DATABASE_URL` | `postgresql+psycopg://vcal:vcal@localhost:5432/virtual_card_auto_lock` |
| `USE_POSTGRES` | `true` |
