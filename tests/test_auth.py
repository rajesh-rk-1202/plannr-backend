"""
Endpoint tests for app/routers/auth.py

Covered endpoints
-----------------
POST /auth/register  — success (with/without role), duplicate email, invalid role_id, missing fields
POST /auth/login     — success, wrong password, user not found, missing fields
GET  /auth/me        — authenticated success, no token, invalid token

DB-call counts (mock_db.execute.side_effect lists)
---------------------------------------------------
register (with role_id)   : [no-dup-email, valid-role, reload-user]
register (without role_id): [no-dup-email, reload-user]
login                     : [find-user, reload-user]
/me                       : [reload-user-with-perms]  (get_current_user is overridden so no extra execute)
"""
from __future__ import annotations

from unittest.mock import patch

import pytest

from tests.helpers import (
    ROLE_ID,
    USER_ID,
    make_role,
    make_user,
    scalar_result,
)


# ─── POST /auth/register ─────────────────────────────────────────────────────

async def test_register_success_with_role(client, mock_db):
    user = make_user()
    role = make_role()
    mock_db.execute.side_effect = [
        scalar_result(None),   # no duplicate email
        scalar_result(role),   # role_id is valid
        scalar_result(user),   # reload user after commit
    ]

    res = await client.post("/auth/register", json={
        "name": "Alice",
        "email": "alice@example.com",
        "password": "Secret@123",
        "role_id": str(ROLE_ID),
    })

    assert res.status_code == 201
    body = res.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"
    assert "user" in body
    assert body["user"]["email"] == user.email


async def test_register_success_without_role(client, mock_db):
    user = make_user()
    mock_db.execute.side_effect = [
        scalar_result(None),   # no duplicate email
        scalar_result(user),   # reload user
    ]

    res = await client.post("/auth/register", json={
        "name": "Bob",
        "email": "bob@example.com",
        "password": "Secret@123",
    })

    assert res.status_code == 201
    assert "access_token" in res.json()


async def test_register_duplicate_email_returns_400(client, mock_db):
    mock_db.execute.return_value = scalar_result(make_user())  # email already exists

    res = await client.post("/auth/register", json={
        "name": "Alice",
        "email": "taken@example.com",
        "password": "Secret@123",
    })

    assert res.status_code == 400
    assert res.json()["detail"] == "Email already registered"


async def test_register_invalid_role_id_returns_400(client, mock_db):
    mock_db.execute.side_effect = [
        scalar_result(None),   # email not taken
        scalar_result(None),   # role not found
    ]

    res = await client.post("/auth/register", json={
        "name": "Carol",
        "email": "carol@example.com",
        "password": "Secret@123",
        "role_id": str(ROLE_ID),
    })

    assert res.status_code == 400
    assert res.json()["detail"] == "Invalid role_id"


async def test_register_missing_name_returns_422(client, mock_db):
    res = await client.post("/auth/register", json={
        "email": "x@example.com",
        "password": "secret",
    })
    assert res.status_code == 422


async def test_register_missing_email_returns_422(client, mock_db):
    res = await client.post("/auth/register", json={
        "name": "X",
        "password": "secret",
    })
    assert res.status_code == 422


async def test_register_missing_password_returns_422(client, mock_db):
    res = await client.post("/auth/register", json={
        "name": "X",
        "email": "x@example.com",
    })
    assert res.status_code == 422


# ─── POST /auth/login ────────────────────────────────────────────────────────

@patch("app.routers.auth.verify_password", return_value=True)
async def test_login_success(mock_verify, client, mock_db):
    user = make_user()
    enriched = make_user()  # same user, full permissions reload
    mock_db.execute.side_effect = [
        scalar_result(user),      # find user by email
        scalar_result(enriched),  # reload with permissions
    ]

    res = await client.post("/auth/login", json={
        "email": "test@example.com",
        "password": "Secret@123",
    })

    assert res.status_code == 200
    body = res.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"
    mock_verify.assert_called_once()


@patch("app.routers.auth.verify_password", return_value=False)
async def test_login_wrong_password_returns_401(mock_verify, client, mock_db):
    user = make_user()
    mock_db.execute.return_value = scalar_result(user)

    res = await client.post("/auth/login", json={
        "email": "test@example.com",
        "password": "wrongpassword",
    })

    assert res.status_code == 401
    assert res.json()["detail"] == "Invalid email or password"


async def test_login_user_not_found_returns_401(client, mock_db):
    mock_db.execute.return_value = scalar_result(None)  # no user found

    res = await client.post("/auth/login", json={
        "email": "ghost@example.com",
        "password": "Secret@123",
    })

    assert res.status_code == 401
    assert res.json()["detail"] == "Invalid email or password"


async def test_login_missing_email_returns_422(client, mock_db):
    res = await client.post("/auth/login", json={"password": "secret"})
    assert res.status_code == 422


async def test_login_missing_password_returns_422(client, mock_db):
    res = await client.post("/auth/login", json={"email": "x@example.com"})
    assert res.status_code == 422


# ─── GET /auth/me ────────────────────────────────────────────────────────────

async def test_get_me_authenticated(auth_client, mock_db):
    """get_current_user is overridden; the endpoint still reloads from DB."""
    user = make_user()
    mock_db.execute.return_value = scalar_result(user)

    res = await auth_client.get("/auth/me")

    assert res.status_code == 200
    body = res.json()
    assert body["email"] == user.email
    assert "permissions" in body


