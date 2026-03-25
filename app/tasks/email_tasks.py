import logging
from datetime import datetime, timedelta
from app.tasks.celery_app import celery_app
from app.utils.email import send_email
from app.core.config import settings

logger = logging.getLogger(__name__)

def get_base_html(title: str, content_html: str) -> str:
    return f"""
    <!DOCTYPE html>
    <html>
    <body style="margin: 0; padding: 0; font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; background-color: #f4f7fa;">
        <div style="max-width: 600px; margin: 0 auto; background-color: #ffffff; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
            <div style="background-color: #0056b3; padding: 20px; text-align: center;">
                <h1 style="color: #ffffff; margin: 0; font-size: 24px;">{settings.PROJECT_NAME}</h1>
            </div>
            <div style="padding: 30px; color: #333333; line-height: 1.6;">
                {content_html}
            </div>
            <div style="background-color: #f8f9fa; padding: 20px; text-align: center; font-size: 12px; color: #6c757d; border-top: 1px solid #e9ecef;">
                <p style="margin: 0 0 10px 0;">&copy; {datetime.utcnow().year} {settings.PROJECT_NAME}. All rights reserved.</p>
                <p style="margin: 0;">You are receiving this email because you are registered on {settings.PROJECT_NAME}.</p>
                <p style="margin: 5px 0 0 0;"><a href="{settings.FRONTEND_URL}/settings/notifications" style="color: #0056b3; text-decoration: none;">Manage Notification Preferences</a> | <a href="#" style="color: #0056b3; text-decoration: none;">Unsubscribe</a></p>
            </div>
        </div>
    </body>
    </html>
    """

@celery_app.task(name="app.tasks.email_tasks.send_welcome_email")
def send_welcome_email(user_email: str, full_name: str):
    name = full_name or "there"
    subject = f"Welcome to {settings.PROJECT_NAME}!"
    content = f"""
        <h2 style="color: #2c3e50; margin-top: 0;">Welcome, {name}!</h2>
        <p>We are thrilled to have you on board. Start creating projects, organizing tasks, and tracking time seamlessly.</p>
        <div style="text-align: center; margin: 30px 0;">
            <a href="{settings.FRONTEND_URL}/dashboard" style="background-color: #0056b3; color: white; padding: 12px 25px; text-decoration: none; border-radius: 4px; display: inline-block; font-weight: bold;">Go to Dashboard</a>
        </div>
    """
    html_content = get_base_html("Welcome", content)
    send_email(user_email, subject, html_content)
    logger.info(f"Welcome email sent to {user_email}")

@celery_app.task(name="app.tasks.email_tasks.send_verification_email")
def send_verification_email(user_email: str, full_name: str, verification_token: str):
    name = full_name or "there"
    subject = f"Verify your email - {settings.PROJECT_NAME}"
    verify_url = f"{settings.FRONTEND_URL}/verify-email?token={verification_token}"
    content = f"""
        <h2 style="color: #2c3e50; margin-top: 0;">Hi {name},</h2>
        <p>Please click the button below to verify your email address. This link is valid for {settings.EMAIL_VERIFY_TOKEN_EXPIRE_HOURS} hours.</p>
        <div style="text-align: center; margin: 30px 0;">
            <a href="{verify_url}" style="background-color: #28a745; color: white; padding: 14px 25px; text-decoration: none; border-radius: 4px; display: inline-block; font-weight: bold;">Verify Email Address</a>
        </div>
        <p style="font-size: 14px; word-break: break-all; color: #666;">Or copy this link: <br>{verify_url}</p>
    """
    html_content = get_base_html("Verify Email", content)
    send_email(user_email, subject, html_content)
    logger.info(f"Verification email sent to {user_email}")

