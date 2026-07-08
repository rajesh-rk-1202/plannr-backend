"""
Shared field-level validator functions.

Import these into any Pydantic schema that needs consistent validation.
If a rule changes (e.g. email regex, password policy), update it here only.
"""
import re

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_name(v: object) -> str:
    """Name must be a non-empty, non-whitespace string."""
    if not isinstance(v, str) or not v.strip():
        raise ValueError("Name cannot be empty")
    return v.strip()


def validate_email(v: object) -> str:
    """Email must be present and match a basic address format."""
    if not isinstance(v, str) or not v.strip():
        raise ValueError("Email cannot be empty")
    v = v.strip()
    if not _EMAIL_RE.match(v):
        raise ValueError("Email is invalid")
    return v


def validate_password(v: object) -> str:
    """
    Password rules:
      - At least 8 characters
      - At least one uppercase letter
      - At least one lowercase letter
      - At least one digit
      - At least one special character
    """
    if not isinstance(v, str) or not v:
        raise ValueError("Password cannot be empty")
    if len(v) < 8:
        raise ValueError("Password must be at least 8 characters")
    if len(v) > 72:
        raise ValueError("Password must be at most 72 characters")
    if not re.search(r"[A-Z]", v):
        raise ValueError("Password must contain at least one uppercase letter")
    if not re.search(r"[a-z]", v):
        raise ValueError("Password must contain at least one lowercase letter")
    if not re.search(r"[0-9]", v):
        raise ValueError("Password must contain at least one number")
    if not re.search(r"[^A-Za-z0-9]", v):
        raise ValueError("Password must contain at least one special character")
    return v
