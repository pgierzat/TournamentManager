from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from core.models import Tournament, Player, Discipline
from core.tasks import update_tournament_statuses

class TournamentStatusUpdateTests(TestCase):
    def setUp(self):
        self.today = timezone.now().date()
        self.player = Player.objects.create(username="test_owner")
        self.discipline = Discipline.objects.create(name="Test Discipline")

    def create_tournament(self, **kwargs):
        defaults = {
            'owner': self.player,
            'name': "Test Tournament",
            'discipline': self.discipline,
            'size': 8,
            'starting_size': 8,
            'status': 'scheduled',
            'tournament_mode': 'bracket',
        }
        defaults.update(kwargs)
        return Tournament.objects.create(**defaults)

    def test_scheduled_status(self):
        """Tournament before start_date with passed deadline should be 'scheduled'"""
        t = self.create_tournament(
            start_date=self.today + timedelta(days=5),
            registration_deadline=self.today - timedelta(days=1),
            status='registration'
        )
        
        # CORRECTED: Call the task function directly (not as Celery task)
        update_tournament_statuses()
        
        t.refresh_from_db()
        self.assertEqual(t.status, 'scheduled')
