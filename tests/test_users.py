"""
Endpoint tests for app/routers/user.py

Covered endpoints (all require Bearer token)
---------------------------------------------
GET    /users/           — list all users
GET    /users/{id}       — get single user (found / not found)
POST   /users/           — create user (success / duplicate email / missing fields)
PUT    /users/{id}       — update user (success / not found / duplicate email)
DELETE /users/{id}       — delete user (success / not found)

Every endpoint is also tested for 401 when called without authentication
(using the unauthenticated `client` fixture).

DB-call counts (mock_db.execute.side_effect lists)
---------------------------------------------------
GET /users/         : [list-result]
GET /users/{id}     : [scalar-result]
POST /users/        : [no-dup-email, reload-user]
PUT /users/{id}     : [load-user, reload-user]          (name-only update)
DELETE /users/{id}  : [load-user]
"""
from __future__ import annotations

import pytest

from tests.helpers import (
    USER_ID,
    ROLE_ID,
    make_user,
    make_role,
    scalar_result,
    list_result,
)


# ─── GET /users/ ─────────────────────────────────────────────────────────────

async def test_list_users_returns_empty_list(auth_client, mock_db):
    mock_db.execute.return_value = list_result([])
    res = await auth_client.get("/users/")
    assert res.status_code == 200
    assert res.json() == []


async def test_list_users_returns_users(auth_client, mock_db):
    user = make_user()
    mock_db.execute.return_value = list_result([user])
    res = await auth_client.get("/users/")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 1
    assert data[0]["email"] == user.email


async def test_list_users_no_auth_returns_401(client, mock_db):
    res = await client.get("/users/")
    assert res.status_code == 401


# ─── GET /users/{user_id} ────────────────────────────────────────────────────

async def test_get_user_found(auth_client, mock_db):
    user = make_user()
    mock_db.execute.return_value = scalar_result(user)
    res = await auth_client.get(f"/users/{USER_ID}")
    assert res.status_code == 200
    assert res.json()["email"] == user.email