@celery_app.task(name="app.tasks.email_tasks.send_password_reset_email")
def send_password_reset_email(user_email: str, full_name: str, token: str):
    name = full_name or "User"
    subject = f"Reset Password - {settings.PROJECT_NAME}"
    reset_url = f"{settings.FRONTEND_URL}/reset-password?token={token}"
    content = f"""
        <h2 style="color: #2c3e50; margin-top: 0;">Password Reset Request</h2>
        <p>Hi <strong>{name}</strong>,</p>
        <p>We received a request to reset your password. Click the button below to choose a new password.</p>
        <div style="text-align: center; margin: 30px 0;">
            <a href="{reset_url}" style="background-color: #dc3545; color: white; padding: 12px 25px; text-decoration: none; border-radius: 4px; display: inline-block; font-weight: bold;">Reset Password</a>
        </div>
        <p style="font-size: 14px; word-break: break-all; color: #666;">If you didn't request a password reset, you can safely ignore this email.</p>
    """
    html_content = get_base_html("Reset Password", content)
    send_email(user_email, subject, html_content)
    logger.info(f"Password reset email sent to {user_email}")

@celery_app.task(name="app.tasks.email_tasks.send_task_assigned_email")
def send_task_assigned_email(user_email: str, full_name: str, task_title: str, project_name: str, deadline: str, assigner_name: str):
    name = full_name or "User"
    deadline_str = deadline or "No deadline set"
    subject = f"New Task Assigned: {task_title}"
    content = f"""
        <h2 style="color: #2c3e50; margin-top: 0;">Task Assignment Notification</h2>
        <p>Hi <strong>{name}</strong>,</p>
        <p><strong>{assigner_name}</strong> has assigned a new task to you in the project <strong>{project_name}</strong>.</p>
        <div style="background-color: #f8f9fa; border-left: 4px solid #17a2b8; padding: 15px; margin: 20px 0; border-radius: 0 4px 4px 0;">
            <p style="margin: 0 0 10px 0;"><strong>Task:</strong> {task_title}</p>
            <p style="margin: 0;"><strong>Deadline:</strong> {deadline_str}</p>
        </div>
        <div style="text-align: center; margin: 30px 0;">
            <a href="{settings.FRONTEND_URL}/dashboard/tasks" style="background-color: #17a2b8; color: white; padding: 12px 25px; text-decoration: none; border-radius: 4px; display: inline-block; font-weight: bold;">View Task</a>
        </div>
    """
    html_content = get_base_html("New Task", content)
    send_email(user_email, subject, html_content)
    logger.info(f"Task assigned email sent to {user_email}")

@celery_app.task(name="app.tasks.email_tasks.send_deadline_reminder_email")
def send_deadline_reminder_email(user_email: str, full_name: str, task_title: str, deadline: str, project_name: str, urgency: str):
    name = full_name or "User"
    subject = f"Reminder: Task Deadline Approaching - {task_title}"
    
    color = "#dc3545" if urgency == "2 hours" else "#ffc107"
    text_color = "#ffffff" if urgency == "2 hours" else "#333333"
    
    content = f"""
        <h2 style="color: #2c3e50; margin-top: 0;">Deadline Reminder</h2>
        <p>Hi <strong>{name}</strong>,</p>
        <p>This is a reminder that you have a task due in less than <strong>{urgency}</strong> for the project <strong>{project_name}</strong>.</p>
        <div style="background-color: #fff9e6; border-left: 4px solid {color}; padding: 15px; margin: 20px 0; border-radius: 0 4px 4px 0;">
            <p style="margin: 0 0 10px 0;"><strong>Task:</strong> {task_title}</p>
            <p style="margin: 0; color: #dc3545; font-weight: bold;"><strong>Deadline:</strong> {deadline}</p>
        </div>
        <p>Please ensure it is completed on time.</p>
        <div style="text-align: center; margin: 30px 0;">
            <a href="{settings.FRONTEND_URL}/dashboard/tasks" style="background-color: {color}; color: {text_color}; padding: 12px 25px; text-decoration: none; border-radius: 4px; display: inline-block; font-weight: bold;">Go to Task</a>
        </div>
    """
    html_content = get_base_html("Deadline Reminder", content)
    send_email(user_email, subject, html_content)
    logger.info(f"Deadline reminder email sent to {user_email}")

