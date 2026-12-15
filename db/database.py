import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parent / "init.sql"
DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "task_manager.db"

# TASK_DB_PATH lets tests (and later, a container volume) point at another file.
DB_PATH = Path(os.environ.get("TASK_DB_PATH") or DEFAULT_DB_PATH)


@contextmanager
def get_connection():
    connection = sqlite3.connect(DB_PATH)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db(schema_path=SCHEMA_PATH):
    """Create the schema if it is missing. Safe to call on every startup."""
    sql_script = Path(schema_path).read_text(encoding="utf-8")
    with get_connection() as connection:
        connection.executescript(sql_script)


def get_all_tasks():
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT id, title, description, completed FROM tasks ORDER BY id"
        )
        return cursor.fetchall()


def get_task_by_id(task_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT id, title, description, completed FROM tasks WHERE id = ?",
            (task_id,)
        )
        return cursor.fetchone()


def create_task(title, description=None, completed=0):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO tasks (title, description, completed) VALUES (?, ?, ?)",
            (title, description, completed)
        )
        return cursor.lastrowid


def import_task(task):
    """Insert a task dict while keeping its original id.

    Returns ``False`` when that id is already taken, so an import never
    overwrites an existing task. Callers decide what to do about the skip.
    """
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "INSERT OR IGNORE INTO tasks (id, title, description, completed) "
            "VALUES (?, ?, ?, ?)",
            (
                task["id"],
                task["title"],
                task.get("description"),
                int(task["completed"]),
            )
        )
        return cursor.rowcount > 0


def update_task(task_id, completed):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE tasks SET completed = ? WHERE id = ?",
            (completed, task_id)
        )
        return cursor.rowcount > 0


def delete_task(task_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "DELETE FROM tasks WHERE id = ?",
            (task_id,)
        )
        return cursor.rowcount > 0


def delete_all_tasks():
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM tasks")
        return cursor.rowcount > 0
