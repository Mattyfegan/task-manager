import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel


REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from db import database
from task_service import TaskService


# Creates the SQLite schema if the database file is new or empty.
database.init_db()
tasks = TaskService()

# Service statuses mapped onto HTTP status codes.
STATUS_CODES = {
    "invalid": 400,
    "not_found": 404,
    "conflict": 409,
}


class TaskCreate(BaseModel):
    # Title rules (blank, >100 chars) live in TaskService so the API and the
    # CLI enforce exactly the same ones.
    title: str

app = FastAPI()

@app.get("/health")
def health_check():
    return {"status" : "healthy"}

@app.get("/tasks")
def get_tasks():
    return tasks.list_tasks()

@app.get("/tasks/export")
def export_tasks_endpoint():
    # Declared before /tasks/{task_id} so the literal path wins.
    return JSONResponse(
        content = tasks.list_tasks(),
        headers = {"Content-Disposition": 'attachment; filename="tasks_export.json"'}
    )

@app.get("/tasks/{task_id}")
def get_task(task_id: int):
    task = tasks.find_task(task_id)

    if task is None:
        raise HTTPException(
            status_code = 404,
            detail = "Task not found"
        )

    return task

@app.post("/tasks", status_code=201)
def add_task(task : TaskCreate):
    status, result = tasks.add_task(task.title)

    if status != "ok":
        raise HTTPException(
            status_code = STATUS_CODES[status],
            detail = result
        )

    return {"message": result}

@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    status, result = tasks.delete_task(task_id)

    if status != "ok":
        raise HTTPException(
            status_code = STATUS_CODES[status],
            detail = result
        )

    return {"message" : result}

@app.delete("/tasks")
def delete_all_tasks():
    return {"message" : tasks.delete_task(delete_all=True)[1]}


@app.patch("/tasks/{task_id}")
def complete_task(task_id: int):
    status, result = tasks.complete_task(task_id)

    if status != "ok":
        raise HTTPException(
            status_code = STATUS_CODES[status],
            detail = result
        )

    return {"message": result}