@celery_app.task(name="app.tasks.email_tasks.send_org_invite_email")
def send_org_invite_email(email: str, org_name: str, inviter_name: str, invite_token: str):
    subject = f"Invitation to join {org_name} on {settings.PROJECT_NAME}"
    invite_url = f"{settings.FRONTEND_URL}/accept-invite?token={invite_token}"
    content = f"""
        <h2 style="color: #2c3e50; margin-top: 0; text-align: center;">You've been invited!</h2>
        <p style="text-align: center;"><strong>{inviter_name}</strong> has invited you to join the organization <strong>{org_name}</strong> on {settings.PROJECT_NAME}.</p>
        <div style="text-align: center; margin: 30px 0;">
            <a href="{invite_url}" style="background-color: #28a745; color: white; padding: 14px 25px; text-decoration: none; border-radius: 4px; display: inline-block; font-weight: bold;">Accept Invitation</a>
        </div>
        <p style="font-size: 14px; word-break: break-all; color: #666; text-align: center;">If the button doesn't work, copy this link: <br>{invite_url}</p>
    """
    html_content = get_base_html("Organization Invite", content)
    send_email(email, subject, html_content)
    logger.info(f"Org invite email sent to {email}")

@celery_app.task(name="app.tasks.email_tasks.send_task_done_email")
def send_task_done_email(user_email: str, full_name: str, task_title: str, project_name: str):
    name = full_name or "User"
    subject = f"Congratulations! Task Completed: {task_title}"
    content = f"""
        <div style="text-align: center;">
            <h2 style="color: #28a745; margin-top: 0;">Task Completed! 🎉</h2>
            <p>Hi <strong>{name}</strong>,</p>
            <p>Congratulations on completing the task <strong>{task_title}</strong> in the project <strong>{project_name}</strong>.</p>
            <p>Keep up the great work!</p>
            <div style="margin: 30px 0;">
                <a href="{settings.FRONTEND_URL}/dashboard" style="background-color: #28a745; color: white; padding: 12px 25px; text-decoration: none; border-radius: 4px; display: inline-block; font-weight: bold;">Back to Dashboard</a>
            </div>
        </div>
    """
    html_content = get_base_html("Task Completed", content)
    send_email(user_email, subject, html_content)
    logger.info(f"Task done email sent to {user_email}")

@celery_app.task(name="app.tasks.email_tasks.send_project_completed_email")
def send_project_completed_email(user_email: str, full_name: str, project_name: str):
    name = full_name or "User"
    subject = f"Project Completed: {project_name}"
    content = f"""
        <div style="text-align: center;">
            <h2 style="color: #6f42c1; margin-top: 0;">Project Completed! 🚀</h2>
            <p>Hi <strong>{name}</strong>,</p>
            <p>Amazing news! The project <strong>{project_name}</strong> has been marked as completed.</p>
            <p>Thank you for all your hard work and contributions.</p>
            <div style="margin: 30px 0;">
                <a href="{settings.FRONTEND_URL}/dashboard/projects" style="background-color: #6f42c1; color: white; padding: 12px 25px; text-decoration: none; border-radius: 4px; display: inline-block; font-weight: bold;">View Projects</a>
            </div>
        </div>
    """
    html_content = get_base_html("Project Completed", content)
    send_email(user_email, subject, html_content)
    logger.info(f"Project completed email sent to {user_email}")

