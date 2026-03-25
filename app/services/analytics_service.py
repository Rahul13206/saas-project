from datetime import datetime, timedelta
from typing import List
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, case, or_, and_, cast, Float

from app.models.organization import Organization, OrganizationMember, OrgRole
from app.models.project import Project, Task, ProjectStatus, TaskStatus
from app.models.time_tracking import TimeLog
from app.models.user import User
from app.schemas.analytics import (
    OrgOverviewResponse,
    ProjectAnalyticsResponse,
    TaskStatusCount,
    EmployeePerformanceScore,
    ProductivityOverviewResponse,
    DailyProductivity,
    EmployeeProductivityResponse,
    TimeAnalyticsResponse,
    ProjectTimeAnalytics
)

def _require_analytics_access(db: Session, org_id: str, user_id: str):
    member = db.query(OrganizationMember).filter(
        OrganizationMember.org_id == org_id,
        OrganizationMember.user_id == user_id,
        OrganizationMember.is_active == True
    ).first()
    if not member or member.role not in [OrgRole.admin, OrgRole.manager]:
        raise HTTPException(
            status_code=403, 
            detail="Analytics access requires Admin or Manager privileges."
        )

def get_org_overview(db: Session, org_id: str, user_id: str) -> OrgOverviewResponse:
    _require_analytics_access(db, org_id, user_id)
    
    total_projects = db.query(func.count(Project.id)).filter(Project.org_id == org_id).scalar() or 0
    total_members = db.query(func.count(OrganizationMember.id)).filter(
        OrganizationMember.org_id == org_id,
        OrganizationMember.is_active == True
    ).scalar() or 0
    active_projects_count = db.query(func.count(Project.id)).filter(
        Project.org_id == org_id,
        Project.status == ProjectStatus.active
    ).scalar() or 0
    
    # Calculate overall task completion rate via JOIN
    task_stats = db.query(
        func.count(Task.id).label('total'),
        func.sum(case((Task.status == TaskStatus.done, 1), else_=0)).label('done')
    ).join(Project, Task.project_id == Project.id).filter(
        Project.org_id == org_id
    ).first()
    
    total_tasks = task_stats.total if task_stats and task_stats.total else 0
    done_tasks = task_stats.done if task_stats and task_stats.done else 0
    
    completion_rate = (done_tasks / total_tasks * 100.0) if total_tasks > 0 else 0.0
    
    overdue_tasks = db.query(func.count(Task.id)).join(
        Project, Task.project_id == Project.id
    ).filter(
        Project.org_id == org_id,
        Task.deadline < datetime.utcnow(),
        Task.status != TaskStatus.done
    ).scalar() or 0
    
    top_performer_name = None
    scores = get_employee_performance_scores(db, org_id, user_id)
    if scores:
        top_performer_name = scores[0].full_name

    return OrgOverviewResponse(
        total_projects=total_projects,
        total_tasks=total_tasks,
        total_members=total_members,
        overall_completion_rate=round(completion_rate, 2),
        active_projects_count=active_projects_count,
        overdue_tasks_count=overdue_tasks,
        top_performer=top_performer_name
    )