async def test_get_me_no_token_returns_401(client, mock_db):
    res = await client.get("/auth/me")
    assert res.status_code == 401


async def test_get_me_invalid_token_returns_401(client, mock_db):
    res = await client.get(
        "/auth/me",
        headers={"Authorization": "Bearer not.a.valid.token"},
    )
    assert res.status_code == 401


# ─── POST /auth/google ───────────────────────────────────────────────────────
#
# httpx.AsyncClient is mocked so no real HTTP calls are made.
# The helper _google_client builds the mock that the endpoint uses inside
# ``async with httpx.AsyncClient() as client: response = await client.get(...)``

def _google_client(status_code: int = 200, payload: dict | None = None):
    """Return a mock that behaves like httpx.AsyncClient() context manager."""
    from unittest.mock import AsyncMock, MagicMock
    mock_response = MagicMock()
    mock_response.status_code = status_code
    mock_response.json.return_value = payload or {}

    mock_instance = AsyncMock()
    mock_instance.get = AsyncMock(return_value=mock_response)
    mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
    mock_instance.__aexit__ = AsyncMock(return_value=None)

    # httpx.AsyncClient() → mock_instance
    mock_class = MagicMock(return_value=mock_instance)
    return mock_class


_VALID_GOOGLE_PAYLOAD = {
    "sub": "google-uid-123",
    "email": "google@example.com",
    "name": "Google User",
    "picture": "https://example.com/avatar.jpg",
    "aud": "",
}


async def test_google_auth_invalid_token_returns_401(client, mock_db):
    """Non-200 response from Google tokeninfo → 401."""
    with patch("app.routers.auth.httpx.AsyncClient", _google_client(status_code=400)):
        res = await client.post("/auth/google", json={"credential": "bad-token"})
    assert res.status_code == 401
    assert res.json()["detail"] == "Invalid Google token"


async def test_google_auth_audience_mismatch_returns_401(client, mock_db):
    """Valid token but wrong 'aud' claim → 401 when GOOGLE_CLIENT_ID is set."""
    payload = {**_VALID_GOOGLE_PAYLOAD, "aud": "wrong-client"}
    with patch("app.routers.auth.httpx.AsyncClient", _google_client(payload=payload)):
        with patch("app.routers.auth.GOOGLE_CLIENT_ID", "correct-client-id"):
            res = await client.post("/auth/google", json={"credential": "some-token"})
    assert res.status_code == 401
    assert res.json()["detail"] == "Google token audience mismatch"


async def test_google_auth_incomplete_profile_returns_400(client, mock_db):
    """Valid 200 response but no sub/email → 400."""
    with patch("app.routers.auth.httpx.AsyncClient", _google_client(payload={"aud": ""})):
        with patch("app.routers.auth.GOOGLE_CLIENT_ID", ""):  # bypass audience check
            res = await client.post("/auth/google", json={"credential": "some-token"})
    assert res.status_code == 400
    assert res.json()["detail"] == "Incomplete Google profile data"


async def test_google_auth_new_user_created(client, mock_db):
    """Valid Google token + first-time sign-in → new user created, token returned."""
    new_user = make_user()
    mock_db.execute.side_effect = [
        scalar_result(None),    # find by google_id → not found
        scalar_result(None),    # find by email   → not found (new user)
        scalar_result(new_user),# reload after commit
    ]
    with patch("app.routers.auth.httpx.AsyncClient", _google_client(payload=_VALID_GOOGLE_PAYLOAD)):
        with patch("app.routers.auth.GOOGLE_CLIENT_ID", ""):  # bypass audience check
            res = await client.post("/auth/google", json={"credential": "google-token"})
    assert res.status_code == 200
    assert "access_token" in res.json()


async def test_google_auth_existing_user_by_google_id(client, mock_db):
    """User already exists (matched by google_id) → sign in directly."""
    existing = make_user()
    enriched = make_user()
    mock_db.execute.side_effect = [
        scalar_result(existing),  # find by google_id → found
        scalar_result(enriched),  # reload after commit
    ]
    with patch("app.routers.auth.httpx.AsyncClient", _google_client(payload=_VALID_GOOGLE_PAYLOAD)):
        with patch("app.routers.auth.GOOGLE_CLIENT_ID", ""):  # bypass audience check
            res = await client.post("/auth/google", json={"credential": "google-token"})
    assert res.status_code == 200
    assert "access_token" in res.json()


async def test_google_auth_links_existing_email_user(client, mock_db):
    """Google ID not found but email matches → link accounts and sign in."""
    email_user = make_user()
    enriched = make_user()
    mock_db.execute.side_effect = [
        scalar_result(None),        # find by google_id → not found
        scalar_result(email_user),  # find by email    → found (link it)
        scalar_result(enriched),    # reload after commit
    ]
    with patch("app.routers.auth.httpx.AsyncClient", _google_client(payload=_VALID_GOOGLE_PAYLOAD)):
        with patch("app.routers.auth.GOOGLE_CLIENT_ID", ""):  # bypass audience check
            res = await client.post("/auth/google", json={"credential": "google-token"})
    assert res.status_code == 200
    assert "access_token" in res.json()
