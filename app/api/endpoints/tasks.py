from typing import List, Optional
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, status, UploadFile, File
from sqlalchemy.orm import Session

from app.api import deps
from app.core.database import get_db
from app.models.user import User
from app.models.project import TaskStatus, TaskPriority
from app.schemas.project import TaskResponse, TaskCreate, TaskUpdate, TaskStatusUpdate, TaskHistoryResponse
from app.services import project_service

router = APIRouter()

@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    project_id: UUID,
    task_in: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    return project_service.create_task(db=db, project_id=project_id, user_id=current_user.id, task_in=task_in)

@router.get("/", response_model=List[TaskResponse], status_code=status.HTTP_200_OK)
def get_tasks(
    project_id: UUID,
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    assigned_to: Optional[UUID] = None,
    is_overdue: Optional[bool] = None,
    deadline_start: Optional[datetime] = None,
    deadline_end: Optional[datetime] = None,
    sort_by: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    return project_service.get_tasks(
        db=db, 
        project_id=project_id, 
        user_id=current_user.id, 
        status=status, 
        priority=priority, 
        assigned_to=assigned_to,
        is_overdue=is_overdue,
        deadline_start=deadline_start,
        deadline_end=deadline_end,
        sort_by=sort_by
    )

@router.get("/{id}", response_model=TaskResponse, status_code=status.HTTP_200_OK)
def get_task(
    id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    return project_service.get_task(db=db, task_id=id, user_id=current_user.id)

@router.put("/{id}", response_model=TaskResponse, status_code=status.HTTP_200_OK)
def update_task(
    id: UUID,
    task_in: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    return project_service.update_task(db=db, task_id=id, user_id=current_user.id, task_in=task_in)

@router.patch("/{id}/status", response_model=TaskResponse, status_code=status.HTTP_200_OK)
def update_task_status(
    id: UUID,
    status_in: TaskStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    return project_service.update_task_status(db=db, task_id=id, user_id=current_user.id, status_in=status_in)

@router.get("/{id}/history", response_model=List[TaskHistoryResponse], status_code=status.HTTP_200_OK)
def get_task_history(
    id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    return project_service.get_task_history(db=db, task_id=id, user_id=current_user.id)

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    project_service.delete_task(db=db, task_id=id, user_id=current_user.id)
    return None

@router.post("/{id}/upload", response_model=TaskResponse, status_code=status.HTTP_200_OK)
async def upload_task_file(
    id: UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    return await project_service.upload_task_file(db=db, task_id=id, user_id=current_user.id, file=file)
