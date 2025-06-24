from celery import Celery
from celery.schedules import crontab

app = Celery('bracket')
app.config_from_object('django.conf:settings', namespace='CELERY')

app.conf.beat_schedule = {
    'update-tournament-statuses-every-day': {
        'task': 'core.tasks.update_tournament_statuses',
        'schedule': crontab(hour=0, minute=0),  # runs every day at midnight
    },
}