async def test_get_user_not_found_returns_404(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(None)
    res = await auth_client.get(f"/users/{USER_ID}")
    assert res.status_code == 404
    assert res.json()["detail"] == "User not found"


async def test_get_user_no_auth_returns_401(client, mock_db):
    res = await client.get(f"/users/{USER_ID}")
    assert res.status_code == 401


# ─── POST /users/ ────────────────────────────────────────────────────────────

async def test_create_user_success(auth_client, mock_db):
    user = make_user()
    mock_db.execute.side_effect = [
        scalar_result(None),   # no duplicate email
        scalar_result(user),   # reload user after commit
    ]

    res = await auth_client.post("/users/", json={
        "name": "New User",
        "email": "new@example.com",
    })

    assert res.status_code == 200
    assert res.json()["email"] == user.email


async def test_create_user_duplicate_email_returns_400(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(make_user())  # email taken

    res = await auth_client.post("/users/", json={
        "name": "Duplicate",
        "email": "taken@example.com",
    })

    assert res.status_code == 400
    assert res.json()["detail"] == "Email already registered"


async def test_create_user_missing_name_returns_422(auth_client, mock_db):
    res = await auth_client.post("/users/", json={"email": "x@example.com"})
    assert res.status_code == 422


async def test_create_user_missing_email_returns_422(auth_client, mock_db):
    res = await auth_client.post("/users/", json={"name": "X"})
    assert res.status_code == 422


async def test_create_user_no_auth_returns_401(client, mock_db):
    res = await client.post("/users/", json={"name": "X", "email": "x@example.com"})
    assert res.status_code == 401


# ─── PUT /users/{user_id} ────────────────────────────────────────────────────

async def test_update_user_success(auth_client, mock_db):
    user = make_user()
    updated = make_user(name="Updated Name")
    # executes: load user → reload after commit
    mock_db.execute.side_effect = [
        scalar_result(user),     # load user by id
        scalar_result(updated),  # reload after commit
    ]

    res = await auth_client.put(f"/users/{USER_ID}", json={"name": "Updated Name"})

    assert res.status_code == 200
    assert res.json()["name"] == updated.name


async def test_update_user_not_found_returns_404(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(None)

    res = await auth_client.put(f"/users/{USER_ID}", json={"name": "X"})

    assert res.status_code == 404
    assert res.json()["detail"] == "User not found"


async def test_update_user_duplicate_email_returns_400(auth_client, mock_db):
    original = make_user(email="original@example.com")
    other = make_user(email="taken@example.com")
    mock_db.execute.side_effect = [
        scalar_result(original),  # load user (email differs → check dup)
        scalar_result(other),     # dup email found
    ]

    res = await auth_client.put(f"/users/{USER_ID}", json={"email": "taken@example.com"})

    assert res.status_code == 400
    assert "already registered" in res.json()["detail"].lower()


async def test_update_user_no_auth_returns_401(client, mock_db):
    res = await client.put(f"/users/{USER_ID}", json={"name": "X"})
    assert res.status_code == 401


# ─── DELETE /users/{user_id} ─────────────────────────────────────────────────

async def test_delete_user_success(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(make_user())

    res = await auth_client.delete(f"/users/{USER_ID}")

    assert res.status_code == 200
    assert res.json()["message"] == "User deleted successfully"
    mock_db.delete.assert_awaited_once()
    mock_db.commit.assert_awaited()


async def test_delete_user_not_found_returns_404(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(None)

    res = await auth_client.delete(f"/users/{USER_ID}")

    assert res.status_code == 404
    assert res.json()["detail"] == "User not found"


async def test_delete_user_no_auth_returns_401(client, mock_db):
    res = await client.delete(f"/users/{USER_ID}")
    assert res.status_code == 401


# ─── PUT /users/{user_id} — additional branch coverage ───────────────────────
# The basic success/404/dup-email tests already exist above.  These tests add
# coverage for branches not reached by those cases.

async def test_update_user_email_success(auth_client, mock_db):
    """
    Email update that passes the duplicate-check (line 112: user.email = data.email).
    3 executes: load user → dup-check (None) → reload after commit.
    """
    original = make_user(email="old@example.com")
    updated = make_user(email="new@example.com")
    mock_db.execute.side_effect = [
        scalar_result(original),  # load user (user.email = old@)
        scalar_result(None),      # dup-check → no conflict
        scalar_result(updated),   # reload after commit
    ]

    res = await auth_client.put(f"/users/{USER_ID}", json={"email": "new@example.com"})

    assert res.status_code == 200


async def test_update_user_with_valid_role_id(auth_client, mock_db):
    """
    role_id update where the role IS found (lines 118-121, 124).
    3 executes: load user → load role (found) → reload after commit.
    """
    user = make_user()
    role = make_role()
    updated = make_user()
    mock_db.execute.side_effect = [
        scalar_result(user),    # load user
        scalar_result(role),    # load role → found
        scalar_result(updated), # reload after commit
    ]

    res = await auth_client.put(f"/users/{USER_ID}", json={"role_id": str(ROLE_ID)})

    assert res.status_code == 200


async def test_update_user_with_invalid_role_id_returns_404(auth_client, mock_db):
    """
    role_id update where the role is NOT found (lines 122-123: raise 404).
    2 executes: load user → load role (None → 404).
    """
    user = make_user()
    mock_db.execute.side_effect = [
        scalar_result(user),  # load user
        scalar_result(None),  # load role → not found
    ]

    res = await auth_client.put(f"/users/{USER_ID}", json={"role_id": str(ROLE_ID)})

    assert res.status_code == 404
    assert res.json()["detail"] == "Role not found"


async def test_update_user_status_update(auth_client, mock_db):
    """
    status-only update (line 127: user.status = data.status).
    2 executes: load user → reload after commit.
    """
    user = make_user()
    updated = make_user(status="INACTIVE")
    mock_db.execute.side_effect = [
        scalar_result(user),    # load user
        scalar_result(updated), # reload after commit
    ]

    res = await auth_client.put(f"/users/{USER_ID}", json={"status": "INACTIVE"})

    assert res.status_code == 200
