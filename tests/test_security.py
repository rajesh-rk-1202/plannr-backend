"""
Unit tests for app/core/security.py

Tests cover:
  - Password hashing and verification
  - JWT token creation (expiry embedded in payload)
  - JWT token decoding (valid, invalid, tampered, expired)
"""
from datetime import timedelta

import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
    get_password_hash,
    verify_password,
)
from app.core.config import SECRET_KEY, ALGORITHM


# ─── get_password_hash ────────────────────────────────────────────────────────

def test_hash_returns_string():
    assert isinstance(get_password_hash("secret"), str)


def test_hash_differs_from_plaintext():
    assert get_password_hash("secret") != "secret"


def test_hash_uses_bcrypt_format():
    # bcrypt hashes always start with $2b$
    assert get_password_hash("secret").startswith("$2b$")


def test_two_hashes_of_same_password_differ():
    # bcrypt uses a random salt each time
    h1 = get_password_hash("secret")
    h2 = get_password_hash("secret")
    assert h1 != h2


# ─── verify_password ─────────────────────────────────────────────────────────

def test_verify_correct_password():
    h = get_password_hash("correct_password")
    assert verify_password("correct_password", h) is True


def test_verify_wrong_password():
    h = get_password_hash("correct_password")
    assert verify_password("wrong_password", h) is False


def test_verify_empty_password_fails():
    h = get_password_hash("nonempty")
    assert verify_password("", h) is False


# ─── create_access_token ──────────────────────────────────────────────────────

def test_create_token_returns_string():
    assert isinstance(create_access_token({"sub": "user-123"}), str)


def test_create_token_payload_contains_sub():
    from jose import jwt
    token = create_access_token({"sub": "user-123"})
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    assert payload["sub"] == "user-123"


def test_create_token_payload_contains_exp():
    from jose import jwt
    token = create_access_token({"sub": "user-123"})
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    assert "exp" in payload


def test_create_token_custom_expiry_is_respected():
    from jose import jwt
    from datetime import datetime, timezone
    short = timedelta(seconds=30)
    token = create_access_token({"sub": "user-x"}, expires_delta=short)
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    now = datetime.now(timezone.utc).timestamp()
    # exp should be within 30s into the future (allow 5s tolerance)
    assert now < payload["exp"] <= now + 35


# ─── decode_access_token ──────────────────────────────────────────────────────

def test_decode_valid_token():
    token = create_access_token({"sub": "user-abc"})
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "user-abc"


def test_decode_returns_none_for_garbage():
    assert decode_access_token("not.a.real.token") is None


def test_decode_returns_none_for_tampered_signature():
    token = create_access_token({"sub": "user-abc"})
    tampered = token[:-4] + "XXXX"
    assert decode_access_token(tampered) is None


def test_decode_returns_none_for_expired_token():
    expired_token = create_access_token(
        {"sub": "user-abc"}, expires_delta=timedelta(seconds=-1)
    )
    assert decode_access_token(expired_token) is None


def test_decode_returns_none_for_empty_string():
    assert decode_access_token("") is None
