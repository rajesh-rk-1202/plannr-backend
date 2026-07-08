"""
Endpoint tests for app/routers/project.py

Covered endpoints (all require Bearer token)
---------------------------------------------
POST /projects/          — create project (success / missing name)
GET  /projects/          — list all projects (empty / populated)
GET  /projects/{id}      — get single project (found / not found)

Every endpoint is also tested for 401.

DB-call counts
--------------
POST /projects/ : db.add + db.commit + db.refresh  (no execute needed)
GET  /projects/ : [list-result]
GET  /projects/{id}: [scalar-result]
"""
from __future__ import annotations

import pytest

from tests.helpers import PROJECT_ID, make_project, scalar_result, list_result


# ─── POST /projects/ ─────────────────────────────────────────────────────────

async def test_create_project_success(auth_client, mock_db):
    """
    create_project uses db.add/commit/refresh (no execute).
    The mock ``refresh`` side_effect stamps created_at onto the ORM object.
    ``ProjectOut`` only needs id, name, description — all set by SQLAlchemy defaults.
    """
    res = await auth_client.post("/projects/", json={
        "name": "My Project",
        "description": "A great project",
    })

    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "My Project"
    assert body["description"] == "A great project"
    assert "id" in body
    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited_once()


async def test_create_project_without_description(auth_client, mock_db):
    res = await auth_client.post("/projects/", json={"name": "Minimal Project"})
    assert res.status_code == 200
    assert res.json()["name"] == "Minimal Project"


async def test_create_project_missing_name_returns_422(auth_client, mock_db):
    res = await auth_client.post("/projects/", json={"description": "No name"})
    assert res.status_code == 422


async def test_create_project_no_auth_returns_401(client, mock_db):
    res = await client.post("/projects/", json={"name": "X"})
    assert res.status_code == 401


# ─── GET /projects/ ──────────────────────────────────────────────────────────

async def test_list_projects_empty(auth_client, mock_db):
    mock_db.execute.return_value = list_result([])
    res = await auth_client.get("/projects/")
    assert res.status_code == 200
    assert res.json() == []


async def test_list_projects_returns_projects(auth_client, mock_db):
    p = make_project()
    mock_db.execute.return_value = list_result([p])
    res = await auth_client.get("/projects/")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 1
    assert data[0]["name"] == p.name


async def test_list_projects_no_auth_returns_401(client, mock_db):
    res = await client.get("/projects/")
    assert res.status_code == 401


# ─── GET /projects/{project_id} ──────────────────────────────────────────────

async def test_get_project_found(auth_client, mock_db):
    p = make_project()
    mock_db.execute.return_value = scalar_result(p)
    res = await auth_client.get(f"/projects/{PROJECT_ID}")
    assert res.status_code == 200
    assert res.json()["name"] == p.name


async def test_get_project_not_found_returns_404(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(None)
    res = await auth_client.get(f"/projects/{PROJECT_ID}")
    assert res.status_code == 404
    assert res.json()["detail"] == "Project not found"


async def test_get_project_no_auth_returns_401(client, mock_db):
    res = await client.get(f"/projects/{PROJECT_ID}")
    assert res.status_code == 401