def get_project_analytics(db: Session, org_id: str, project_id: str, user_id: str) -> ProjectAnalyticsResponse:
    _require_analytics_access(db, org_id, user_id)
    
    project = db.query(Project).filter(Project.id == project_id, Project.org_id == org_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found in this organization")
        
    status_distribution = db.query(
        Task.status, func.count(Task.id)
    ).filter(Task.project_id == project_id).group_by(Task.status).all()
    
    total_tasks = 0
    done_tasks = 0
    status_counts = []
    
    for status, count in status_distribution:
        total_tasks += count
        if status == TaskStatus.done:
            done_tasks += count
        status_counts.append(TaskStatusCount(status=status.value, count=count))
        
    completion_rate = (done_tasks / total_tasks * 100.0) if total_tasks > 0 else 0.0
    
    # Calculate overdue tasks for this project
    overdue_tasks_count = db.query(func.count(Task.id)).filter(
        Task.project_id == project_id,
        Task.deadline < datetime.utcnow(),
        Task.status != TaskStatus.done
    ).scalar() or 0
    
    # Calculate average completion time
    completed_tasks = db.query(Task.created_at, Task.updated_at).filter(
        Task.project_id == project_id,
        Task.status == TaskStatus.done
    ).all()
    
    total_days = sum((t.updated_at - t.created_at).total_seconds() / 86400.0 for t in completed_tasks)
    avg_completion_time = (total_days / len(completed_tasks)) if completed_tasks else 0.0
    
    # Calculate member contributions for done tasks
    contributions = db.query(Task.assigned_to, func.count(Task.id)).filter(
        Task.project_id == project_id,
        Task.status == TaskStatus.done,
        Task.assigned_to.isnot(None)
    ).group_by(Task.assigned_to).all()
    
    users_dict = {str(u.id): u.full_name or u.email for u in db.query(User).filter(User.id.in_([c[0] for c in contributions])).all()}
    member_contributions = {users_dict.get(str(c[0]), str(c[0])): c[1] for c in contributions}

    return ProjectAnalyticsResponse(
        project_id=project.id,
        name=project.name,
        task_completion_rate=round(completion_rate, 2),
        progress_percentage=round(completion_rate, 2),
        overdue_tasks_count=overdue_tasks_count,
        average_task_completion_time_in_days=round(avg_completion_time, 2),
        member_contributions=member_contributions,
        status_counts=status_counts
    )

def get_employee_performance_scores(db: Session, org_id: str, user_id: str) -> List[EmployeePerformanceScore]:
    _require_analytics_access(db, org_id, user_id)
    
    # Need to group by user for: tasks done, on time tasks, logged hours
    
    # 1. Members
    members = db.query(OrganizationMember).filter(
        OrganizationMember.org_id == org_id,
        OrganizationMember.is_active == True
    ).all()
    
    member_user_ids = [m.user_id for m in members]
    if not member_user_ids:
        return []

    # 2. Task stats per user (joined by project org_id implicitly by task assignments)
    task_stats = db.query(
        Task.assigned_to,
        func.sum(case((Task.status == TaskStatus.done, 1), else_=0)).label('completed'),
        func.sum(case(
            (and_(Task.status == TaskStatus.done, Task.updated_at <= Task.deadline), 1), 
            else_=0
        )).label('on_time')
    ).join(Project, Task.project_id == Project.id).filter(
        Project.org_id == org_id,
        Task.assigned_to.in_(member_user_ids)
    ).group_by(Task.assigned_to).all()

    stats_map = {row[0]: {'completed': row[1] or 0, 'on_time': row[2] or 0} for row in task_stats}
    
    # 3. Time logs per user
    time_stats = db.query(
        TimeLog.user_id,
        func.sum(TimeLog.duration_minutes).label('total_minutes')
    ).join(Task, TimeLog.task_id == Task.id).join(Project, Task.project_id == Project.id).filter(
        Project.org_id == org_id,
        TimeLog.user_id.in_(member_user_ids)
    ).group_by(TimeLog.user_id).all()
    
    time_map = {row[0]: (row[1] or 0.0) / 60.0 for row in time_stats}
    
    # Pre-fetch users for names/emails
    users = db.query(User).filter(User.id.in_(member_user_ids)).all()
    user_map = {u.id: u for u in users}
    
    # Normalizing hours (lets assume 160 hours is 10 max monthly score for baseline as per 0-10 request in notes, but it says hours logged this week normalized to 0-10 -> 40 hours standard)
    MAX_WEEKLY_HOURS = 40.0
    
    results = []
    for uid in member_user_ids:
        u = user_map.get(uid)
        
        # Get total assigned
        total_assigned = db.query(func.count(Task.id)).join(
            Project, Task.project_id == Project.id
        ).filter(
            Project.org_id == org_id,
            Task.assigned_to == uid
        ).scalar() or 0
        
        completed = stats_map.get(uid, {}).get('completed', 0)
        on_time = stats_map.get(uid, {}).get('on_time', 0)
        hours = time_map.get(uid, 0.0)
        
        hours_normalized = min((hours / MAX_WEEKLY_HOURS) * 10.0, 10.0)
        hours_score = hours_normalized * 2.0 # (Since 10 is max, multiple by 2 conceptually or just follow literal: hours normalized * 2 doesn't make it 20.. Oh wait: "hours logged this week normalized to 0-10) * 2". Let's do hours_normalized (0-10) / 10 * 20 = 0-20.
        
        tasks_completed_score = (completed / total_assigned * 40.0) if total_assigned > 0 else 0.0
        on_time_score = (on_time / completed * 40.0) if completed > 0 else 0.0
        h_score = (hours_normalized / 10.0) * 20.0
        
        score = tasks_completed_score + on_time_score + h_score
        
        if score >= 90:
            grade = "A"
        elif score >= 75:
            grade = "B"
        elif score >= 60:
            grade = "C"
        else:
            grade = "D"
            
        results.append(EmployeePerformanceScore(
            user_id=u.id,
            full_name=u.full_name or "Unknown",
            email=u.email,
            tasks_completed=completed,
            on_time_tasks=on_time,
            hours_logged=round(hours, 2),
            performance_score=round(score, 2),
            performance_grade=grade
        ))
        
    results.sort(key=lambda x: x.performance_score, reverse=True)
    return results

def get_productivity_analysis(db: Session, org_id: str, user_id: str) -> ProductivityOverviewResponse:
    _require_analytics_access(db, org_id, user_id)
    
    now = datetime.utcnow()
    thirty_days_ago = now - timedelta(days=30)
    
    daily_tasks = db.query(
        cast(Task.updated_at, db.Date).label('d'),
        func.count(Task.id).label('completed')
    ).join(Project, Task.project_id == Project.id).filter(
        Project.org_id == org_id,
        Task.status == TaskStatus.done,
        Task.updated_at >= thirty_days_ago
    ).group_by(cast(Task.updated_at, db.Date)).all()
    
    daily_map = {row[0].strftime('%Y-%m-%d'): row[1] for row in daily_tasks}
    
    daily_productivity = []
    for i in range(30):
        target_date = (thirty_days_ago + timedelta(days=i)).strftime('%Y-%m-%d')
        daily_productivity.append(DailyProductivity(
            date=target_date,
            tasks_completed=daily_map.get(target_date, 0)
        ))
        
    top_performers_q = db.query(
        Task.assigned_to,
        func.count(Task.id).label('completed')
    ).join(Project, Task.project_id == Project.id).filter(
        Project.org_id == org_id,
        Task.status == TaskStatus.done,
        Task.updated_at >= thirty_days_ago,
        Task.assigned_to.isnot(None)
    ).group_by(Task.assigned_to).order_by(func.count(Task.id).desc()).limit(5).all()
    
    performer_ids = [r[0] for r in top_performers_q]
    users_info = db.query(User).filter(User.id.in_(performer_ids)).all() if performer_ids else []
    u_dict = {u.id: u for u in users_info}
    
    top_performers = []
    for row in top_performers_q:
        u = u_dict.get(row[0])
        if u:
            top_performers.append(EmployeeProductivityResponse(
                user_id=u.id,
                full_name=u.full_name or "Unknown",
                total_completed_this_week=row[1]
            ))
            
    return ProductivityOverviewResponse(
        last_30_days=daily_productivity,
        top_performers=top_performers
    )

def get_time_analytics(db: Session, org_id: str, user_id: str) -> TimeAnalyticsResponse:
    _require_analytics_access(db, org_id, user_id)
    
    # 1. Total hours logged per project
    # 2. Average hours per task inside that project
    
    project_stats = db.query(
        Project.id,
        Project.name,
        func.sum(TimeLog.duration_minutes).label('total_minutes'),
        func.count(func.distinct(Task.id)).label('total_tasks') # Number of distinct tasks that have time logs
    ).outerjoin(Task, Task.project_id == Project.id)\
     .outerjoin(TimeLog, TimeLog.task_id == Task.id)\
     .filter(Project.org_id == org_id)\
     .group_by(Project.id, Project.name).all()
     
    projects_time = []
    for row in project_stats:
        total_hours = (row.total_minutes or 0.0) / 60.0
        tasks_with_logs = row.total_tasks or 0
        
        avg_hours = (total_hours / tasks_with_logs) if tasks_with_logs > 0 else 0.0
        
        projects_time.append(ProjectTimeAnalytics(
            project_id=row.id,
            project_name=row.name,
            total_hours_logged=round(total_hours, 2),
            average_hours_per_task=round(avg_hours, 2)
        ))
        
    return TimeAnalyticsResponse(projects_time=projects_time)
