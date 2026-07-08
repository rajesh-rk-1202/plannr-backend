from pydantic import BaseModel, field_validator
from uuid import UUID
from datetime import datetime, date

class TaskCreate(BaseModel):
  user_story_id: UUID
  title: str
  description: str | None = None
  status: str
  estimated_hours: int | None = None
  assignee_id: UUID | None = None
  start_date: date | None = None
  end_date: date | None = None

  @field_validator("user_story_id", mode="before")
  @classmethod
  def validate_user_story_id(cls, v):
    try:
      UUID(str(v))
    except (ValueError, AttributeError):
      raise ValueError("User story is invalid")
    return v

  @field_validator("title", mode="before")
  @classmethod
  def validate_title(cls, v):
    if not isinstance(v, str) or not v.strip():
      raise ValueError("Task title cannot be empty")
    return v.strip()

  @field_validator("assignee_id", mode="before")
  @classmethod
  def validate_assignee_id(cls, v):
    if v is None:
      return v
    try:
      UUID(str(v))
    except (ValueError, AttributeError):
      raise ValueError("Assignee is invalid")
    return v

  @field_validator("status", mode="before")
  @classmethod
  def validate_status(cls, v):
    allowed = {"new", "active", "closed", "removed"}
    if v not in allowed:
      raise ValueError(f"Status must be one of: {', '.join(sorted(allowed))}")
    return v

class TaskOut(BaseModel):
  id: UUID
  task_no: int
  user_story_id: UUID
  title: str
  description: str | None
  status: str
  estimated_hours: int | None
  created_at: datetime
  assignee_id: UUID | None
  start_date: date | None
  end_date: date | None

  class Config:
    from_attributes = True
