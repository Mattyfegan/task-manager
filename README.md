# Task Manager

A small command-line task manager built in Python for learning backend fundamentals. 

## Project layout

```
task_manager.py      # CLI entry point
task_service.py      # Task business rules (TaskService)
file_repository.py   # Optional JSON export
tests/               # pytest test suite (CLI + service layer)
api/                 # HTTP API layer (FastAPI)
api/tests/           # pytest test suite (API layer)
db/                  # Database layer (SQLite): schema, connection, queries
```

Tasks live in `task_manager.db` (SQLite, ignored by git). `db/init.sql` holds the
schema and creates the file on first use.

## Setup

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
pip install -r requirements-dev.txt
```

## Run

```bash
python task_manager.py
```

Tasks are stored in `task_manager.db`. Menu option 5 exports them to
`tasks_export.json`, and option 6 imports a JSON file back into the database
(tasks whose id already exists are skipped, never overwritten).

### Run the API

```bash
pip install -r api/requirements.txt

# from inside api/
cd api
uvicorn main:app --reload

# or from the repository root
uvicorn api.main:app --reload
```

The API is then available at <http://127.0.0.1:8000>, with interactive docs at
`/docs`.

## Run with Docker (Not yet implemented)

```bash
cp .env.example .env        # optional; defaults work without it
docker compose up -d
docker compose down         # the bind mount keeps task_manager.db on the host
```

API on <http://127.0.0.1:8000>. The app keeps its data in SQLite, and the bind
mount puts `task_manager.db` on your host so it survives container restarts.
There is no Postgres service — the `db/` package is SQLite.

## Tests

```bash
# CLI / service layer
pytest

# API layer
cd api
pytest
```

The API suite uses `fastapi.testclient.TestClient`, so no server needs to be
running. Each test runs against its own temporary SQLite file, so your real
`task_manager.db` is never touched.

## Roadmap

- Add pytest coverage for helpers
- Add a proper HTTP API
- Swap SQLite for PostgreSQL when concurrency needs it
