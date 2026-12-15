from db import database
from file_repository import read_json


class TaskService:
    """Task business rules. Persistence lives in db/database.py.

    Every method returns a ``(status, payload)`` pair. ``status`` is one of
    ``"ok"``, ``"invalid"``, ``"not_found"`` or ``"conflict"``; ``payload`` is
    either a message or, for reads, the task itself. Keeping status separate
    from the message lets the API pick an HTTP code without guessing.
    """

    @staticmethod
    def _to_task(row):
        task_id, title, _description, completed = row
        return {"id": task_id, "title": title, "completed": bool(completed)}

    # Returns every task, ordered by id
    def list_tasks(self):
        return [self._to_task(row) for row in database.get_all_tasks()]

    # Function which returns a task with task_id from the database
    def find_task(self, task_id):
        row = database.get_task_by_id(task_id)
        if row is None:
            return None
        return self._to_task(row)

    # Function to add a task
    def add_task(self, task_title):
        if task_title.strip() == "":
            return "invalid", "Invalid title!"

        title = task_title.strip()
        if len(title) > 100:
            return "invalid", "Title is too long!"

        database.create_task(title)
        return "ok", f'Task {title} added'

    # Function to delete tasks, handles by id or all
    def delete_task(self, task_id=None, delete_all=False):
        if delete_all:
            database.delete_all_tasks()
            return "ok", "All tasks have been removed"

        if not database.delete_task(task_id):
            return "not_found", "Task not found"

        return "ok", f'task_id: {task_id} has been removed'

    # Marks a task with task_id as completed
    def complete_task(self, task_id):
        task = self.find_task(task_id)

        if task is None:
            return "not_found", f'Task id {task_id} not found'

        if task["completed"]:
            return "conflict", f'Task {task_id} is already completed'

        database.update_task(task_id, 1)
        return "ok", f'Task {task["title"]} completed!'

    # Loads a JSON file and writes its tasks into the database
    def import_tasks(self, filename):
        message, tasks = read_json(filename)

        if tasks is None:
            return "invalid", message

        imported = 0
        skipped = 0

        for task in tasks:
            if database.import_task(task):
                imported += 1
            else:
                skipped += 1

        summary = f"Imported {imported} tasks from {filename}"
        if skipped:
            summary += f" ({skipped} skipped: id already exists)"

        return "ok", summary
