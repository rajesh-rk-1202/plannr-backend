from pydantic import BaseModel, field_validator
from uuid import UUID
from datetime import date, datetime

class SprintCreate(BaseModel):
  name: str
  project_id: UUID
  start_date: date | None = None
  end_date: date | None = None
  status: str

  @field_validator("project_id", mode="before")
  @classmethod
  def validate_project_id(cls, v):
    try:
      UUID(str(v))
    except (ValueError, AttributeError):
      raise ValueError("Project is invalid")
    return v

  @field_validator("name", mode="before")
  @classmethod
  def validate_name(cls, v):
    if not isinstance(v, str) or not v.strip():
      raise ValueError("Sprint name cannot be empty")
    return v.strip()

  @field_validator("status", mode="before")
  @classmethod
  def validate_status(cls, v):
    allowed = {"planned", "active", "completed"}
    if v not in allowed:
      raise ValueError(f"Status must be one of: {', '.join(sorted(allowed))}")
    return v

class SprintUpdate(BaseModel):
  name: str | None = None
  start_date: date | None = None
  end_date: date | None = None
  status: str | None = None

  @field_validator("name", mode="before")
  @classmethod
  def validate_name(cls, v):
    if v is None:
      return v
    if not isinstance(v, str) or not v.strip():
      raise ValueError("Sprint name cannot be empty")
    return v.strip()

  @field_validator("status", mode="before")
  @classmethod
  def validate_status(cls, v):
    if v is None:
      return v
    allowed = {"planned", "active", "completed"}
    if v not in allowed:
      raise ValueError(f"Status must be one of: {', '.join(sorted(allowed))}")
    return v

class SprintOut(BaseModel):
  id: UUID
  name: str
  project_id: UUID
  start_date: date | None = None
  end_date: date | None = None
  status: str
  # sprint_number: int | None = None
  created_at: datetime

  class Config:
    from_attributes = True