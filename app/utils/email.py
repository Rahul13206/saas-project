import smtplib
from email.message import EmailMessage
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

def send_email(email_to: str, subject: str, html_content: str):
    if not settings.SMTP_HOST or not settings.SMTP_PORT:
        logger.warning(f"SMTP config missing. Would send email to: {email_to} - Subject: {subject}")
        return

    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = settings.EMAILS_FROM_EMAIL
    msg['To'] = email_to
    msg.add_alternative(html_content, subtype='html')

    try:
        server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT)
        if settings.SMTP_TLS:
            server.starttls()
        if settings.SMTP_USER and settings.SMTP_PASSWORD:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.send_message(msg)
        server.quit()
    except Exception as e:
        logger.error(f"Error sending email: {e}")
