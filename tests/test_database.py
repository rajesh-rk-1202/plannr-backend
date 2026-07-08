"""
Unit tests for app/core/database.py

Covered
-------
- URL rewriting: ``postgres://`` (Heroku shorthand) → ``postgresql+asyncpg://``
- URL passthrough: URLs with no recognised prefix are left unchanged
- get_db(): async generator yields the session returned by AsyncSessionLocal

The URL-rewriting tests use ``importlib.reload`` so that the module-level
``if / elif / else`` branches (lines 12-18) are actually re-executed.  A
``restore_db_module`` fixture (autouse=True for this file only) saves and
restores the module attributes that reload replaces.
"""
from __future__ import annotations

import importlib
import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

import app.core.database as db_mod


# ─── Fixture: restore module state after each reload test ─────────────────────

@pytest.fixture(autouse=True)
def restore_db_module():
    """Save database-module globals; restore them after each test."""
    saved_url = db_mod.DATABASE_URL
    saved_engine = db_mod.engine
    saved_session = db_mod.AsyncSessionLocal
    yield
    db_mod.DATABASE_URL = saved_url
    db_mod.engine = saved_engine
    db_mod.AsyncSessionLocal = saved_session


# ─── URL rewriting ────────────────────────────────────────────────────────────

def test_postgres_shorthand_url_rewritten():
    """
    ``postgres://`` (Heroku-style) should become ``postgresql+asyncpg://``.
    Covers the ``elif`` branch (lines 14-16) in database.py.
    """
    new_url = "postgres://user:pass@localhost/testdb"
    with patch.dict(os.environ, {"DATABASE_URL": new_url}):
        # Prevent real engine creation during reload
        with patch("sqlalchemy.ext.asyncio.create_async_engine", return_value=MagicMock()):
            with patch("sqlalchemy.ext.asyncio.async_sessionmaker", return_value=MagicMock()):
                importlib.reload(db_mod)

    assert db_mod.DATABASE_URL == "postgresql+asyncpg://user:pass@localhost/testdb"


def test_no_special_prefix_url_unchanged():
    """
    URLs with neither ``postgresql://`` nor ``postgres://`` prefix pass through
    unchanged.  Covers the ``else`` branch (line 18) in database.py.
    """
    new_url = "sqlite+aiosqlite:///./test.db"
    with patch.dict(os.environ, {"DATABASE_URL": new_url}):
        with patch("sqlalchemy.ext.asyncio.create_async_engine", return_value=MagicMock()):
            with patch("sqlalchemy.ext.asyncio.async_sessionmaker", return_value=MagicMock()):
                importlib.reload(db_mod)

    assert db_mod.DATABASE_URL == new_url


# ─── get_db() ────────────────────────────────────────────────────────────────

async def test_get_db_yields_session():
    """
    get_db() should yield the session returned by AsyncSessionLocal().
    Covers lines 39-40 in database.py.
    """
    mock_session = MagicMock()
    mock_ctx = MagicMock()
    mock_ctx.__aenter__ = AsyncMock(return_value=mock_session)
    mock_ctx.__aexit__ = AsyncMock(return_value=False)

    with patch.object(db_mod, "AsyncSessionLocal", return_value=mock_ctx):
        gen = db_mod.get_db()
        yielded = await gen.__anext__()

    assert yielded is mock_session
