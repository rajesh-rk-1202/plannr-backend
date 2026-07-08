"""
Shared pytest fixtures for the entire test suite.

Strategy
--------
All database interactions are mocked with AsyncMock — no real PostgreSQL
connection is needed.  FastAPI's ``dependency_overrides`` replaces
``get_db`` and (where applicable) ``get_current_user`` for every request
made through the test clients.

Fixtures
--------
mock_db      — async-capable MagicMock for AsyncSession (function scope)
mock_user    — MagicMock representing an authenticated user (function scope)
client       — unauthenticated AsyncClient (overrides get_db only)
auth_client  — authenticated AsyncClient (overrides get_db + get_current_user)
"""
from __future__ import annotations

import pytest
from datetime import datetime
from uuid import uuid4
from unittest.mock import MagicMock, AsyncMock

from httpx import AsyncClient, ASGITransport

from app.main import app
from app.core.database import get_db
from app.core.dependencies import get_current_user
from tests.helpers import make_user


# ─── mock_db ────────────────────────────────────────────────────────────────

@pytest.fixture
def mock_db() -> MagicMock:
    """
    A lightweight mock of SQLAlchemy's AsyncSession.

    ``refresh`` has a side_effect that stamps server-generated fields
    (created_at, task_no, user_story_no, sprint_number) onto whatever
    ORM object is passed to it, so Pydantic response_model validation
    passes without touching a real database.
    """
    async def _refresh(obj: object) -> None:
        # SQLAlchemy's column default=uuid4 is applied on INSERT, not on object
        # construction.  Since commit() is mocked the INSERT never fires, so we
        # must set id here to prevent UUID serialisation failures.
        if not getattr(obj, "id", None):
            obj.id = uuid4()
        if not getattr(obj, "created_at", None):
            obj.created_at = datetime(2024, 1, 1, 0, 0, 0)
        if getattr(obj, "task_no", None) is None and hasattr(obj, "task_no"):
            obj.task_no = 10000001
        if getattr(obj, "user_story_no", None) is None and hasattr(obj, "user_story_no"):
            obj.user_story_no = 10000001
        if getattr(obj, "sprint_number", None) is None and hasattr(obj, "sprint_number"):
            obj.sprint_number = 1
        if getattr(obj, "modified_at", None) is None and hasattr(obj, "modified_at"):
            obj.modified_at = datetime(2024, 1, 1, 0, 0, 0)

    db = MagicMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.delete = AsyncMock()
    db.refresh = AsyncMock(side_effect=_refresh)
    db.add = MagicMock()
    return db


# ─── mock_user ───────────────────────────────────────────────────────────────

@pytest.fixture
def mock_user() -> MagicMock:
    """Authenticated user returned by the overridden get_current_user."""
    return make_user()


# ─── HTTP clients ─────────────────────────────────────────────────────────────

@pytest.fixture
async def client(mock_db: MagicMock):
    """
    Unauthenticated AsyncClient — only get_db is overridden.

    Use this for:
    - Public endpoints (GET /roles/, POST /auth/register, POST /auth/login)
    - Verifying that protected endpoints return 401 when no token is sent
    """
    async def _override_db():
        yield mock_db

    app.dependency_overrides[get_db] = _override_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
async def auth_client(mock_db: MagicMock, mock_user: MagicMock):
    """
    Authenticated AsyncClient — both get_db and get_current_user are overridden.

    Use this for all protected endpoints' happy-path and error-case tests.
    """
    async def _override_db():
        yield mock_db

    async def _override_user():
        return mock_user

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_current_user] = _override_user
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_current_user, None)
