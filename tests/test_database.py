import importlib
import sqlite3

import pytest

from db import database


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Point the database module at a throwaway file for every test."""
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.init_db()

    # init_db seeds three demo rows; drop them so each test starts empty.
    with database.get_connection() as connection:
        connection.execute("DELETE FROM tasks")
        connection.execute("DELETE FROM sqlite_sequence WHERE name = 'tasks'")

    yield


# --------------------------------------------------------------------------
# init_db
# --------------------------------------------------------------------------

def test_init_db_creates_tasks_table():
    with database.get_connection() as connection:
        tables = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()

    assert ("tasks",) in tables


def test_init_db_seeds_three_demo_rows_on_empty_table():
    database.init_db()

    rows = database.get_all_tasks()

    assert [row[1] for row in rows] == [
        "Learn SQL",
        "Build a web app",
        "Write documentation",
    ]
    # init.sql seeds everything incomplete, then completes id 1.
    assert [row[3] for row in rows] == [1, 0, 0]


def test_init_db_marks_first_seed_row_completed():
    database.init_db()

    assert database.get_task_by_id(1)[3] == 1


def test_init_db_is_idempotent():
    database.init_db()
    database.init_db()

    assert len(database.get_all_tasks()) == 3


def test_init_db_accepts_custom_schema_path(tmp_path):
    schema = tmp_path / "other.sql"
    schema.write_text("CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT);")
    target = tmp_path / "custom.db"

    original = database.DB_PATH
    database.DB_PATH = target
    try:
        database.init_db(schema_path=schema)

        with database.get_connection() as connection:
            tables = connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
    finally:
        database.DB_PATH = original

    assert ("notes",) in tables


# --------------------------------------------------------------------------
# get_connection
# --------------------------------------------------------------------------

def test_get_connection_commits_on_success():
    with database.get_connection() as connection:
        connection.execute("INSERT INTO tasks (title) VALUES ('committed')")

    assert [row[1] for row in database.get_all_tasks()] == ["committed"]


def test_get_connection_rolls_back_on_exception():
    with pytest.raises(ValueError):
        with database.get_connection() as connection:
            connection.execute("INSERT INTO tasks (title) VALUES ('rolled back')")
            raise ValueError("boom")

    assert database.get_all_tasks() == []


def test_get_connection_closes_the_connection():
    with database.get_connection() as connection:
        pass

    with pytest.raises(sqlite3.ProgrammingError):
        connection.execute("SELECT 1")


# --------------------------------------------------------------------------
# get_all_tasks / get_task_by_id
# --------------------------------------------------------------------------

def test_get_all_tasks_empty():
    assert database.get_all_tasks() == []


def test_get_all_tasks_returns_all_columns_in_id_order():
    database.create_task("second", description="b")
    database.create_task("first", description="a")

    rows = database.get_all_tasks()

    assert [(row[0], row[1], row[2], row[3]) for row in rows] == [
        (1, "second", "b", 0),
        (2, "first", "a", 0),
    ]


def test_get_task_by_id_returns_the_row():
    task_id = database.create_task("Buy milk", description="semi skimmed")

    row = database.get_task_by_id(task_id)

    assert row == (task_id, "Buy milk", "semi skimmed", 0)


def test_get_task_by_id_missing_returns_none():
    assert database.get_task_by_id(99) is None


# --------------------------------------------------------------------------
# create_task
# --------------------------------------------------------------------------

def test_create_task_returns_new_id():
    assert database.create_task("Buy milk") == 1
    assert database.create_task("Write tests") == 2


def test_create_task_defaults_description_and_completed():
    database.create_task("Buy milk")

    assert database.get_task_by_id(1) == (1, "Buy milk", None, 0)


def test_create_task_accepts_completed_flag():
    database.create_task("Done already", completed=1)

    assert database.get_task_by_id(1)[3] == 1


def test_create_task_rejects_null_title():
    with pytest.raises(sqlite3.IntegrityError):
        database.create_task(None)


# --------------------------------------------------------------------------
# import_task
# --------------------------------------------------------------------------

def test_import_task_keeps_the_original_id():
    inserted = database.import_task(
        {"id": 7, "title": "Seven", "description": "from json", "completed": False}
    )

    assert inserted is True
    assert database.get_task_by_id(7) == (7, "Seven", "from json", 0)


def test_import_task_converts_bool_to_int():
    database.import_task({"id": 1, "title": "x", "completed": True})

    assert database.get_task_by_id(1)[3] == 1


def test_import_task_allows_missing_description():
    database.import_task({"id": 1, "title": "x", "completed": False})

    assert database.get_task_by_id(1)[2] is None


def test_import_task_skips_existing_id_without_overwriting():
    database.create_task("Original")

    inserted = database.import_task(
        {"id": 1, "title": "Impostor", "description": None, "completed": True}
    )

    assert inserted is False
    assert database.get_task_by_id(1) == (1, "Original", None, 0)


def test_import_task_next_created_id_follows_imported_id():
    database.import_task({"id": 7, "title": "Seven", "completed": False})

    assert database.create_task("After import") == 8


# --------------------------------------------------------------------------
# update_task
# --------------------------------------------------------------------------

def test_update_task_marks_completed():
    task_id = database.create_task("Buy milk")

    assert database.update_task(task_id, 1) is True
    assert database.get_task_by_id(task_id)[3] == 1


def test_update_task_can_uncomplete():
    task_id = database.create_task("Buy milk", completed=1)

    assert database.update_task(task_id, 0) is True
    assert database.get_task_by_id(task_id)[3] == 0


def test_update_task_missing_id_returns_false():
    assert database.update_task(99, 1) is False


# --------------------------------------------------------------------------
# delete_task / delete_all_tasks
# --------------------------------------------------------------------------

def test_delete_task_removes_only_that_row():
    first = database.create_task("first")
    database.create_task("second")

    assert database.delete_task(first) is True

    assert [row[1] for row in database.get_all_tasks()] == ["second"]


def test_delete_task_missing_id_returns_false():
    assert database.delete_task(99) is False


def test_delete_all_tasks_removes_everything():
    database.create_task("first")
    database.create_task("second")

    assert database.delete_all_tasks() is True
    assert database.get_all_tasks() == []


def test_delete_all_tasks_on_empty_table_returns_false():
    assert database.delete_all_tasks() is False


# --------------------------------------------------------------------------
# DB_PATH resolution
# --------------------------------------------------------------------------

def test_default_db_path_sits_next_to_the_repo_root():
    assert database.DEFAULT_DB_PATH.name == "task_manager.db"
    assert database.DEFAULT_DB_PATH.parent.name == "Task Manager"


def test_db_path_honours_task_db_path_env_var(tmp_path, monkeypatch):
    override = tmp_path / "override.db"
    monkeypatch.setenv("TASK_DB_PATH", str(override))

    try:
        importlib.reload(database)
        assert database.DB_PATH == override
    finally:
        monkeypatch.delenv("TASK_DB_PATH")
        importlib.reload(database)
