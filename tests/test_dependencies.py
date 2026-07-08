"""
Tests for app/core/dependencies.py — specifically get_current_user()

To actually exercise the function (not override it), these tests use the
``client`` fixture (which only overrides get_db) and send a real JWT in the
Authorization header.  FastAPI will then call get_current_user with the real
logic.

Covered branches (lines 32-49)
-------------------------------
- Token without ``sub`` claim        → 401 "Invalid token payload"
- Token with ``sub``, user not in DB → 401 "User not found"
- Token with ``sub``, user found     → dependency succeeds → 200
"""
from __future__ import annotations

import pytest

from app.core.security import create_access_token
from tests.helpers import USER_ID, make_user, scalar_result, list_result


# ─── Token with no ``sub`` claim ─────────────────────────────────────────────

async def test_token_without_sub_returns_401(client, mock_db):
    """
    A structurally valid JWT that lacks a ``sub`` claim must be rejected with
    401 "Invalid token payload".  Covers lines 32-38.
    """
    # Create a token that has an exp but no sub
    token = create_access_token({"role": "admin"})
    res = await client.get(
        "/users/",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 401
    assert res.json()["detail"] == "Invalid token payload"


# ─── Token valid, user not in DB ─────────────────────────────────────────────

async def test_valid_token_user_not_found_returns_401(client, mock_db):
    """
    A valid JWT whose ``sub`` doesn't match any DB row must return
    401 "User not found".  Covers lines 40-47.
    """
    token = create_access_token({"sub": str(USER_ID)})
    # get_current_user will call db.execute to look up the user → return None
    mock_db.execute.return_value = scalar_result(None)

    res = await client.get(
        "/users/",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 401
    assert res.json()["detail"] == "User not found"


# ─── Token valid, user found → dependency passes ──────────────────────────────

async def test_valid_token_user_found_succeeds(client, mock_db):
    """
    A valid JWT where the user IS found in DB must let the request through.
    Covers lines 40-41 and 49 (return user).

    Two db.execute calls happen:
      1. get_current_user → user lookup
      2. get_users (the actual route) → returns the user list
    """
    user = make_user()
    token = create_access_token({"sub": str(USER_ID)})
    mock_db.execute.side_effect = [
        scalar_result(user),    # get_current_user user lookup
        list_result([user]),    # get_users list query
    ]

    res = await client.get(
        "/users/",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