@celery_app.task(name="app.tasks.email_tasks.send_hourly_deadline_reminders")
def send_hourly_deadline_reminders():
    # To run a database query without fastapi depends context, we manually setup SessionLocal
    from app.core.database import SessionLocal
    from app.models.project import Task, TaskStatus, Project
    from app.models.user import User
    from app.models.notification_log import NotificationLog

    db = SessionLocal()
    try:
        now = datetime.utcnow()
        limit_48h = now + timedelta(hours=48)
        
        # Check tasks due in the next 48 hours that are NOT done
        tasks_due = db.query(Task).filter(
            Task.status != TaskStatus.done,
            Task.deadline > now,
            Task.deadline <= limit_48h,
            Task.assigned_to.isnot(None) # Make sure it's assigned
        ).all()
        
        for task in tasks_due:
            user = db.query(User).filter(User.id == task.assigned_to).first()
            project = db.query(Project).filter(Project.id == task.project_id).first()
            
            if not user or not project:
                continue
                
            time_left = task.deadline - now
            hours_left = time_left.total_seconds() / 3600.0
            
            reminder_type = None
            urgency_text = None
            
            if 47 < hours_left <= 48:
                reminder_type = "48h"
                urgency_text = "48 hours"
            elif 23 < hours_left <= 24:
                reminder_type = "24h"
                urgency_text = "24 hours"
            elif 1 < hours_left <= 2:
                reminder_type = "2h"
                urgency_text = "2 hours"
                
            if reminder_type:
                # Check if we already sent this reminder
                existing_log = db.query(NotificationLog).filter(
                    NotificationLog.task_id == task.id,
                    NotificationLog.reminder_type == reminder_type
                ).first()
                
                if not existing_log:
                    send_deadline_reminder_email.delay(
                        user_email=user.email,
                        full_name=user.full_name,
                        task_title=task.title,
                        deadline=task.deadline.strftime("%Y-%m-%d %H:%M:%S UTC"),
                        project_name=project.name,
                        urgency=urgency_text
                    )
                    
                    # Store log to prevent duplicates
                    new_log = NotificationLog(
                        task_id=task.id,
                        reminder_type=reminder_type
                    )
                    db.add(new_log)
                    db.commit()
    finally:
        db.close()

@celery_app.task(name="app.tasks.email_tasks.send_weekly_summary_email")
def send_weekly_summary_email():
    from app.core.database import SessionLocal
    from app.models.project import Task, TaskStatus, Project
    from app.models.user import User
    from app.models.time_tracking import TimeLog
    from sqlalchemy import func

    db = SessionLocal()
    try:
        now = datetime.utcnow()
        week_ago = now - timedelta(days=7)
        
        users = db.query(User).filter(User.is_active == True).all()
        
        for user in users:
            # Tasks completed last week
            completed_tasks = db.query(func.count(Task.id)).filter(
                Task.assigned_to == user.id,
                Task.status == TaskStatus.done,
                Task.updated_at >= week_ago
            ).scalar() or 0
            
            # Pending tasks this week
            pending_tasks = db.query(func.count(Task.id)).filter(
                Task.assigned_to == user.id,
                Task.status != TaskStatus.done
            ).scalar() or 0
            
            # Hours logged last week
            minutes_logged = db.query(func.sum(TimeLog.duration_minutes)).filter(
                TimeLog.user_id == user.id,
                TimeLog.end_time >= week_ago
            ).scalar() or 0.0
            hours_logged = round(minutes_logged / 60.0, 2)
            
            subject = f"Your Weekly Summary - {settings.PROJECT_NAME}"
            content = f"""
                <h2 style="color: #2c3e50; margin-top: 0;">Weekly Summary</h2>
                <p>Hi <strong>{user.full_name or "User"}</strong>,</p>
                <p>Here is a quick overview of your activity for the past 7 days:</p>
                
                <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                    <tr>
                        <td style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">Tasks Completed</td>
                        <td style="padding: 10px; border: 1px solid #ddd; text-align: right; color: #28a745; font-weight: bold;">{completed_tasks}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">Hours Logged</td>
                        <td style="padding: 10px; border: 1px solid #ddd; text-align: right;">{hours_logged} hrs</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">Pending Tasks</td>
                        <td style="padding: 10px; border: 1px solid #ddd; text-align: right; color: #dc3545; font-weight: bold;">{pending_tasks}</td>
                    </tr>
                </table>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="{settings.FRONTEND_URL}/dashboard" style="background-color: #0056b3; color: white; padding: 12px 25px; text-decoration: none; border-radius: 4px; display: inline-block; font-weight: bold;">Go to Dashboard</a>
                </div>
            """
            html_content = get_base_html("Weekly Summary", content)
            send_email(user.email, subject, html_content)
            
    finally:
        db.close()
