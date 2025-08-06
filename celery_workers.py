from celery import Celery
import os
from dotenv import load_dotenv
from app.email_utils import send_email

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "worker",
    broker=REDIS_URL,
    backend=REDIS_URL
)

@celery_app.task
def send_task_notification_email(to_email: str, subject: str, message: str):
    send_email(subject, to_email, message)

@celery_app.task
def send_daily_summary(user_email: str, task_summary: str):
    send_email(
        subject="Your Daily Task Summary",
        to_email=user_email,
        message=task_summary
    )
