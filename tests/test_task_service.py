import pytest

from db import database
from task_service import TaskService


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Point the database module at a throwaway file for every test."""
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.init_db()

    # init_db seeds three demo rows; drop them and restart id numbering at 1.
    with database.get_connection() as connection:
        connection.execute("DELETE FROM tasks")
        connection.execute("DELETE FROM sqlite_sequence WHERE name = 'tasks'")

    yield


@pytest.fixture
def service():
    return TaskService()


def test_add_task_basic(service):
    status, message = service.add_task("Buy milk")
    assert status == "ok"
    assert message == "Task Buy milk added"
    assert service.list_tasks() == [{"id": 1, "title": "Buy milk", "completed": False}]


def test_add_task_strips_title(service):
    service.add_task("  Buy milk  ")
    assert service.list_tasks()[0]["title"] == "Buy milk"


def test_add_task_empty_title(service):
    status, message = service.add_task("   ")
    assert status == "invalid"
    assert message == "Invalid title!"
    assert service.list_tasks() == []


def test_add_task_too_long(service):
    status, message = service.add_task("a" * 101)
    assert status == "invalid"
    assert message == "Title is too long!"
    assert service.list_tasks() == []


def test_add_task_id_continues_after_existing_rows(service):
    with database.get_connection() as connection:
        connection.execute(
            "INSERT INTO tasks (id, title, description, completed) VALUES (?, ?, ?, ?)",
            (5, "x", None, 0)
        )

    status, _ = service.add_task("y")
    assert status == "ok"
    assert service.list_tasks()[-1]["id"] == 6


def test_add_task_persists_across_service_instances():
    TaskService().add_task("Survives a restart")

    # A fresh service reads from the database, not from memory.
    assert TaskService().list_tasks() == [
        {"id": 1, "title": "Survives a restart", "completed": False}
    ]


def test_find_task(service):
    service.add_task("x")
    assert service.find_task(1) == {"id": 1, "title": "x", "completed": False}
    assert service.find_task(99) is None


def test_find_task_returns_bool_completed_from_db(service):
    service.add_task("x")
    service.complete_task(1)
    assert service.find_task(1)["completed"] is True


def test_list_tasks_orders_by_id(service):
    service.add_task("first")
    service.add_task("second")
    assert [task["title"] for task in service.list_tasks()] == ["first", "second"]


def test_delete_task_by_id(service):
    service.add_task("x")
    status, message = service.delete_task(1)
    assert status == "ok"
    assert message == "task_id: 1 has been removed"
    assert service.list_tasks() == []


def test_delete_task_not_found(service):
    service.add_task("x")
    status, message = service.delete_task(2)
    assert status == "not_found"
    assert message == "Task not found"
    assert len(service.list_tasks()) == 1


def test_delete_all_tasks(service):
    service.add_task("x")
    status, message = service.delete_task(delete_all=True)
    assert status == "ok"
    assert message == "All tasks have been removed"
    assert service.list_tasks() == []


def test_complete_task(service):
    service.add_task("x")
    status, message = service.complete_task(1)
    assert status == "ok"
    assert message == "Task x completed!"
    assert service.list_tasks()[0]["completed"] is True


def test_complete_already_completed(service):
    service.add_task("x")
    service.complete_task(1)
    status, message = service.complete_task(1)
    assert status == "conflict"
    assert message == "Task 1 is already completed"


def test_complete_not_found(service):
    status, message = service.complete_task(1)
    assert status == "not_found"
    assert message == "Task id 1 not found"


def _write_json(path, tasks):
    import json
    path.write_text(json.dumps(tasks), encoding="utf-8")
    return path


def test_import_tasks_writes_to_database(service, tmp_path):
    source = _write_json(tmp_path / "import.json", [
        {"id": 1, "title": "Imported one", "completed": False},
        {"id": 2, "title": "Imported two", "completed": True},
    ])

    status, message = service.import_tasks(source)

    assert status == "ok"
    assert message == "Imported 2 tasks from " + str(source)
    assert service.list_tasks() == [
        {"id": 1, "title": "Imported one", "completed": False},
        {"id": 2, "title": "Imported two", "completed": True},
    ]


def test_import_tasks_skips_existing_ids(service, tmp_path):
    service.add_task("Already here")
    source = _write_json(tmp_path / "import.json", [
        {"id": 1, "title": "Already here", "completed": False},
        {"id": 2, "title": "New one", "completed": False},
    ])

    status, message = service.import_tasks(source)

    assert status == "ok"
    assert "Imported 1 tasks" in message
    assert "1 skipped: id already exists" in message
    assert [task["title"] for task in service.list_tasks()] == [
        "Already here",
        "New one",
    ]


def test_import_tasks_rejects_invalid_file(service, tmp_path):
    source = _write_json(tmp_path / "import.json", [
        {"id": 1, "title": "a" * 101, "completed": False},
    ])

    status, message = service.import_tasks(source)

    assert status == "invalid"
    assert "does not include valid data" in message
    assert service.list_tasks() == []


def test_import_tasks_missing_file(service, tmp_path):
    status, message = service.import_tasks(tmp_path / "nope")

    assert status == "invalid"
    assert "could not be found" in message


def test_import_then_add_uses_next_id(service, tmp_path):
    source = _write_json(tmp_path / "import.json", [
        {"id": 7, "title": "Seven", "completed": False},
    ])

    service.import_tasks(source)
    service.add_task("After import")

    assert [task["id"] for task in service.list_tasks()] == [7, 8]

