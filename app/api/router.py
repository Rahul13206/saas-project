from fastapi import APIRouter
from app.api.endpoints import auth, organizations, projects, tasks, time_tracking, analytics

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(organizations.router, prefix="/organizations", tags=["organizations"])
api_router.include_router(projects.router, prefix="/projects", tags=["projects"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
api_router.include_router(time_tracking.router, prefix="/time", tags=["time_tracking"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
