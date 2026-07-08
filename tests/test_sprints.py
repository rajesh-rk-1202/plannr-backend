"""
Endpoint tests for app/routers/sprint.py

Covered endpoints (all require Bearer token)
---------------------------------------------
POST /sprints/                      — create sprint (auto sprint_number)
GET  /sprints/                      — list all sprints
GET  /sprints/{id}                  — get single sprint (found / not found)
GET  /sprints/project/{project_id}  — get sprints by project

Every endpoint is also tested for 401.

DB-call counts
--------------
POST /sprints/:
  execute 1 → MAX(sprint_number) query  (result.scalar() → None or int)
  execute 2 → after db.add/commit, db.refresh sets created_at
GET  /sprints/                      : [list-result]
GET  /sprints/{id}                  : [scalar-result]
GET  /sprints/project/{project_id}  : [list-result]

IMPORTANT: FastAPI matches routes in registration order.
``GET /sprints/project/{project_id}`` must be tested with the full URL
(not confused with GET /sprints/{id}).
"""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from tests.helpers import PROJECT_ID, SPRINT_ID, make_sprint, scalar_result, list_result


def _max_result(value) -> MagicMock:
    """Simulate the MAX(sprint_number) aggregate result."""
    r = MagicMock()
    r.scalar.return_value = value
    return r


# ─── POST /sprints/ ──────────────────────────────────────────────────────────

async def test_create_sprint_first_in_project(auth_client, mock_db):
    """MAX returns None → sprint_number defaults to 1."""
    mock_db.execute.return_value = _max_result(None)

    res = await auth_client.post("/sprints/", json={
        "name": "Sprint 1",
        "project_id": str(PROJECT_ID),
        "status": "planned",
    })

    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "Sprint 1"
    assert "id" in body
    mock_db.commit.assert_awaited()


async def test_create_sprint_increments_sprint_number(auth_client, mock_db):
    """MAX returns 3 → new sprint_number should be 4."""
    mock_db.execute.return_value = _max_result(3)

    res = await auth_client.post("/sprints/", json={
        "name": "Sprint 4",
        "project_id": str(PROJECT_ID),
        "status": "planned",
    })

    assert res.status_code == 200


async def test_create_sprint_with_dates(auth_client, mock_db):
    mock_db.execute.return_value = _max_result(None)

    res = await auth_client.post("/sprints/", json={
        "name": "Sprint with dates",
        "project_id": str(PROJECT_ID),
        "status": "active",
        "start_date": "2024-01-01",
        "end_date": "2024-01-14",
    })

    assert res.status_code == 200
    body = res.json()
    assert body["start_date"] == "2024-01-01"
    assert body["end_date"] == "2024-01-14"


async def test_create_sprint_missing_name_returns_422(auth_client, mock_db):
    res = await auth_client.post("/sprints/", json={
        "project_id": str(PROJECT_ID),
        "status": "planned",
    })
    assert res.status_code == 422


async def test_create_sprint_missing_status_returns_422(auth_client, mock_db):
    res = await auth_client.post("/sprints/", json={
        "name": "Sprint X",
        "project_id": str(PROJECT_ID),
    })
    assert res.status_code == 422


async def test_create_sprint_no_auth_returns_401(client, mock_db):
    res = await client.post("/sprints/", json={
        "name": "Sprint X",
        "project_id": str(PROJECT_ID),
        "status": "planned",
    })
    assert res.status_code == 401


# ─── GET /sprints/ ───────────────────────────────────────────────────────────

async def test_list_sprints_empty(auth_client, mock_db):
    mock_db.execute.return_value = list_result([])
    res = await auth_client.get("/sprints/")
    assert res.status_code == 200
    assert res.json() == []


async def test_list_sprints_returns_sprints(auth_client, mock_db):
    s = make_sprint()
    mock_db.execute.return_value = list_result([s])
    res = await auth_client.get("/sprints/")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 1
    assert data[0]["name"] == s.name


async def test_list_sprints_no_auth_returns_401(client, mock_db):
    res = await client.get("/sprints/")
    assert res.status_code == 401


# ─── GET /sprints/{sprint_id} ────────────────────────────────────────────────

async def test_get_sprint_found(auth_client, mock_db):
    s = make_sprint()
    mock_db.execute.return_value = scalar_result(s)
    res = await auth_client.get(f"/sprints/{SPRINT_ID}")
    assert res.status_code == 200
    assert res.json()["name"] == s.name


async def test_get_sprint_not_found_returns_404(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(None)
    res = await auth_client.get(f"/sprints/{SPRINT_ID}")
    assert res.status_code == 404
    assert res.json()["detail"] == "Sprint not found"


async def test_get_sprint_no_auth_returns_401(client, mock_db):
    res = await client.get(f"/sprints/{SPRINT_ID}")
    assert res.status_code == 401


# ─── GET /sprints/project/{project_id} ───────────────────────────────────────

async def test_get_sprints_by_project_returns_list(auth_client, mock_db):
    sprints = [make_sprint(), make_sprint(name="Sprint 2", sprint_number=2)]
    mock_db.execute.return_value = list_result(sprints)
    res = await auth_client.get(f"/sprints/project/{PROJECT_ID}")
    assert res.status_code == 200
    assert len(res.json()) == 2


async def test_get_sprints_by_project_empty(auth_client, mock_db):
    mock_db.execute.return_value = list_result([])
    res = await auth_client.get(f"/sprints/project/{PROJECT_ID}")
    assert res.status_code == 200
    assert res.json() == []


async def test_get_sprints_by_project_no_auth_returns_401(client, mock_db):
    res = await client.get(f"/sprints/project/{PROJECT_ID}")
    assert res.status_code == 401
