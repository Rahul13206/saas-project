from datetime import datetime, timedelta
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, cast, Date
from fastapi import HTTPException, status

from app.models.time_tracking import TimeLog
from app.models.project import Task, Project
from app.schemas.time_tracking import (
    TimeLogCreate,
    TimeLogUpdate,
    WeeklyReportResponse,
    DailyReport,
    ProjectReportResponse,
    MonthlyReportResponse,
    ProjectDetailedReportResponse,
    TaskTimeReport,
    UserReportResponse,
    TimeLogResponse
)
from app.models.user import User
from app.models.organization import OrganizationMember, OrgRole

def start_timer(db: Session, user_id: str, time_log_in: TimeLogCreate) -> TimeLog:
    # 1. Check if the task exists and is assinged to user
    task = db.query(Task).filter(Task.id == time_log_in.task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
        
    if str(task.assigned_to) != str(user_id):
        raise HTTPException(status_code=403, detail="Cannot track time on a task not assigned to you")
        
    from app.models.project import TaskStatus
    if task.status == TaskStatus.done:
        raise HTTPException(status_code=400, detail="Cannot track time on completed tasks")

    # 2. Check if user already has an active timer and stop it
    active_timer = db.query(TimeLog).filter(
        TimeLog.user_id == user_id,
        TimeLog.end_time.is_(None)
    ).first()
    
    if active_timer:
        raise HTTPException(status_code=400, detail="An active timer already exists")
        
    # Create the timer
    db_obj = TimeLog(
        user_id=user_id,
        task_id=time_log_in.task_id,
        notes=time_log_in.notes,
        start_time=datetime.utcnow()
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj

def stop_timer(db: Session, user_id: str) -> TimeLog:
    active_timer = db.query(TimeLog).filter(
        TimeLog.user_id == user_id,
        TimeLog.end_time.is_(None)
    ).first()
    
    if not active_timer:
        raise HTTPException(status_code=400, detail="No active timer found.")
        
    active_timer.end_time = datetime.utcnow()
    
    # Calculate duration
    duration = active_timer.end_time - active_timer.start_time
    active_timer.duration_minutes = duration.total_seconds() / 60.0
    
    db.commit()
    db.refresh(active_timer)
    return active_timer

def get_active_timer(db: Session, user_id: str) -> Optional[TimeLogResponse]:
    timer = db.query(TimeLog).filter(
        TimeLog.user_id == user_id,
        TimeLog.end_time.is_(None)
    ).first()
    
    if not timer:
        return None
        
    response = TimeLogResponse.from_orm(timer)
    duration = datetime.utcnow() - timer.start_time
    response.current_duration_minutes = round(duration.total_seconds() / 60.0, 2)
    return response

def get_time_logs(
    db: Session, 
    user_id: str, 
    start_date: Optional[datetime] = None, 
    end_date: Optional[datetime] = None
) -> List[TimeLog]:
    query = db.query(TimeLog).filter(TimeLog.user_id == user_id)
    if start_date:
        query = query.filter(TimeLog.start_time >= start_date)
    if end_date:
        query = query.filter(TimeLog.start_time <= end_date)
    return query.order_by(TimeLog.start_time.desc()).all()

def get_task_time_logs(db: Session, user_id: str, task_id: str) -> List[TimeLog]:
    return db.query(TimeLog).filter(
        TimeLog.user_id == user_id,
        TimeLog.task_id == task_id
    ).order_by(TimeLog.start_time.desc()).all()

def get_weekly_report(db: Session, user_id: str) -> WeeklyReportResponse:
    now = datetime.utcnow()
    start_of_week = now - timedelta(days=now.weekday())
    start_of_week = start_of_week.replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_week = start_of_week + timedelta(days=6, hours=23, minutes=59, seconds=59)
    
    # Needs to process logs completed in the current week
    logs = db.query(TimeLog).filter(
        TimeLog.user_id == user_id,
        TimeLog.start_time >= start_of_week,
        TimeLog.start_time <= end_of_week,
        TimeLog.end_time.isnot(None) # Only completed logs
    ).all()
    
    daily_totals = {}
    for i in range(7):
        day = (start_of_week + timedelta(days=i)).strftime('%Y-%m-%d')
        daily_totals[day] = 0.0
        
    for log in logs:
        day_str = log.start_time.strftime('%Y-%m-%d')
        if day_str in daily_totals:
            daily_totals[day_str] += log.duration_minutes or 0.0
            
    breakdown = []
    total_week_minutes = 0.0
    for day, minutes in daily_totals.items():
        total_week_minutes += minutes
        breakdown.append(DailyReport(
            date=day,
            total_minutes=round(minutes, 2),
            total_hours=round(minutes / 60.0, 2)
        ))
        
    return WeeklyReportResponse(
        week_start=start_of_week.strftime('%Y-%m-%d'),
        week_end=end_of_week.strftime('%Y-%m-%d'),
        total_minutes=round(total_week_minutes, 2),
        total_hours=round(total_week_minutes / 60.0, 2),
        daily_breakdown=breakdown
    )

def get_monthly_report(db: Session, user_id: str) -> MonthlyReportResponse:
    now = datetime.utcnow()
    # Support for simple 30 days or calendar month. We'll do current calendar month.
    start_of_month = datetime(now.year, now.month, 1)
    
    # Calculate next month to get the end of current month
    if now.month == 12:
        next_month = datetime(now.year + 1, 1, 1)
    else:
        next_month = datetime(now.year, now.month + 1, 1)
        
    end_of_month = next_month - timedelta(seconds=1)
    
    logs = db.query(TimeLog).filter(
        TimeLog.user_id == user_id,
        TimeLog.start_time >= start_of_month,
        TimeLog.start_time <= end_of_month,
        TimeLog.end_time.isnot(None)
    ).all()
    
    daily_totals = {}
    total_days = (end_of_month - start_of_month).days + 1
    for i in range(total_days):
        day = (start_of_month + timedelta(days=i)).strftime('%Y-%m-%d')
        daily_totals[day] = 0.0
        
    for log in logs:
        day_str = log.start_time.strftime('%Y-%m-%d')
        if day_str in daily_totals:
            daily_totals[day_str] += log.duration_minutes or 0.0
            
    breakdown = []
    total_month_minutes = 0.0
    for day, minutes in daily_totals.items():
        total_month_minutes += minutes
        breakdown.append(DailyReport(
            date=day,
            total_minutes=round(minutes, 2),
            total_hours=round(minutes / 60.0, 2)
        ))
        
    return MonthlyReportResponse(
        month_start=start_of_month.strftime('%Y-%m-%d'),
        month_end=end_of_month.strftime('%Y-%m-%d'),
        total_minutes=round(total_month_minutes, 2),
        total_hours=round(total_month_minutes / 60.0, 2),
        daily_breakdown=breakdown
    )

def get_project_report(db: Session, user_id: str, project_id: str) -> ProjectDetailedReportResponse:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    tasks = db.query(Task).filter(Task.project_id == project_id).all()
    task_ids = [t.id for t in tasks]
    
    if not task_ids:
        return ProjectDetailedReportResponse(
            project_id=project.id,
            project_name=project.name,
            total_minutes=0.0,
            total_hours=0.0,
            tasks=[]
        )
        
    logs = db.query(TimeLog).filter(
        TimeLog.user_id == user_id,
        TimeLog.task_id.in_(task_ids)
    ).all()
    
    task_map = {t.id: t.title for t in tasks}
    task_time_map = {tid: 0.0 for tid in task_map.keys()}
    
    for log in logs:
        task_time_map[log.task_id] += log.duration_minutes or 0.0
        
    total_minutes = sum(task_time_map.values())
    task_reports = []
    
    for tid, minutes in task_time_map.items():
        task_reports.append(TaskTimeReport(
            task_id=tid,
            task_title=task_map[tid],
            total_minutes=round(minutes, 2),
            total_hours=round(minutes / 60.0, 2)
        ))
        
    return ProjectDetailedReportResponse(
        project_id=project.id,
        project_name=project.name,
        total_minutes=round(total_minutes, 2),
        total_hours=round(total_minutes / 60.0, 2),
        tasks=task_reports
    )

def get_user_report(db: Session, request_user_id: str, target_user_id: str, org_id: str) -> UserReportResponse:
    # Verify manager access 
    member = db.query(OrganizationMember).filter(
        OrganizationMember.org_id == org_id,
        OrganizationMember.user_id == request_user_id,
        OrganizationMember.is_active == True
    ).first()
    
    if not member or member.role not in [OrgRole.admin, OrgRole.manager]:
        raise HTTPException(status_code=403, detail="Manager access required")
        
    target_user = db.query(User).filter(User.id == target_user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Target user not found")
        
    # Get total per project for this user in this org
    project_logs = db.query(Project.id, Project.name, func.sum(TimeLog.duration_minutes).label('total')).join(
        Task, Task.project_id == Project.id
    ).join(
        TimeLog, TimeLog.task_id == Task.id
    ).filter(
        Project.org_id == org_id,
        TimeLog.user_id == target_user_id
    ).group_by(Project.id, Project.name).all()
    
    projects_report = []
    grand_total_minutes = 0.0
    
    for pid, pname, total in project_logs:
        mins = total or 0.0
        grand_total_minutes += mins
        projects_report.append(ProjectReportResponse(
            project_id=pid,
            project_name=pname,
            total_minutes=round(mins, 2),
            total_hours=round(mins / 60.0, 2)
        ))
        
    return UserReportResponse(
        user_id=target_user_id,
        full_name=target_user.full_name or target_user.email,
        total_minutes=round(grand_total_minutes, 2),
        total_hours=round(grand_total_minutes / 60.0, 2),
        projects=projects_report
    )

def update_time_log(db: Session, log_id: str, user_id: str, log_in: TimeLogUpdate) -> TimeLog:
    log = db.query(TimeLog).filter(TimeLog.id == log_id, TimeLog.user_id == user_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Time log not found")
        
    if log.end_time and (datetime.utcnow() - log.end_time) > timedelta(hours=24):
        raise HTTPException(status_code=400, detail="Cannot edit a time log that ended more than 24 hours ago")
        
    if log_in.notes is not None:
        log.notes = log_in.notes
        
    db.commit()
    db.refresh(log)
    return log

def delete_time_log(db: Session, log_id: str, user_id: str):
    log = db.query(TimeLog).filter(TimeLog.id == log_id, TimeLog.user_id == user_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Time log not found")
        
    if log.end_time and (datetime.utcnow() - log.end_time) > timedelta(hours=24):
        raise HTTPException(status_code=400, detail="Cannot delete a time log that ended more than 24 hours ago")
        
    db.delete(log)
    db.commit()
