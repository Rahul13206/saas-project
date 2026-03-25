from pydantic import BaseModel
from typing import List, Optional
from uuid import UUID

class OrgOverviewResponse(BaseModel):
    total_projects: int
    total_tasks: int
    total_members: int
    overall_completion_rate: float
    active_projects_count: int
    overdue_tasks_count: int = 0
    top_performer: Optional[str] = None

class TaskStatusCount(BaseModel):
    status: str
    count: int

class ProjectAnalyticsResponse(BaseModel):
    project_id: UUID
    name: str
    task_completion_rate: float
    progress_percentage: float
    overdue_tasks_count: int = 0
    average_task_completion_time_in_days: float = 0.0
    member_contributions: dict[str, int] = {}
    status_counts: List[TaskStatusCount]

class EmployeePerformanceScore(BaseModel):
    user_id: UUID
    full_name: str
    email: str
    tasks_completed: int
    on_time_tasks: int
    hours_logged: float
    performance_score: float
    performance_grade: str = "Unknown"

class DailyProductivity(BaseModel):
    date: str
    tasks_completed: int

class EmployeeProductivityResponse(BaseModel):
    user_id: UUID
    full_name: str
    total_completed_this_week: int

class ProductivityOverviewResponse(BaseModel):
    last_30_days: List[DailyProductivity]
    top_performers: List[EmployeeProductivityResponse]

class ProjectTimeAnalytics(BaseModel):
    project_id: UUID
    project_name: str
    total_hours_logged: float
    average_hours_per_task: float

class TimeAnalyticsResponse(BaseModel):
    projects_time: List[ProjectTimeAnalytics]
