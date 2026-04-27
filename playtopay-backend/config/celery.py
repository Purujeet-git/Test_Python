import os
from celery import Celery

# 🔥 THIS LINE IS CRITICAL
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('config')

app.config_from_object('django.conf:settings', namespace='CELERY')

app.autodiscover_tasks()

CELERY_BEAT_SCHEDULE = {
    "retry-stuck-payouts":{
        "task":"core.tasks.retry_stuck_payouts",
        "schedule":10.0,
    },
}