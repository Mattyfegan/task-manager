import json
from pathlib import Path


def validate_json(data):
    """Check that a decoded JSON payload looks like a list of task dicts."""
    schema = {
        "id": int,
        "title": str,
        "completed": bool,
    }

    if isinstance(data, dict):
        data = [data]

    if not isinstance(data, list):
        return False, []

    if len(data) == 0:
        return True, []

    existing_ids = set()

    for task in data:
        if not isinstance(task, dict):
            return False, []

        is_valid = all(
            key in task and isinstance(task[key], expected_type)
            for key, expected_type in schema.items()
        )

        if is_valid:
            if type(task["id"]) is not int or task["id"] <= 0:
                is_valid = False

        if not is_valid:
            return False, []

        if task["id"] in existing_ids:
            return False, []

        if len(task["title"]) > 100:
            return False, []

        existing_ids.add(task["id"])

    return True, data


def _json_path(filename):
    return Path(filename).with_suffix(".json")


def read_json(filename):
    """Read task data from a JSON file.

    Returns ``(message, tasks)``. ``tasks`` is ``None`` whenever the file is
    missing, is not valid JSON, or does not contain valid task data, so callers
    can check a single condition. Reading does not touch the database - pass the
    result to ``TaskService.import_tasks`` (or write your own import) to persist
    it.
    """
    path = _json_path(filename)

    if not path.exists():
        return f"A file called {path} could not be found", None

    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as e:
        return f"{path} is not valid JSON: {e}", None
    except OSError as e:
        return f"Unable to read file: {e}", None

    is_valid, tasks = validate_json(data)
    if not is_valid:
        return f"{path} does not include valid data", None

    return f"{path} contains {len(tasks)} valid tasks", tasks


def export_tasks(tasks, filename="tasks_export.json"):
    """Write the given tasks to a JSON file.

    SQLite is the source of truth; this is a one-way export for sharing or
    backup.
    """
    path = _json_path(filename)

    try:
        with path.open("w", encoding="utf-8") as file:
            json.dump(tasks, file, indent=4)
    except OSError as e:
        return f"Unable to export to {path}: {e}"

    return f"Exported {len(tasks)} tasks to {path}"
