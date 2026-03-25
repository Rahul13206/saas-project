import os
import shutil
from typing import List, Optional
from uuid import UUID
from fastapi import HTTPException, status, UploadFile
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.project import Project, Task, ProjectStatus, TaskStatus, TaskPriority
from app.models.organization import Organization, OrgRole
from app.models.user import User
from app.models.task_history import TaskHistory
from app.schemas.project import ProjectCreate, ProjectUpdate, TaskCreate, TaskUpdate, TaskStatusUpdate
from app.services.organization_service import get_org_member, check_org_admin
from app.tasks.email_tasks import (
    send_task_assigned_email,
    send_task_done_email,
    send_project_completed_email
)

UPLOAD_DIR = "uploads"

# --- Project Services ---
def check_project_access(db: Session, project_id: str, user_id: str) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    member = get_org_member(db, project.org_id, user_id)
    if not member:
        raise HTTPException(status_code=403, detail="Not enough permissions to access this project")
        
    return project

def create_project(db: Session, org_id: str, user_id: str, project_in: ProjectCreate) -> Project:
    # Verify user is member of org
    member = get_org_member(db, org_id, user_id)
    if not member:
        raise HTTPException(status_code=403, detail="Not a member of this organization")
        
    db_project = Project(
        org_id=org_id,
        name=project_in.name,
        description=project_in.description,
        status=project_in.status,
        created_by=user_id,
        start_date=project_in.start_date,
        end_date=project_in.end_date
    )
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project

def get_projects(db: Session, org_id: str, user_id: str, status: Optional[str] = None) -> List[Project]:
    # Verify membership
    member = get_org_member(db, org_id, user_id)
    if not member:
        raise HTTPException(status_code=403, detail="Not a member of this organization")
        
    query = db.query(Project).filter(Project.org_id == org_id)
    if status:
        query = query.filter(Project.status == status)
    return query.all()

def get_project(db: Session, project_id: str, user_id: str) -> Project:
    return check_project_access(db, project_id, user_id)

def get_project_with_stats(db: Session, project_id: str, user_id: str):
    project = check_project_access(db, project_id, user_id)
    task_count = db.query(func.count(Task.id)).filter(Task.project_id == project_id).scalar()
    # We duck-type for Pydantic
    project.task_count = task_count
    return project

def update_project(db: Session, project_id: str, user_id: str, project_in: ProjectUpdate) -> Project:
    project = check_project_access(db, project_id, user_id)
    
    # Check if admin or manager logic if we want stricter roles, currently any member can access
    # But usually updating is reserved. Let's allow owners/admins/managers logic based on requirements
    member = get_org_member(db, project.org_id, user_id)
    if member.role not in [OrgRole.admin, OrgRole.manager]:
        raise HTTPException(status_code=403, detail="Requires Admin or Manager role to update projects")
        
    original_status = project.status
    for field, value in project_in.dict(exclude_unset=True).items():
        setattr(project, field, value)
        
    db.commit()
    db.refresh(project)
    
    if original_status != ProjectStatus.completed and project.status == ProjectStatus.completed:
        creator_user = db.query(User).filter(User.id == project.created_by).first()
        if creator_user:
            send_project_completed_email.delay(
                user_email=creator_user.email,
                full_name=creator_user.full_name,
                project_name=project.name
            )
            
    return project

def delete_project(db: Session, project_id: str, user_id: str):
    project = check_project_access(db, project_id, user_id)
    member = get_org_member(db, project.org_id, user_id)
    if member.role not in [OrgRole.admin, OrgRole.manager]:
        raise HTTPException(status_code=403, detail="Requires Admin or Manager role to delete projects")
        
    # Prevent deletion if active tasks exist
    active_tasks = db.query(Task).filter(
        Task.project_id == project_id,
        Task.status != TaskStatus.done
    ).count()
    if active_tasks > 0:
        raise HTTPException(status_code=400, detail="Cannot delete project with active tasks.")
        
    db.delete(project)
    db.commit()


# --- Task Services ---
def create_task(db: Session, project_id: str, user_id: str, task_in: TaskCreate) -> Task:
    project = check_project_access(db, project_id, user_id)
    
    # Assignee validation
    if task_in.assigned_to:
        assignee_member = get_org_member(db, project.org_id, task_in.assigned_to)
        if not assignee_member:
            raise HTTPException(status_code=400, detail="Assigned user is not in the organization")

    db_task = Task(
        project_id=project_id,
        title=task_in.title,
        description=task_in.description,
        assigned_to=task_in.assigned_to,
        created_by=user_id,
        status=task_in.status,
        priority=task_in.priority,
        deadline=task_in.deadline
    )
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    
    # Save Initial History
    history = TaskHistory(
        task_id=db_task.id,
        changed_by=user_id,
        old_status=None,
        new_status=db_task.status
    )
    db.add(history)
    db.commit()
    
    # Trigger Celery email on assignment
    if task_in.assigned_to:
        assignee_user = assignee_member.user # Relation accessed implicitly
        creator_user = db.query(User).filter(User.id == user_id).first()
        send_task_assigned_email.delay(
            user_email=assignee_user.email,
            full_name=assignee_user.full_name,
            task_title=db_task.title,
            project_name=project.name,
            deadline=str(db_task.deadline) if db_task.deadline else "None",
            assigner_name=creator_user.full_name or "A colleague"
        )
        
    return db_task

