from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.api import deps
from app.core.database import get_db
from app.models.user import User
from app.models.project import ProjectStatus
from app.schemas.project import ProjectResponse, ProjectCreate, ProjectUpdate, ProjectResponseWithStats
from app.services import project_service

router = APIRouter()

@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    org_id: UUID,
    project_in: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Create a new project in an organization.
    """
    return project_service.create_project(db=db, org_id=org_id, user_id=current_user.id, project_in=project_in)

@router.get("/", response_model=List[ProjectResponse], status_code=status.HTTP_200_OK)
def list_projects(
    org_id: UUID,
    status: Optional[ProjectStatus] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    List all projects in an organization.
    """
    return project_service.get_projects(db=db, org_id=org_id, user_id=current_user.id, status=status)

@router.get("/{id}", response_model=ProjectResponseWithStats, status_code=status.HTTP_200_OK)
def get_project(
    id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Get project details with task count.
    """
    return project_service.get_project_with_stats(db=db, project_id=id, user_id=current_user.id)

@router.put("/{id}", response_model=ProjectResponse, status_code=status.HTTP_200_OK)
def update_project(
    id: UUID,
    project_in: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Update a project details.
    """
    return project_service.update_project(db=db, project_id=id, user_id=current_user.id, project_in=project_in)

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Delete a project. Admin/Manager only.
    """
    project_service.delete_project(db=db, project_id=id, user_id=current_user.id)
    return None
