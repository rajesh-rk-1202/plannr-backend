"""
Endpoint tests for app/routers/task.py

Covered endpoints (all require Bearer token)
---------------------------------------------
POST   /tasks/                          — create task
GET    /tasks/                          — list all tasks
GET    /tasks/user-story/{story_id}     — list tasks for a user story
GET    /tasks/{id}                      — get single task (found / not found)
PUT    /tasks/{id}                      — update task (found / not found)
DELETE /tasks/{id}                      — delete task (found / not found)

Every endpoint also tested for 401.

DB-call counts
--------------
POST   /tasks/ : db.add/commit/refresh — no execute needed
                 refresh side_effect sets task_no + created_at
GET    /tasks/ : [list-result]
GET    .../user-story/{} : [list-result]
GET    /tasks/{id}: [scalar-result]
PUT    /tasks/{id}: [load, reload]
DELETE /tasks/{id}: [load]
"""
from __future__ import annotations

import pytest

from tests.helpers import (
    STORY_ID,
    TASK_ID,
    make_task,
    scalar_result,
    list_result,
)


# ─── POST /tasks/ ────────────────────────────────────────────────────────────

async def test_create_task_success(auth_client, mock_db):
    """
    The route creates a Task ORM object (Identity-generated task_no),
    then refreshes it.  Our mock refresh sets task_no + created_at.
    """
    res = await auth_client.post("/tasks/", json={
        "user_story_id": str(STORY_ID),
        "title": "Write unit tests",
        "status": "new",
    })

    assert res.status_code == 200
    body = res.json()
    assert body["title"] == "Write unit tests"
    assert body["task_no"] == 10000001
    assert "id" in body
    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited()


async def test_create_task_with_all_optional_fields(auth_client, mock_db):
    res = await auth_client.post("/tasks/", json={
        "user_story_id": str(STORY_ID),
        "title": "Full task",
        "description": "Detailed description",
        "status": "active",
        "estimated_hours": 8,
        "start_date": "2024-01-01",
        "end_date": "2024-01-03",
    })

    assert res.status_code == 200
    body = res.json()
    assert body["description"] == "Detailed description"
    assert body["estimated_hours"] == 8
    assert body["start_date"] == "2024-01-01"
    assert body["end_date"] == "2024-01-03"


async def test_create_task_missing_user_story_id_returns_422(auth_client, mock_db):
    res = await auth_client.post("/tasks/", json={
        "title": "No story",
        "status": "new",
    })
    assert res.status_code == 422


async def test_create_task_missing_title_returns_422(auth_client, mock_db):
    res = await auth_client.post("/tasks/", json={
        "user_story_id": str(STORY_ID),
        "status": "new",
    })
    assert res.status_code == 422


async def test_create_task_missing_status_returns_422(auth_client, mock_db):
    res = await auth_client.post("/tasks/", json={
        "user_story_id": str(STORY_ID),
        "title": "No status",
    })
    assert res.status_code == 422


async def test_create_task_no_auth_returns_401(client, mock_db):
    res = await client.post("/tasks/", json={
        "user_story_id": str(STORY_ID),
        "title": "Task",
        "status": "new",
    })
    assert res.status_code == 401


# ─── GET /tasks/ ─────────────────────────────────────────────────────────────

async def test_list_tasks_empty(auth_client, mock_db):
    mock_db.execute.return_value = list_result([])
    res = await auth_client.get("/tasks/")
    assert res.status_code == 200
    assert res.json() == []


async def test_list_tasks_returns_tasks(auth_client, mock_db):
    task = make_task()
    mock_db.execute.return_value = list_result([task])
    res = await auth_client.get("/tasks/")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 1
    assert data[0]["title"] == task.title


async def test_list_tasks_no_auth_returns_401(client, mock_db):
    res = await client.get("/tasks/")
    assert res.status_code == 401


# ─── GET /tasks/user-story/{user_story_id} ───────────────────────────────────

async def test_get_tasks_by_user_story_returns_list(auth_client, mock_db):
    tasks = [make_task(), make_task(title="Task 2", task_no=10000002)]
    mock_db.execute.return_value = list_result(tasks)
    res = await auth_client.get(f"/tasks/user-story/{STORY_ID}")
    assert res.status_code == 200
    assert len(res.json()) == 2


async def test_get_tasks_by_user_story_empty(auth_client, mock_db):
    mock_db.execute.return_value = list_result([])
    res = await auth_client.get(f"/tasks/user-story/{STORY_ID}")
    assert res.status_code == 200
    assert res.json() == []


async def test_get_tasks_by_user_story_no_auth_returns_401(client, mock_db):
    res = await client.get(f"/tasks/user-story/{STORY_ID}")
    assert res.status_code == 401


# ─── GET /tasks/{task_id} ────────────────────────────────────────────────────

async def test_get_task_found(auth_client, mock_db):
    task = make_task()
    mock_db.execute.return_value = scalar_result(task)
    res = await auth_client.get(f"/tasks/{TASK_ID}")
    assert res.status_code == 200
    assert res.json()["title"] == task.title


async def test_get_task_not_found_returns_404(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(None)
    res = await auth_client.get(f"/tasks/{TASK_ID}")
    assert res.status_code == 404
    assert res.json()["detail"] == "Task not found"


async def test_get_task_no_auth_returns_401(client, mock_db):
    res = await client.get(f"/tasks/{TASK_ID}")
    assert res.status_code == 401


# ─── PUT /tasks/{task_id} ────────────────────────────────────────────────────

async def test_update_task_success(auth_client, mock_db):
    original = make_task()
    updated = make_task(title="Updated task", status="active")
    mock_db.execute.side_effect = [
        scalar_result(original),  # load task
        scalar_result(updated),   # after db.refresh (refresh updates the object in-place)
    ]

    res = await auth_client.put(f"/tasks/{TASK_ID}", json={
        "user_story_id": str(STORY_ID),
        "title": "Updated task",
        "status": "active",
    })

    assert res.status_code == 200


async def test_update_task_not_found_returns_404(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(None)

    res = await auth_client.put(f"/tasks/{TASK_ID}", json={
        "user_story_id": str(STORY_ID),
        "title": "Whatever",
        "status": "new",
    })

    assert res.status_code == 404
    assert res.json()["detail"] == "Task not found"


async def test_update_task_no_auth_returns_401(client, mock_db):
    res = await client.put(f"/tasks/{TASK_ID}", json={
        "user_story_id": str(STORY_ID),
        "title": "X",
        "status": "new",
    })
    assert res.status_code == 401


# ─── DELETE /tasks/{task_id} ─────────────────────────────────────────────────

async def test_delete_task_success(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(make_task())

    res = await auth_client.delete(f"/tasks/{TASK_ID}")

    assert res.status_code == 200
    assert res.json()["message"] == "Task deleted successfully"
    mock_db.delete.assert_awaited_once()
    mock_db.commit.assert_awaited()


async def test_delete_task_not_found_returns_404(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(None)

    res = await auth_client.delete(f"/tasks/{TASK_ID}")

    assert res.status_code == 404
    assert res.json()["detail"] == "Task not found"


async def test_delete_task_no_auth_returns_401(client, mock_db):
    res = await client.delete(f"/tasks/{TASK_ID}")
    assert res.status_code == 401