def get_tasks(
    db: Session, 
    project_id: str, 
    user_id: str, 
    status: Optional[str] = None, 
    priority: Optional[str] = None, 
    assigned_to: Optional[str] = None,
    is_overdue: Optional[bool] = None,
    deadline_start: Optional[datetime] = None,
    deadline_end: Optional[datetime] = None,
    sort_by: Optional[str] = None
) -> List[Task]:
    project = check_project_access(db, project_id, user_id)
    
    query = db.query(Task).filter(Task.project_id == project_id)
    if status:
        query = query.filter(Task.status == status)
    if priority:
        query = query.filter(Task.priority == priority)
    if assigned_to:
        query = query.filter(Task.assigned_to == assigned_to)
        
    if is_overdue is not None:
        from datetime import datetime
        now = datetime.utcnow()
        if is_overdue:
            query = query.filter(Task.deadline < now, Task.status != TaskStatus.done)
        else:
            query = query.filter((Task.deadline >= now) | (Task.deadline == None) | (Task.status == TaskStatus.done))
            
    if deadline_start:
        query = query.filter(Task.deadline >= deadline_start)
    if deadline_end:
        query = query.filter(Task.deadline <= deadline_end)
        
    if sort_by == 'deadline':
        query = query.order_by(Task.deadline.asc().nullslast())
    elif sort_by == '-deadline':
        query = query.order_by(Task.deadline.desc().nullslast())
    elif sort_by == 'priority':
        query = query.order_by(Task.priority.asc())
    elif sort_by == '-created_at':
        query = query.order_by(Task.created_at.desc())
        
    return query.all()

def get_task(db: Session, task_id: str, user_id: str) -> Task:
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
        
    # Check access via project
    check_project_access(db, task.project_id, user_id)
    return task

def update_task(db: Session, task_id: str, user_id: str, task_in: TaskUpdate) -> Task:
    task = get_task(db, task_id, user_id)
    project = db.query(Project).filter(Project.id == task.project_id).first()
    
    original_assignee = task.assigned_to
    original_status = task.status
    assignee_member = None
    
    if task_in.assigned_to:
        assignee_member = get_org_member(db, project.org_id, task_in.assigned_to)
        if not assignee_member:
            raise HTTPException(status_code=400, detail="Assigned user is not in the organization")
            
    for field, value in task_in.dict(exclude_unset=True).items():
        setattr(task, field, value)
        
    db.commit()
    db.refresh(task)
    
    if original_status != task.status:
        history = TaskHistory(
            task_id=task.id,
            changed_by=user_id,
            old_status=original_status,
            new_status=task.status
        )
        db.add(history)
        db.commit()
    
    # Notify if assignee changes
    if task_in.assigned_to and task.assigned_to != original_assignee and assignee_member is not None:
        assignee_user = assignee_member.user
        updater_user = db.query(User).filter(User.id == user_id).first()
        send_task_assigned_email.delay(
            user_email=assignee_user.email,
            full_name=assignee_user.full_name,
            task_title=task.title,
            project_name=project.name,
            deadline=str(task.deadline) if task.deadline else "None",
            assigner_name=updater_user.full_name or "A colleague"
        )
        
    return task

def update_task_status(db: Session, task_id: str, user_id: str, status_in: TaskStatusUpdate) -> Task:
    task = get_task(db, task_id, user_id)
    original_status = task.status
    
    if original_status == status_in.status:
        return task
        
    task.status = status_in.status
    db.commit()
    db.refresh(task)
    
    history = TaskHistory(
        task_id=task.id,
        changed_by=user_id,
        old_status=original_status,
        new_status=task.status
    )
    db.add(history)
    db.commit()
    
    if original_status != TaskStatus.done and task.status == TaskStatus.done:
        assignee_user = task.assignee
        project = task.project
        if assignee_user:
            send_task_done_email.delay(
                user_email=assignee_user.email,
                full_name=assignee_user.full_name,
                task_title=task.title,
                project_name=project.name
            )
            
    return task

def get_task_history(db: Session, task_id: str, user_id: str) -> List[TaskHistory]:
    task = get_task(db, task_id, user_id)
    return db.query(TaskHistory).filter(TaskHistory.task_id == task_id).order_by(TaskHistory.changed_at.desc()).all()

def delete_task(db: Session, task_id: str, user_id: str):
    task = get_task(db, task_id, user_id)
    db.delete(task)
    db.commit()

async def upload_task_file(db: Session, task_id: str, user_id: str, file: UploadFile) -> Task:
    task = get_task(db, task_id, user_id)
    
    # 10MB limit enforcement
    max_size = 10 * 1024 * 1024
    
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    
    filename = f"{task_id}_{file.filename}"
    file_path = os.path.join(UPLOAD_DIR, filename)
    
    content = await file.read()
    if len(content) > max_size:
        raise HTTPException(status_code=413, detail="File too large. Max size is 10MB.")
        
    with open(file_path, "wb") as f:
        f.write(content)
        
    file_url = f"/uploads/{filename}"
    task.file_url = file_url
    
    db.commit()
    db.refresh(task)
    return task
