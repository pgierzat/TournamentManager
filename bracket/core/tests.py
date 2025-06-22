from django.test import TestCase

from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.utils import timezone
from datetime import date, datetime
from core.models import (
    Player, Account, Friend, FriendInvitation, Discipline, Team, 
    TeamPlayer, Tournament, TournamentTeam, Game, TeamStateGame,
    Statistic, StatisticType
)
import json


class BaseTestCase(TestCase):
    """Base test case with common setup for all view tests"""
    
    def setUp(self):
        self.client = Client()
        
        # Create test users
        self.user1 = User.objects.create_user(
            username='testuser1',
            email='test1@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User1'
        )
        
        self.user2 = User.objects.create_user(
            username='testuser2',
            email='test2@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User2'
        )
        
        # Create players and accounts
        self.player1 = Player.objects.create(nick='testuser1')
        self.player2 = Player.objects.create(nick='testuser2')
        
        self.account1 = Account.objects.create(
            user=self.user1,
            birth_date=date(1990, 1, 1),
            player=self.player1
        )
        
        self.account2 = Account.objects.create(
            user=self.user2,
            birth_date=date(1991, 1, 1),
            player=self.player2
        )
        
        # Create discipline for testing
        self.discipline = Discipline.objects.create(name='Football')

