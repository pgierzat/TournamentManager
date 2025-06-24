import logging
from celery import shared_task
from django.utils import timezone
from .models import Tournament

logger = logging.getLogger(__name__)

@shared_task
def update_tournament_statuses():
    today = timezone.now().date()
    updated = 0

    for t in Tournament.objects.all():
        new_status = t.status

        if t.end_date and today > t.end_date:
            new_status = "completed"
        elif t.start_date and t.end_date and t.start_date <= today <= t.end_date and t.status != "completed":
            new_status = "ongoing"
        elif t.start_date and today < t.start_date:
            if t.registration_deadline and today >= t.registration_deadline and t.status not in ["ongoing", "completed"]:
                new_status = "scheduled"

        if new_status != t.status:
            logger.info(f"Tournament '{t.name}' status changed from {t.status} to {new_status}")
            t.status = new_status
            t.save()
            updated += 1

    logger.info(f"{updated} tournament(s) updated.")
