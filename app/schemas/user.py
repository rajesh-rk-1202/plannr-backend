from pydantic import BaseModel, field_validator
from uuid import UUID
from datetime import datetime
from typing import Optional
from app.schemas.validators import validate_name, validate_email

_USER_STATUS_VALUES = {"ACTIVE", "INACTIVE"}


def _validate_role_id(v: object) -> object:
    """UUID format check for role_id. Existence in DB is checked by the router."""
    if v is None:
        return v
    try:
        UUID(str(v))
    except (ValueError, AttributeError):
        raise ValueError("Role is invalid")
    return v


class UserCreate(BaseModel):
    name: str
    email: str
    role_id: Optional[UUID] = None
    status: str = "ACTIVE"

    @field_validator("name", mode="before")
    @classmethod
    def _name(cls, v): return validate_name(v)

    @field_validator("email", mode="before")
    @classmethod
    def _email(cls, v): return validate_email(v)

    @field_validator("role_id", mode="before")
    @classmethod
    def _role_id(cls, v): return _validate_role_id(v)

    @field_validator("status", mode="before")
    @classmethod
    def _status(cls, v):
        if v not in _USER_STATUS_VALUES:
            raise ValueError(f"Status must be one of: {', '.join(sorted(_USER_STATUS_VALUES))}")
        return v


class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    role_id: Optional[UUID] = None
    status: Optional[str] = None

    @field_validator("name", mode="before")
    @classmethod
    def _name(cls, v):
        if v is None:
            return v
        return validate_name(v)

    @field_validator("email", mode="before")
    @classmethod
    def _email(cls, v):
        if v is None:
            return v
        return validate_email(v)

    @field_validator("role_id", mode="before")
    @classmethod
    def _role_id(cls, v): return _validate_role_id(v)

    @field_validator("status", mode="before")
    @classmethod
    def _status(cls, v):
        if v is None:
            return v
        if v not in _USER_STATUS_VALUES:
            raise ValueError(f"Status must be one of: {', '.join(sorted(_USER_STATUS_VALUES))}")
        return v


class UserOut(BaseModel):
    id: UUID
    name: str
    email: str
    role_id: Optional[UUID] = None
    role_name: Optional[str] = None          # resolved from role_info relationship
    status: str = "ACTIVE"
    last_modified_on: Optional[datetime] = None
    last_modified_by: Optional[UUID] = None
    avatar_url: Optional[str] = None
    auth_provider: str = "local"
    created_at: datetime
    # RBAC: all 12 permission keys always present; True = granted by the user's role
    permissions: dict[str, bool] = {}

    class Config:
        from_attributes = True

