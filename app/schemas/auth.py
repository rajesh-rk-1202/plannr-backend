from pydantic import BaseModel, field_validator
from typing import Optional
from app.schemas.user import UserOut  # noqa: F401
from app.schemas.validators import validate_name, validate_email, validate_password


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str
    role_id: Optional[str] = None  # UUID of the role from GET /roles/

    @field_validator("name", mode="before")
    @classmethod
    def _name(cls, v): return validate_name(v)

    @field_validator("email", mode="before")
    @classmethod
    def _email(cls, v): return validate_email(v)

    @field_validator("password", mode="before")
    @classmethod
    def _password(cls, v): return validate_password(v)


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email", mode="before")
    @classmethod
    def _email(cls, v): return validate_email(v)

    @field_validator("password", mode="before")
    @classmethod
    def _password(cls, v):
        if not isinstance(v, str) or not v:
            raise ValueError("Password cannot be empty")
        return v


class GoogleAuthRequest(BaseModel):
    credential: str  # Google ID token from frontend


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
