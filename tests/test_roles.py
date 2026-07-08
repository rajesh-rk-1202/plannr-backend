"""
Endpoint tests for app/routers/role.py

Covered endpoints
-----------------
GET    /roles/         — PUBLIC — list all active roles (no auth required)
GET    /roles/{id}     — requires auth (found / not found / 401)
POST   /roles/         — requires auth (success / duplicate name / missing fields / 401)
PUT    /roles/{id}     — requires auth (success / not found / 401)
DELETE /roles/{id}     — requires auth (success / not found / 401)

DB-call counts
--------------
GET  /roles/      : [list-result]
GET  /roles/{id}  : [scalar-result]
POST /roles/      : [no-dup-name, refresh]   (refresh sets modified_at)
PUT  /roles/{id}  : [load, refresh]
DELETE /roles/{id}: [load]
"""
from __future__ import annotations

import pytest
from unittest.mock import MagicMock

from tests.helpers import ROLE_ID, ROLE_PERM_ID, make_role, make_role_permission, scalar_result, list_result


# ─── GET /roles/ — PUBLIC ────────────────────────────────────────────────────

async def test_list_roles_is_public(client, mock_db):
    """GET /roles/ must succeed without any Authorization header."""
    mock_db.execute.return_value = list_result([make_role()])
    res = await client.get("/roles/")
    assert res.status_code == 200


async def test_list_roles_returns_empty_list(client, mock_db):
    mock_db.execute.return_value = list_result([])
    res = await client.get("/roles/")
    assert res.status_code == 200
    assert res.json() == []


async def test_list_roles_returns_roles(client, mock_db):
    role = make_role()
    mock_db.execute.return_value = list_result([role])
    res = await client.get("/roles/")
    data = res.json()
    assert len(data) == 1
    assert data[0]["role_name"] == role.role_name


# ─── GET /roles/{role_id} ────────────────────────────────────────────────────

async def test_get_role_found(auth_client, mock_db):
    role = make_role()
    mock_db.execute.return_value = scalar_result(role)
    res = await auth_client.get(f"/roles/{ROLE_ID}")
    assert res.status_code == 200
    assert res.json()["role_name"] == role.role_name


async def test_get_role_not_found_returns_404(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(None)
    res = await auth_client.get(f"/roles/{ROLE_ID}")
    assert res.status_code == 404
    assert res.json()["detail"] == "Role not found"


async def test_get_role_no_auth_returns_401(client, mock_db):
    res = await client.get(f"/roles/{ROLE_ID}")
    assert res.status_code == 401


# ─── POST /roles/ ────────────────────────────────────────────────────────────

async def test_create_role_success(auth_client, mock_db):
    """
    POST checks for duplicate name then adds, commits, and refreshes.
    The mock refresh side_effect sets created_at + modified_at.
    """
    mock_db.execute.return_value = scalar_result(None)  # no duplicate

    res = await auth_client.post("/roles/", json={
        "role_name": "QA Engineer",
        "description": "Quality assurance",
    })

    assert res.status_code == 201
    body = res.json()
    assert body["role_name"] == "QA Engineer"
    assert body["is_active"] is True
    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited()


async def test_create_role_duplicate_name_returns_400(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(make_role())  # name taken

    res = await auth_client.post("/roles/", json={
        "role_name": "Developer",
    })

    assert res.status_code == 400
    assert res.json()["detail"] == "Role name already exists"


async def test_create_role_missing_name_returns_422(auth_client, mock_db):
    res = await auth_client.post("/roles/", json={"description": "No name"})
    assert res.status_code == 422


async def test_create_role_no_auth_returns_401(client, mock_db):
    res = await client.post("/roles/", json={"role_name": "Tester"})
    assert res.status_code == 401


# ─── PUT /roles/{role_id} ────────────────────────────────────────────────────

async def test_update_role_success(auth_client, mock_db):
    role = make_role()
    updated = make_role(role_name="Senior Developer")
    mock_db.execute.side_effect = [
        scalar_result(role),     # load role
        scalar_result(updated),  # after refresh (refresh updates in-place)
    ]

    res = await auth_client.put(f"/roles/{ROLE_ID}", json={
        "role_name": "Senior Developer",
    })

    assert res.status_code == 200


async def test_update_role_not_found_returns_404(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(None)

    res = await auth_client.put(f"/roles/{ROLE_ID}", json={"role_name": "X"})

    assert res.status_code == 404
    assert res.json()["detail"] == "Role not found"


async def test_update_role_no_auth_returns_401(client, mock_db):
    res = await client.put(f"/roles/{ROLE_ID}", json={"role_name": "X"})
    assert res.status_code == 401


# ─── DELETE /roles/{role_id} ─────────────────────────────────────────────────

async def test_delete_role_success(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(make_role())

    res = await auth_client.delete(f"/roles/{ROLE_ID}")

    assert res.status_code == 204
    mock_db.delete.assert_awaited_once()
    mock_db.commit.assert_awaited()


async def test_delete_role_not_found_returns_404(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(None)

    res = await auth_client.delete(f"/roles/{ROLE_ID}")

    assert res.status_code == 404
    assert res.json()["detail"] == "Role not found"


async def test_delete_role_no_auth_returns_401(client, mock_db):
    res = await client.delete(f"/roles/{ROLE_ID}")
    assert res.status_code == 401


# ─── GET /roles/{role_id}/permissions ────────────────────────────────────────

async def test_get_role_permissions_success(auth_client, mock_db):
    rp = make_role_permission()
    result = MagicMock()
    result.scalars.return_value.all.return_value = [rp]
    mock_db.execute.return_value = result

    res = await auth_client.get(f"/roles/{ROLE_ID}/permissions")

    assert res.status_code == 200
    data = res.json()
    assert len(data) == 1
    assert data[0]["permission_name"] == rp.permission.name
    assert data[0]["is_granted"] == rp.is_granted


async def test_get_role_permissions_not_found_returns_404(auth_client, mock_db):
    result = MagicMock()
    result.scalars.return_value.all.return_value = []  # empty → 404
    mock_db.execute.return_value = result

    res = await auth_client.get(f"/roles/{ROLE_ID}/permissions")

    assert res.status_code == 404
    assert "no permissions" in res.json()["detail"].lower()


async def test_get_role_permissions_no_auth_returns_401(client, mock_db):
    res = await client.get(f"/roles/{ROLE_ID}/permissions")
    assert res.status_code == 401


# ─── PATCH /roles/{role_id}/permissions/{permission_id} ──────────────────────

async def test_update_role_permission_success(auth_client, mock_db):
    rp = make_role_permission(is_granted=False)
    mock_db.execute.return_value = scalar_result(rp)

    res = await auth_client.patch(
        f"/roles/{ROLE_ID}/permissions/{ROLE_PERM_ID}",
        json={"is_granted": True},
    )

    assert res.status_code == 200
    body = res.json()
    assert body["permission_name"] == rp.permission.name


async def test_update_role_permission_not_found_returns_404(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(None)

    res = await auth_client.patch(
        f"/roles/{ROLE_ID}/permissions/{ROLE_PERM_ID}",
        json={"is_granted": True},
    )

    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()


async def test_update_role_permission_no_auth_returns_401(client, mock_db):
    res = await client.patch(
        f"/roles/{ROLE_ID}/permissions/{ROLE_PERM_ID}",
        json={"is_granted": True},
    )
    assert res.status_code == 401
