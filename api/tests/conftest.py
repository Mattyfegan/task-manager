"""Shared fixtures for the API test suite.

Two things need care here:

1. ``api/main.py`` imports ``task_service`` and ``db`` from the repository root,
   so both the ``api`` directory and the repository root must be importable.
   ``api/pytest.ini`` sets ``pythonpath = .. .`` for this; the block below is a
   fallback so the suite still runs if it is invoked with a different config.

2. ``api/main.py`` calls ``database.init_db()`` at import time against the real
   ``task_manager.db``. Each test then redirects ``database.DB_PATH`` at a
   throwaway file, so no test ever touches your real task data.
"""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

API_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = API_DIR.parent

for _path in (str(API_DIR), str(REPO_ROOT)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import main  # noqa: E402  (import must follow the sys.path setup above)
from db import database  # noqa: E402


#: The task store the suite expects at the start of every test.
SEED_TASKS = [
    {"id": 1, "title": "Learn FastAPI", "completed": False},
    {"id": 2, "title": "Understand HTTP", "completed": True},
]


@pytest.fixture
def client():
    """A ``TestClient`` bound to the app."""
    return TestClient(main.app)


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Run every test against its own SQLite file, seeded with ``SEED_TASKS``.

    Ids are written explicitly and ``sqlite_sequence`` is reset so id numbering
    is identical on every test, independent of test order.
    """
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.init_db()

    with database.get_connection() as connection:
        connection.execute("DELETE FROM tasks")
        connection.execute("DELETE FROM sqlite_sequence WHERE name = 'tasks'")
        for task in SEED_TASKS:
            connection.execute(
                "INSERT INTO tasks (id, title, description, completed) VALUES (?, ?, ?, ?)",
                (task["id"], task["title"], None, int(task["completed"]))
            )

    yield

    monkeypatch.undo()
