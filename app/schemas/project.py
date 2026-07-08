from pydantic import BaseModel, field_validator
from uuid import UUID

class ProjectCreate(BaseModel):
  name: str
  description: str | None = None

  @field_validator("name", mode="before")
  @classmethod
  def validate_name(cls, v):
    if not isinstance(v, str) or not v.strip():
      raise ValueError("Project name cannot be empty")
    return v.strip()

class ProjectUpdate(BaseModel):
  name: str | None = None
  description: str | None = None

  @field_validator("name", mode="before")
  @classmethod
  def validate_name(cls, v):
    if v is None:
      return v
    if not isinstance(v, str) or not v.strip():
      raise ValueError("Project name cannot be empty")
    return v.strip()

class ProjectOut(BaseModel):
  id: UUID
  name: str
  description: str | None
  
  class Config:
    from_attributes = True