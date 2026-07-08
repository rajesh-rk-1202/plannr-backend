"""
Tests for app/main.py

Covered
-------
- GET /           → 200 (line 85)
- Unhandled exception handler → 500 with safe JSON body (lines 64-65)
"""
from __future__ import annotations

import pytest
from unittest.mock import patch

from tests.helpers import make_user, scalar_result


# ─── GET / — root endpoint ───────────────────────────────────────────────────

async def test_root_endpoint_returns_welcome(client, mock_db):
    """GET / must return 200 with the welcome message (line 85)."""
    res = await client.get("/")
    assert res.status_code == 200
    assert res.json() == {"message": "Welcome to the Plannr Backend API"}


# ─── Unhandled exception handler ─────────────────────────────────────────────

async def test_unhandled_exception_returns_500():
    """
    Directly invoke the exception handler function to cover lines 64-65.

    httpx's ASGITransport re-raises unhandled server exceptions to the test by
    default, so we call the handler directly rather than triggering it through
    a live request.  This exercises the same source lines.
    """
    import json
    import app.main as main_module
    from unittest.mock import MagicMock

    mock_request = MagicMock()
    mock_request.url = "http://test/endpoint"

    response = await main_module.unhandled_exception_handler(
        mock_request, RuntimeError("something went very wrong")
    )

    assert response.status_code == 500
    body = json.loads(response.body)
    assert "internal server error" in body["detail"].lower()
    assert body["status_code"] == 500
