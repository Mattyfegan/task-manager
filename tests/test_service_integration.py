"""Service-level integration tests.

Unlike ``test_task_service.py`` (one call, one assertion), these tests follow
whole workflows through ``TaskService`` into the real SQLite layer and the JSON
repository. Nothing is mocked: the only substitution is the database file, which
the fixture points at a throwaway path per test.
"""

import sqlite3

import pytest

from db import database
from file_repository import export_tasks
from task_service import TaskService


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


@pytest.fixture
def service():
    return TaskService()


# --------------------------------------------------------------------------
# Lifecycle through both layers
# --------------------------------------------------------------------------

def test_add_complete_delete_round_trip(service):
    status, _ = service.add_task("Ship the integration tests")
    assert status == "ok"
    row = database.get_task_by_id(1)
    assert row == (1, "Ship the integration tests", None, 0)

    status, _ = service.complete_task(1)
    assert status == "ok"
    assert database.get_task_by_id(1)[3] == 1

    status, _ = service.delete_task(1)
    assert status == "ok"
    assert database.get_task_by_id(1) is None


def test_second_service_instance_works_on_the_same_rows(service):
    service.add_task("Shared row")

    other = TaskService()
    assert [task["title"] for task in other.list_tasks()] == ["Shared row"]

    other.complete_task(1)

    # The first instance reads the other instance's write back from SQLite.
    assert service.find_task(1)["completed"] is True


def test_service_writes_land_in_the_database_file(service):
    service.add_task("On disk")

    # Read the file directly, bypassing the service and the db helpers.
    connection = sqlite3.connect(database.DB_PATH)
    try:
        rows = connection.execute(
            "SELECT id, title, completed FROM tasks"
        ).fetchall()
    finally:
        connection.close()

    assert rows == [(1, "On disk", 0)]


def test_direct_database_write_is_visible_to_the_service(service):
    service.add_task("Set outside the service")

    # Bypass the service, exactly as a manual SQL edit would.
    database.update_task(1, 1)

    assert service.find_task(1) == {
        "id": 1,
        "title": "Set outside the service",
        "completed": True,
    }


# --------------------------------------------------------------------------
# Rejected input must leave the database untouched
# --------------------------------------------------------------------------

def test_invalid_title_leaves_database_and_id_sequence_untouched(service):
    status, _ = service.add_task("   ")
    assert status == "invalid"

    status, _ = service.add_task("a" * 101)
    assert status == "invalid"

    assert database.get_all_tasks() == []

    # The next real task still gets id 1, so no sequence was burned.
    service.add_task("First real task")
    assert [task["id"] for task in service.list_tasks()] == [1]


def test_failed_delete_does_not_disturb_other_rows(service):
    service.add_task("keep me")
    service.add_task("keep me too")

    status, _ = service.delete_task(99)
    assert status == "not_found"

    assert [task["title"] for task in service.list_tasks()] == [
        "keep me",
        "keep me too",
    ]


def test_delete_all_on_an_empty_database_still_reports_ok(service):
    # database.delete_all_tasks() returns False here; the service ignores it
    # and reports success either way.
    status, message = service.delete_task(delete_all=True)

    assert status == "ok"
    assert message == "All tasks have been removed"
    assert database.get_all_tasks() == []


# --------------------------------------------------------------------------
# Id numbering across destructive operations
# --------------------------------------------------------------------------

def test_ids_continue_after_delete_all(service):
    service.add_task("one")
    service.add_task("two")
    service.delete_task(delete_all=True)

    status, _ = service.add_task("three")

    assert status == "ok"
    # AUTOINCREMENT keeps the high-water mark, so the new row is id 3.
    assert service.list_tasks() == [{"id": 3, "title": "three", "completed": False}]


def test_ids_continue_after_deleting_the_highest_id(service):
    service.add_task("one")
    service.add_task("two")
    service.delete_task(2)

    service.add_task("three")

    assert [task["id"] for task in service.list_tasks()] == [1, 3]


# --------------------------------------------------------------------------
# Import merges with existing service state
# --------------------------------------------------------------------------

def test_import_merges_with_existing_rows_and_keeps_originals(service, tmp_path):
    service.add_task("Already here")
    source = tmp_path / "import.json"
    source.write_text(
        '[{"id": 1, "title": "Impostor", "completed": true},'
        ' {"id": 4, "title": "Imported", "completed": false}]',
        encoding="utf-8",
    )

    status, message = service.import_tasks(source)

    assert status == "ok"
    assert "Imported 1 tasks" in message
    assert "1 skipped: id already exists" in message
    assert service.list_tasks() == [
        {"id": 1, "title": "Already here", "completed": False},
        {"id": 4, "title": "Imported", "completed": False},
    ]


def test_complete_an_imported_task_by_id(service, tmp_path):
    source = tmp_path / "import.json"
    source.write_text(
        '[{"id": 9, "title": "Imported done", "completed": true},'
        ' {"id": 10, "title": "Imported open", "completed": false}]',
        encoding="utf-8",
    )
    service.import_tasks(source)

    status, message = service.complete_task(10)

    assert status == "ok"
    assert message == "Task Imported open completed!"
    assert service.find_task(10)["completed"] is True

    # The already-completed imported row still conflicts, not double-writes.
    status, _ = service.complete_task(9)
    assert status == "conflict"


# --------------------------------------------------------------------------
# Export / import round trip (the CLI's menu options 5 and 6)
# --------------------------------------------------------------------------

def test_export_wipe_import_restores_the_same_tasks(service, tmp_path):
    service.add_task("alpha")
    service.add_task("beta")
    service.complete_task(2)

    exported = export_tasks(service.list_tasks(), tmp_path / "backup")
    assert "Exported 2 tasks" in exported
    before = service.list_tasks()

    service.delete_task(delete_all=True)
    assert service.list_tasks() == []

    status, message = service.import_tasks(tmp_path / "backup")

    assert status == "ok"
    assert "Imported 2 tasks" in message
    assert service.list_tasks() == before


def test_added_task_after_round_trip_gets_the_next_id(service, tmp_path):
    service.add_task("alpha")
    service.add_task("beta")
    export_tasks(service.list_tasks(), tmp_path / "backup")
    service.delete_task(delete_all=True)
    service.import_tasks(tmp_path / "backup")

    service.add_task("gamma")

    assert [task["id"] for task in service.list_tasks()] == [1, 2, 3]
