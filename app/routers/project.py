from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.project import Project
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectOut

router = APIRouter(
  prefix="/projects",
  tags=["projects"],
  dependencies=[Depends(get_current_user)],
)

@router.post("/", response_model=ProjectOut)
async def create_project(
  data: ProjectCreate,
  current_user: User = Depends(get_current_user),
  db: AsyncSession = Depends(get_db),
):
  project = Project(**data.model_dump(), created_by=str(current_user.id))
  db.add(project)
  await db.commit()
  await db.refresh(project)
  return project

@router.get("/", response_model=list[ProjectOut])
async def get_projects(db: AsyncSession = Depends(get_db)):
  result = await db.execute(select(Project))
  projects = result.scalars().all()
  return projects

@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(project_id: str, db: AsyncSession = Depends(get_db)):
  result = await db.execute(select(Project).where(Project.id == project_id))
  project = result.scalar_one_or_none()
  if not project:
    raise HTTPException(status_code=404, detail="Project not found")
  return project


@router.put("/{project_id}", response_model=ProjectOut)
async def update_project(
  project_id: str,
  data: ProjectUpdate,
  db: AsyncSession = Depends(get_db),
):
  result = await db.execute(select(Project).where(Project.id == project_id))
  project = result.scalar_one_or_none()
  if not project:
    raise HTTPException(status_code=404, detail="Project not found")
  update_data = data.model_dump(exclude_unset=True)
  for field, value in update_data.items():
    setattr(project, field, value)
  await db.commit()
  await db.refresh(project)
  return project


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: str, db: AsyncSession = Depends(get_db)):
  result = await db.execute(select(Project).where(Project.id == project_id))
  project = result.scalar_one_or_none()
  if not project:
    raise HTTPException(status_code=404, detail="Project not found")
  await db.delete(project)
  await db.commit()