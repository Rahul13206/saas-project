from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.api import deps
from app.core.database import get_db
from app.models.user import User
from app.schemas.analytics import (
    OrgOverviewResponse,
    ProjectAnalyticsResponse,
    EmployeePerformanceScore,
    ProductivityOverviewResponse,
    TimeAnalyticsResponse
)
from app.services import analytics_service

router = APIRouter()

@router.get("/overview", response_model=OrgOverviewResponse, status_code=status.HTTP_200_OK)
def get_org_overview(
    org_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Get Organization Overview analytics. Requires Admin or Manager roles.
    """
    return analytics_service.get_org_overview(db=db, org_id=org_id, user_id=current_user.id)

@router.get("/projects/{project_id}", response_model=ProjectAnalyticsResponse, status_code=status.HTTP_200_OK)
def get_project_analytics(
    project_id: UUID,
    org_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Get detailed analytics for a specific project. Requires Admin or Manager roles.
    """
    return analytics_service.get_project_analytics(db=db, org_id=org_id, project_id=project_id, user_id=current_user.id)

@router.get("/employees", response_model=List[EmployeePerformanceScore], status_code=status.HTTP_200_OK)
def get_employee_performance_scores(
    org_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Get calculated performance scores for all employees in the organization. Requires Admin or Manager roles.
    """
    return analytics_service.get_employee_performance_scores(db=db, org_id=org_id, user_id=current_user.id)

@router.get("/employees/{target_user_id}", response_model=EmployeePerformanceScore, status_code=status.HTTP_200_OK)
def get_individual_employee_analytics(
    target_user_id: UUID,
    org_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Get detailed analytics for a single specific employee. Requires Admin or Manager roles.
    """
    scores = analytics_service.get_employee_performance_scores(db=db, org_id=org_id, user_id=current_user.id)
    for score in scores:
        if str(score.user_id) == str(target_user_id):
            return score
    from fastapi import HTTPException
    raise HTTPException(status_code=404, detail="Employee not found in organization.")

@router.get("/productivity", response_model=ProductivityOverviewResponse, status_code=status.HTTP_200_OK)
def get_productivity_analysis(
    org_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Get daily productivity stats for the last 7 days and top performers. Requires Admin or Manager roles.
    """
    return analytics_service.get_productivity_analysis(db=db, org_id=org_id, user_id=current_user.id)

@router.get("/time", response_model=TimeAnalyticsResponse, status_code=status.HTTP_200_OK)
def get_time_analytics(
    org_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Get time analytics reporting hours logged per across all projects. Requires Admin or Manager roles.
    """
    return analytics_service.get_time_analytics(db=db, org_id=org_id, user_id=current_user.id)
