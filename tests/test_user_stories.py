"""
Endpoint tests for app/routers/user_story.py

Covered endpoints (all require Bearer token)
---------------------------------------------
POST   /user-stories/                   — create user story
GET    /user-stories/                   — list all user stories
GET    /user-stories/sprint/{sprint_id} — list user stories for a sprint
GET    /user-stories/{id}               — get single user story (found / not found)
PUT    /user-stories/{id}               — update user story (found / not found)
DELETE /user-stories/{id}               — delete user story (found / not found)

Every endpoint also tested for 401.

DB-call counts
--------------
POST   /user-stories/ : db.add/commit/refresh — no execute needed
                        refresh side_effect sets user_story_no + created_at
GET    /user-stories/ : [list-result]
GET    .../sprint/{} : [list-result]
GET    /user-stories/{id}: [scalar-result]
PUT    /user-stories/{id}: [load, reload]
DELETE /user-stories/{id}: [load]
"""
from __future__ import annotations

import pytest

from tests.helpers import (
    SPRINT_ID,
    STORY_ID,
    make_user_story,
    scalar_result,
    list_result,
)


# ─── POST /user-stories/ ─────────────────────────────────────────────────────

async def test_create_user_story_success(auth_client, mock_db):
    """
    The route creates a UserStory ORM object (with Identity-generated
    user_story_no) then refreshes it.  Our mock refresh sets user_story_no.
    """
    res = await auth_client.post("/user-stories/", json={
        "sprint_id": str(SPRINT_ID),
        "title": "As a user I want to log in",
        "status": "new",
    })

    assert res.status_code == 200
    body = res.json()
    assert body["title"] == "As a user I want to log in"
    assert body["user_story_no"] == 10000001
    assert "id" in body
    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited()


async def test_create_user_story_with_all_fields(auth_client, mock_db):
    res = await auth_client.post("/user-stories/", json={
        "sprint_id": str(SPRINT_ID),
        "title": "Full story",
        "description": "With description",
        "status": "active",
        "priority": 2,
    })

    assert res.status_code == 200
    body = res.json()
    assert body["description"] == "With description"
    assert body["priority"] == 2


async def test_create_user_story_missing_title_returns_422(auth_client, mock_db):
    res = await auth_client.post("/user-stories/", json={
        "sprint_id": str(SPRINT_ID),
        "status": "new",
    })
    assert res.status_code == 422


async def test_create_user_story_missing_status_returns_422(auth_client, mock_db):
    res = await auth_client.post("/user-stories/", json={
        "sprint_id": str(SPRINT_ID),
        "title": "No status",
    })
    assert res.status_code == 422


async def test_create_user_story_missing_sprint_id_returns_422(auth_client, mock_db):
    res = await auth_client.post("/user-stories/", json={
        "title": "No sprint",
        "status": "new",
    })
    assert res.status_code == 422


async def test_create_user_story_no_auth_returns_401(client, mock_db):
    res = await client.post("/user-stories/", json={
        "sprint_id": str(SPRINT_ID),
        "title": "Story",
        "status": "new",
    })
    assert res.status_code == 401


# ─── GET /user-stories/ ──────────────────────────────────────────────────────

async def test_list_user_stories_empty(auth_client, mock_db):
    mock_db.execute.return_value = list_result([])
    res = await auth_client.get("/user-stories/")
    assert res.status_code == 200
    assert res.json() == []


async def test_list_user_stories_returns_stories(auth_client, mock_db):
    story = make_user_story()
    mock_db.execute.return_value = list_result([story])
    res = await auth_client.get("/user-stories/")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 1
    assert data[0]["title"] == story.title


async def test_list_user_stories_no_auth_returns_401(client, mock_db):
    res = await client.get("/user-stories/")
    assert res.status_code == 401


# ─── GET /user-stories/sprint/{sprint_id} ────────────────────────────────────

async def test_get_user_stories_by_sprint_returns_list(auth_client, mock_db):
    stories = [make_user_story(), make_user_story(title="Story 2")]
    mock_db.execute.return_value = list_result(stories)
    res = await auth_client.get(f"/user-stories/sprint/{SPRINT_ID}")
    assert res.status_code == 200
    assert len(res.json()) == 2


async def test_get_user_stories_by_sprint_empty(auth_client, mock_db):
    mock_db.execute.return_value = list_result([])
    res = await auth_client.get(f"/user-stories/sprint/{SPRINT_ID}")
    assert res.status_code == 200
    assert res.json() == []


async def test_get_user_stories_by_sprint_no_auth_returns_401(client, mock_db):
    res = await client.get(f"/user-stories/sprint/{SPRINT_ID}")
    assert res.status_code == 401


# ─── GET /user-stories/{user_story_id} ───────────────────────────────────────

async def test_get_user_story_found(auth_client, mock_db):
    story = make_user_story()
    mock_db.execute.return_value = scalar_result(story)
    res = await auth_client.get(f"/user-stories/{STORY_ID}")
    assert res.status_code == 200
    assert res.json()["title"] == story.title


async def test_get_user_story_not_found_returns_404(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(None)
    res = await auth_client.get(f"/user-stories/{STORY_ID}")
    assert res.status_code == 404
    assert res.json()["detail"] == "User story not found"


async def test_get_user_story_no_auth_returns_401(client, mock_db):
    res = await client.get(f"/user-stories/{STORY_ID}")
    assert res.status_code == 401


# ─── PUT /user-stories/{user_story_id} ───────────────────────────────────────

async def test_update_user_story_success(auth_client, mock_db):
    original = make_user_story()
    updated = make_user_story(title="Updated title")
    mock_db.execute.side_effect = [
        scalar_result(original),  # load story
        scalar_result(updated),   # reload after commit (from db.refresh path)
    ]

    res = await auth_client.put(f"/user-stories/{STORY_ID}", json={
        "sprint_id": str(SPRINT_ID),
        "title": "Updated title",
        "status": "active",
    })

    assert res.status_code == 200


async def test_update_user_story_not_found_returns_404(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(None)

    res = await auth_client.put(f"/user-stories/{STORY_ID}", json={
        "sprint_id": str(SPRINT_ID),
        "title": "Whatever",
        "status": "new",
    })

    assert res.status_code == 404
    assert res.json()["detail"] == "User story not found"


async def test_update_user_story_no_auth_returns_401(client, mock_db):
    res = await client.put(f"/user-stories/{STORY_ID}", json={
        "sprint_id": str(SPRINT_ID),
        "title": "X",
        "status": "new",
    })
    assert res.status_code == 401


# ─── DELETE /user-stories/{user_story_id} ────────────────────────────────────

async def test_delete_user_story_success(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(make_user_story())

    res = await auth_client.delete(f"/user-stories/{STORY_ID}")

    assert res.status_code == 200
    assert res.json()["message"] == "User story deleted successfully"
    mock_db.delete.assert_awaited_once()
    mock_db.commit.assert_awaited()


async def test_delete_user_story_not_found_returns_404(auth_client, mock_db):
    mock_db.execute.return_value = scalar_result(None)

    res = await auth_client.delete(f"/user-stories/{STORY_ID}")

    assert res.status_code == 404
    assert res.json()["detail"] == "User story not found"


async def test_delete_user_story_no_auth_returns_401(client, mock_db):
    res = await client.delete(f"/user-stories/{STORY_ID}")
    assert res.status_code == 401
