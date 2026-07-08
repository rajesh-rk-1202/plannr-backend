from pydantic import BaseModel, field_validator
from uuid import UUID
from datetime import datetime

class UserStoryCreate(BaseModel):
  sprint_id: UUID
  title: str
  description: str | None = None
  status: str
  priority: int | None = None
  assignee_id: UUID | None = None

  @field_validator("sprint_id", mode="before")
  @classmethod
  def validate_sprint_id(cls, v):
    try:
      UUID(str(v))
    except (ValueError, AttributeError):
      raise ValueError("Sprint is invalid")
    return v

  @field_validator("title", mode="before")
  @classmethod
  def validate_title(cls, v):
    if not isinstance(v, str) or not v.strip():
      raise ValueError("User story title cannot be empty")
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
    allowed = {"new", "active", "completed", "closed", "removed"}
    if v not in allowed:
      raise ValueError(f"Status must be one of: {', '.join(sorted(allowed))}")
    return v

class UserStoryOut(BaseModel):
  id: UUID
  user_story_no: int
  sprint_id: UUID
  title: str
  description: str | None
  status: str
  priority: int | None
  created_at: datetime
  assignee_id: UUID | None

  class Config:
    from_attributes = True
