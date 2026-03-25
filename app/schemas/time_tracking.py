from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
from datetime import datetime

class TimeLogBase(BaseModel):
    task_id: UUID
    notes: Optional[str] = None

class TimeLogCreate(TimeLogBase):
    pass

class TimeLogUpdate(BaseModel):
    notes: Optional[str] = None

class TimeLogInDBBase(TimeLogBase):
    id: UUID
    user_id: UUID
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_minutes: Optional[float] = None
    created_at: datetime

    class Config:
        from_attributes = True

class TimeLogResponse(TimeLogInDBBase):
    current_duration_minutes: Optional[float] = None

class DailyReport(BaseModel):
    date: str
    total_minutes: float
    total_hours: float

class WeeklyReportResponse(BaseModel):
    week_start: str
    week_end: str
    total_minutes: float
    total_hours: float
    daily_breakdown: List[DailyReport]

class ProjectReportResponse(BaseModel):
    project_id: UUID
    project_name: str
    total_minutes: float
    total_hours: float

class MonthlyReportResponse(BaseModel):
    month_start: str
    month_end: str
    total_minutes: float
    total_hours: float
    daily_breakdown: List[DailyReport]

class TaskTimeReport(BaseModel):
    task_id: UUID
    task_title: str
    total_minutes: float
    total_hours: float

class ProjectDetailedReportResponse(ProjectReportResponse):
    tasks: List[TaskTimeReport]

class UserReportResponse(BaseModel):
    user_id: UUID
    full_name: str
    total_minutes: float
    total_hours: float
    projects: List[ProjectReportResponse]
