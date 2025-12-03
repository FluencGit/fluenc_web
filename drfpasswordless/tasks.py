import datetime
from django.utils import timezone
from celery import shared_task
from .models import RequestLog

@shared_task
def delete_old_logs():
    cutoff_date = timezone.now() - datetime.timedelta(days=5)
    deleted, _ = RequestLog.objects.filter(timestamp__lt=cutoff_date).delete()
    return f"Successfully deleted {deleted} old logs."
