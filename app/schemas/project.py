from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from app.models.project import ProjectStatus, TaskStatus, TaskPriority
from app.schemas.user import User

# --- Project Schemas ---
class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    status: ProjectStatus = ProjectStatus.active
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class ProjectCreate(ProjectBase):
    pass

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[ProjectStatus] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class ProjectInDBBase(ProjectBase):
    id: UUID
    org_id: UUID
    created_by: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class ProjectResponse(ProjectInDBBase):
    progress_percentage: float = 0.0

class ProjectResponseWithStats(ProjectResponse):
    task_count: int = 0

# --- Task Schemas ---
class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.todo
    priority: TaskPriority = TaskPriority.medium
    deadline: Optional[datetime] = None
    assigned_to: Optional[UUID] = None

class TaskCreate(TaskBase):
    # project_id will be extracted from path or body, depending on routing
    pass

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    deadline: Optional[datetime] = None
    assigned_to: Optional[UUID] = None

class TaskStatusUpdate(BaseModel):
    status: TaskStatus

class TaskInDBBase(TaskBase):
    id: UUID
    project_id: UUID
    created_by: UUID
    file_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class TaskResponse(TaskInDBBase):
    is_overdue: bool = False

class TaskHistoryResponse(BaseModel):
    id: UUID
    task_id: UUID
    changed_by: Optional[UUID] = None
    old_status: Optional[TaskStatus] = None
    new_status: TaskStatus
    changed_at: datetime

    class Config:
        from_attributes = True
