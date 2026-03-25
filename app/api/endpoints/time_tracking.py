from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from app.api import deps
from app.core.database import get_db
from app.models.user import User
from app.schemas.time_tracking import (
    TimeLogCreate, TimeLogUpdate, TimeLogResponse, TimeLogBase,
    WeeklyReportResponse, ProjectDetailedReportResponse, UserReportResponse
)
from app.services import time_tracking_service

router = APIRouter()

@router.post("/start", response_model=TimeLogResponse, status_code=status.HTTP_201_CREATED)
def start_timer(
    log_in: TimeLogCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Launch timer
    """
    return time_tracking_service.start_timer(db=db, user_id=current_user.id, time_log_in=log_in)

@router.post("/stop", response_model=TimeLogResponse, status_code=status.HTTP_200_OK)
def stop_timer(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Terminate isolated active timer constraint
    """
    return time_tracking_service.stop_timer(db=db, user_id=current_user.id)

@router.get("/active", response_model=Optional[TimeLogResponse], status_code=status.HTTP_200_OK)
def get_active_timer(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Pull running timer configs
    """
    return time_tracking_service.get_active_timer(db=db, user_id=current_user.id)

@router.get("/logs", response_model=List[TimeLogResponse], status_code=status.HTTP_200_OK)
def get_time_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Fetch paginated tracking bounds
    """
    return time_tracking_service.get_time_logs(db=db, user_id=current_user.id)

@router.get("/report/weekly", response_model=WeeklyReportResponse, status_code=status.HTTP_200_OK)
def get_weekly_report(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Analyze employee weekly velocity 
    """
    return time_tracking_service.get_weekly_report(db=db, user_id=current_user.id)
