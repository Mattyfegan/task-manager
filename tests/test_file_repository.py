import json
from pathlib import Path

from file_repository import export_tasks, read_json, validate_json


TASKS = [
    {"id": 1, "title": "Buy milk", "completed": False},
    {"id": 2, "title": "Write tests", "completed": True},
]


# --------------------------------------------------------------------------
# validate_json
# --------------------------------------------------------------------------

def test_validate_json_valid_list():
    is_valid, result = validate_json(TASKS)
    assert is_valid is True
    assert result == TASKS


def test_validate_json_empty_list():
    is_valid, result = validate_json([])
    assert is_valid is True
    assert result == []


def test_validate_json_single_dict():
    data = {"id": 1, "title": "a", "completed": False}
    is_valid, result = validate_json(data)
    assert is_valid is True
    assert result == [data]


def test_validate_json_invalid_type():
    is_valid, result = validate_json("not a list")
    assert is_valid is False
    assert result == []


def test_validate_json_duplicate_id():
    data = [
        {"id": 1, "title": "a", "completed": False},
        {"id": 1, "title": "b", "completed": False},
    ]
    is_valid, _ = validate_json(data)
    assert is_valid is False


def test_validate_json_title_too_long():
    data = [{"id": 1, "title": "a" * 101, "completed": False}]
    is_valid, _ = validate_json(data)
    assert is_valid is False


def test_validate_json_bool_id_rejected():
    data = [{"id": True, "title": "a", "completed": False}]
    is_valid, _ = validate_json(data)
    assert is_valid is False


def test_validate_json_missing_key_rejected():
    is_valid, _ = validate_json([{"id": 1, "title": "a"}])
    assert is_valid is False


# --------------------------------------------------------------------------
# read_json
# --------------------------------------------------------------------------

def test_read_json_adds_suffix(tmp_path):
    (tmp_path / "tasks").with_suffix(".json").write_text(
        json.dumps(TASKS), encoding="utf-8"
    )

    message, tasks = read_json(tmp_path / "tasks")

    assert "contains 2 valid tasks" in message
    assert tasks == TASKS


def test_read_json_accepts_single_object(tmp_path):
    path = tmp_path / "one.json"
    path.write_text(json.dumps(TASKS[0]), encoding="utf-8")

    message, tasks = read_json(path)

    assert tasks == [TASKS[0]]


def test_read_json_missing_file(tmp_path):
    message, tasks = read_json(tmp_path / "nope")

    assert "could not be found" in message
    assert tasks is None


def test_read_json_invalid_json(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{not json", encoding="utf-8")

    message, tasks = read_json(path)

    assert "not valid JSON" in message
    assert tasks is None


def test_read_json_invalid_data(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(
        json.dumps([{"id": 1, "title": "a" * 101, "completed": False}]),
        encoding="utf-8",
    )

    message, tasks = read_json(path)

    assert "does not include valid data" in message
    assert tasks is None


# --------------------------------------------------------------------------
# export_tasks
# --------------------------------------------------------------------------

def test_export_adds_suffix(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    export_tasks(TASKS, "tasks")
    assert (tmp_path / "tasks.json").exists()


def test_export_writes_valid_json(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    message = export_tasks(TASKS, "tasks_export")

    assert "Exported 2 tasks" in message
    with (tmp_path / "tasks_export.json").open("r", encoding="utf-8") as file:
        assert json.load(file) == TASKS


def test_export_empty_list(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    message = export_tasks([], "tasks_export")

    assert "Exported 0 tasks" in message
    with (tmp_path / "tasks_export.json").open("r", encoding="utf-8") as file:
        assert json.load(file) == []


def test_export_into_missing_directory_reports_error(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    message = export_tasks(TASKS, "nope/tasks_export")

    assert message.startswith("Unable to export")
    assert not Path("nope").exists()


def test_export_then_read_roundtrip(tmp_path):
    export_tasks(TASKS, tmp_path / "roundtrip")
    message, tasks = read_json(tmp_path / "roundtrip")

    assert tasks == TASKS
