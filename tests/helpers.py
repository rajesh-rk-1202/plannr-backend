"""
Shared factory functions and mock-result builders for all test files.
None of these are pytest fixtures — they are plain Python helpers that
test functions import and call directly.
"""
from __future__ import annotations

from datetime import datetime, date
from unittest.mock import MagicMock
from uuid import uuid4, UUID

# ─── Fixed IDs used across tests ────────────────────────────────────────────

USER_ID: UUID = uuid4()
ROLE_ID: UUID = uuid4()
PERM_ID: UUID = uuid4()
ROLE_PERM_ID: UUID = uuid4()
PROJECT_ID: UUID = uuid4()
SPRINT_ID: UUID = uuid4()
STORY_ID: UUID = uuid4()
TASK_ID: UUID = uuid4()

_CREATED_AT = datetime(2024, 1, 1, 0, 0, 0)
_MODIFIED_AT = datetime(2024, 6, 1, 0, 0, 0)

# ─── Object Factories ────────────────────────────────────────────────────────


def make_user(
    *,
    id: UUID | None = None,
    name: str = "Test User",
    email: str = "test@example.com",
    role_id: UUID | None = None,
    role_info: object = None,
    status: str = "ACTIVE",
    password_hash: str = "hashed_pw",
    auth_provider: str = "local",
    avatar_url: str | None = None,
) -> MagicMock:
    u = MagicMock()
    u.id = id or USER_ID
    u.name = name
    u.email = email
    u.role_id = role_id
    u.role_info = role_info
    u.status = status
    u.password_hash = password_hash
    u.auth_provider = auth_provider
    u.avatar_url = avatar_url
    u.last_modified_on = None
    u.last_modified_by = None
    u.created_at = _CREATED_AT
    return u


def make_role(
    *,
    id: UUID | None = None,
    role_name: str = "Developer",
    description: str | None = "Dev role",
    is_active: bool = True,
) -> MagicMock:
    r = MagicMock()
    r.id = id or ROLE_ID
    r.role_name = role_name
    r.description = description
    r.is_active = is_active
    r.created_at = _CREATED_AT
    r.modified_at = _MODIFIED_AT
    r.role_permissions = []
    return r


def make_project(
    *,
    id: UUID | None = None,
    name: str = "Test Project",
    description: str | None = "A test project",
) -> MagicMock:
    p = MagicMock()
    p.id = id or PROJECT_ID
    p.name = name
    p.description = description
    return p


def make_sprint(
    *,
    id: UUID | None = None,
    name: str = "Sprint 1",
    project_id: UUID | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    status: str = "active",
    sprint_number: int = 1,
) -> MagicMock:
    s = MagicMock()
    s.id = id or SPRINT_ID
    s.name = name
    s.project_id = project_id or PROJECT_ID
    s.start_date = start_date
    s.end_date = end_date
    s.status = status
    s.sprint_number = sprint_number
    s.created_at = _CREATED_AT
    return s


def make_user_story(
    *,
    id: UUID | None = None,
    sprint_id: UUID | None = None,
    title: str = "As a user I want to do something",
    description: str | None = None,
    status: str = "new",
    priority: int | None = 1,
    assignee_id: UUID | None = None,
    user_story_no: int = 10000001,
) -> MagicMock:
    us = MagicMock()
    us.id = id or STORY_ID
    us.user_story_no = user_story_no
    us.sprint_id = sprint_id or SPRINT_ID
    us.title = title
    us.description = description
    us.status = status
    us.priority = priority
    us.assignee_id = assignee_id
    us.created_at = _CREATED_AT
    return us


def make_task(
    *,
    id: UUID | None = None,
    user_story_id: UUID | None = None,
    title: str = "Implement feature",
    description: str | None = None,
    status: str = "new",
    estimated_hours: int | None = 4,
    assignee_id: UUID | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    task_no: int = 10000001,
) -> MagicMock:
    t = MagicMock()
    t.id = id or TASK_ID
    t.task_no = task_no
    t.user_story_id = user_story_id or STORY_ID
    t.title = title
    t.description = description
    t.status = status
    t.estimated_hours = estimated_hours
    t.assignee_id = assignee_id
    t.start_date = start_date
    t.end_date = end_date
    t.created_at = _CREATED_AT
    return t


def make_role_permission(
    *,
    id: UUID | None = None,
    role_id: UUID | None = None,
    permission_id: UUID | None = None,
    permission_name: str = "project:read",
    is_granted: bool = True,
) -> MagicMock:
    rp = MagicMock()
    rp.id = id or ROLE_PERM_ID
    rp.role_id = role_id or ROLE_ID
    rp.permission_id = permission_id or PERM_ID
    rp.permission = MagicMock()
    rp.permission.name = permission_name
    rp.is_granted = is_granted
    return rp


# ─── Mock DB Result Builders ─────────────────────────────────────────────────


def scalar_result(value: object) -> MagicMock:
    """Simulate db.execute() result for single-row queries."""
    r = MagicMock()
    r.scalar_one_or_none.return_value = value
    r.scalar_one.return_value = value
    r.scalar.return_value = value
    r.scalars.return_value.all.return_value = [value] if value is not None else []
    return r


def list_result(values: list) -> MagicMock:
    """Simulate db.execute() result for multi-row queries."""
    r = MagicMock()
    r.scalars.return_value.all.return_value = values
    return r
