from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "billing_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    # Serialization
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",

    # Timezone
    timezone="Asia/Kolkata",
    enable_utc=True,

    # Task execution
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,

    # Result backend settings
    result_expires=3600,
    result_backend_transport_options={
        "master_name": "mymaster",
    },

    # Retry policy
    task_default_retry_delay=60,
    task_max_retries=3,

    # Task routes
    task_routes={
        "app.workers.tasks.send_invoice_email_task": {"queue": "emails"},
        "app.workers.tasks.send_payment_reminder_task": {"queue": "emails"},
        "app.workers.tasks.generate_pdf_task": {"queue": "pdf"},
        "app.workers.tasks.process_recurring_invoices_task": {"queue": "default"},
        "app.workers.tasks.check_overdue_invoices_task": {"queue": "default"},
    },

    # Beat schedule for periodic tasks
    beat_schedule={
        "check-overdue-invoices-daily": {
            "task": "app.workers.tasks.check_overdue_invoices_task",
            "schedule": crontab(hour=9, minute=0),
            "options": {"queue": "default"},
        },
        "process-recurring-invoices-daily": {
            "task": "app.workers.tasks.process_recurring_invoices_task",
            "schedule": crontab(hour=1, minute=0),
            "options": {"queue": "default"},
        },
        "send-payment-reminders-daily": {
            "task": "app.workers.tasks.send_payment_reminder_task",
            "schedule": crontab(hour=10, minute=0),
            "args": (None,),
            "options": {"queue": "emails"},
        },
    },
)

# Autodiscover tasks from the workers module
celery_app.autodiscover_tasks(["app.workers"])
