"""
Unit tests for app/core/permissions.py

Tests cover build_permissions_map() under all RBAC scenarios:
  - User with no role
  - User with a role but no role_permissions
  - Partial grants (some True, rest False)
  - All permissions granted
  - is_granted=False rows do not flip the flag
  - Return dict always has exactly the 12 canonical keys
"""
from unittest.mock import MagicMock

import pytest

from app.core.permissions import ALL_PERMISSIONS, build_permissions_map


# ─── Helpers ────────────────────────────────────────────────────────────────

def _user_no_role() -> MagicMock:
    u = MagicMock()
    u.role_info = None
    return u


def _user_with_role(role_permissions: list) -> MagicMock:
    u = MagicMock()
    role = MagicMock()
    role.role_permissions = role_permissions
    u.role_info = role
    return u


def _rp(permission_name: str, is_granted: bool = True) -> MagicMock:
    rp = MagicMock()
    rp.is_granted = is_granted
    rp.permission = MagicMock()
    rp.permission.name = permission_name
    return rp


# ─── Tests: return dict shape ────────────────────────────────────────────────

def test_result_has_exactly_12_keys():
    result = build_permissions_map(_user_no_role())
    assert len(result) == 12


def test_result_keys_match_all_permissions_constant():
    result = build_permissions_map(_user_no_role())
    assert set(result.keys()) == set(ALL_PERMISSIONS)


def test_all_values_are_booleans():
    result = build_permissions_map(_user_no_role())
    assert all(isinstance(v, bool) for v in result.values())


# ─── Tests: no role ───────────────────────────────────────────────────────────

def test_no_role_all_permissions_false():
    result = build_permissions_map(_user_no_role())
    assert all(v is False for v in result.values())


# ─── Tests: role with no permissions ─────────────────────────────────────────

def test_empty_role_permissions_all_false():
    result = build_permissions_map(_user_with_role([]))
    assert all(v is False for v in result.values())


# ─── Tests: partial grants ───────────────────────────────────────────────────

def test_single_granted_permission_is_true():
    u = _user_with_role([_rp("project:read", is_granted=True)])
    result = build_permissions_map(u)
    assert result["project:read"] is True


def test_ungranted_permissions_remain_false():
    u = _user_with_role([_rp("project:read", is_granted=True)])
    result = build_permissions_map(u)
    for perm in ALL_PERMISSIONS:
        if perm != "project:read":
            assert result[perm] is False


def test_is_granted_false_row_keeps_permission_false():
    u = _user_with_role([_rp("admin:write", is_granted=False)])
    result = build_permissions_map(u)
    assert result["admin:write"] is False


def test_multiple_granted_permissions():
    granted = ["project:read", "task:write", "admin:read"]
    rps = [_rp(p, is_granted=True) for p in granted]
    result = build_permissions_map(_user_with_role(rps))
    for p in granted:
        assert result[p] is True
    for p in set(ALL_PERMISSIONS) - set(granted):
        assert result[p] is False


# ─── Tests: all permissions granted ─────────────────────────────────────────

def test_all_permissions_granted():
    rps = [_rp(p, is_granted=True) for p in ALL_PERMISSIONS]
    result = build_permissions_map(_user_with_role(rps))
    assert all(v is True for v in result.values())
