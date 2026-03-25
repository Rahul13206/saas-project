from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery_app = Celery(
    "worker",
    broker="redis://redis:6379/0",
    backend="redis://redis:6379/0"
)

celery_app.conf.task_routes = {"app.tasks.*": "main-queue"}

# Configuration for Celery Beat scheduled tasks
celery_app.conf.beat_schedule = {
    "send-hourly-deadline-reminders": {
        "task": "app.tasks.email_tasks.send_hourly_deadline_reminders",
        "schedule": crontab(minute=0), # Run at the top of every hour
    },
    "send-weekly-summary": {
        "task": "app.tasks.email_tasks.send_weekly_summary_email",
        "schedule": crontab(day_of_week=1, hour=9, minute=0), # Monday at 9:00 AM UTC
    }
}

celery_app.conf.timezone = 'UTC'
