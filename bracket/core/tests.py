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


class IndexViewTest(BaseTestCase):
    
    def test_index_view(self):
        """Test the index view renders correctly"""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/index.html')


class LoginViewTest(BaseTestCase):
    
    def test_login_view_get(self):
        """Test login view renders correctly"""
        response = self.client.get('/login/')
        self.assertEqual(response.status_code, 200)
        
    def test_login_successful(self):
        """Test successful login with username"""
        response = self.client.post('/login/', {
            'inputEmail': 'testuser1',
            'inputPassword': 'testpass123'
        })
        self.assertRedirects(response, '/')
        
    def test_login_with_email_successful(self):
        """Test successful login with email"""
        response = self.client.post('/login/', {
            'inputEmail': 'test1@example.com',
            'inputPassword': 'testpass123'
        })
        self.assertRedirects(response, '/')
        
    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = self.client.post('/login/', {
            'inputEmail': 'testuser1',
            'inputPassword': 'wrongpassword'
        })
        self.assertEqual(response.status_code, 200)
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('Invalid email/username or password' in str(m) for m in messages))
    
    def test_logout_view(self):
        """Test logout functionality"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get('/logout/')
        self.assertRedirects(response, '/')


class RegisterViewTest(BaseTestCase):
    
    def test_register_view_get(self):
        """Test register view renders correctly"""
        response = self.client.get('/register/')
        self.assertEqual(response.status_code, 200)
        
    def test_register_successful(self):
        """Test successful user registration"""
        response = self.client.post('/register/', {
            'inputUsername': 'newuser',
            'inputEmail': 'newuser@example.com',
            'inputPassword': 'newpass123',
            'inputPasswordConfirm': 'newpass123',
            'inputFirstName': 'New',
            'inputLastName': 'User',
            'inputBirthDate': '1992-01-01'
        })
        
        # Check if user was created
        self.assertTrue(User.objects.filter(username='newuser').exists())
        # Check if player was created
        self.assertTrue(Player.objects.filter(nick='newuser').exists())
        # Check if account was created
        user = User.objects.get(username='newuser')
        self.assertTrue(Account.objects.filter(user=user).exists())
        
        self.assertRedirects(response, '/')
        
    def test_register_password_mismatch(self):
        """Test registration with password mismatch"""
        response = self.client.post('/register/', {
            'inputUsername': 'newuser',
            'inputEmail': 'newuser@example.com',
            'inputPassword': 'newpass123',
            'inputPasswordConfirm': 'differentpass',
            'inputFirstName': 'New',
            'inputLastName': 'User',
            'inputBirthDate': '1992-01-01'
        })
        
        self.assertEqual(response.status_code, 200)
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('Passwords do not match' in str(m) for m in messages))
        
    def test_register_existing_username(self):
        """Test registration with existing username"""
        response = self.client.post('/register/', {
            'inputUsername': 'testuser1',  # Already exists
            'inputEmail': 'different@example.com',
            'inputPassword': 'newpass123',
            'inputPasswordConfirm': 'newpass123',
            'inputFirstName': 'New',
            'inputLastName': 'User',
            'inputBirthDate': '1992-01-01'
        })
        
        self.assertEqual(response.status_code, 200)
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('Username already exists' in str(m) for m in messages))
        
    def test_register_existing_email(self):
        """Test registration with existing email"""
        response = self.client.post('/register/', {
            'inputUsername': 'differentuser',
            'inputEmail': 'test1@example.com',  # Already exists
            'inputPassword': 'newpass123',
            'inputPasswordConfirm': 'newpass123',
            'inputFirstName': 'New',
            'inputLastName': 'User',
            'inputBirthDate': '1992-01-01'
        })
        
        self.assertEqual(response.status_code, 200)
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('Email already exists' in str(m) for m in messages))


class ProfileViewTest(BaseTestCase):
    
    def setUp(self):
        super().setUp()
        # Create some test data for profile statistics
        self.team = Team.objects.create(owner=self.account1, name='Test Team')
        self.team2 = Team.objects.create(owner=self.account2, name='Test Team2')
        self.team_player = TeamPlayer.objects.create(
            player=self.player1,
            team=self.team,
            role='owner'
        )
        
        # Create tournament and games for statistics
        self.tournament = Tournament.objects.create(
            owner=self.player1,
            name='Test Tournament',
            discipline=self.discipline,
            size=8,
            starting_size=11
        )
        
        self.tournament_team = TournamentTeam.objects.create(
            tournament=self.tournament,
            team=self.team,
            discipline=self.discipline
        )

        self.tournament_team2 = TournamentTeam.objects.create(
            tournament=self.tournament,
            team=self.team2,
            discipline=self.discipline
        )
        
    def test_profile_view_requires_login(self):
        """Test that profile view requires login"""
        response = self.client.get('/profile/')
        self.assertRedirects(response, '/login/?next=/profile/')
        
    def test_own_profile_view(self):
        """Test viewing own profile"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get('/profile/')
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'testuser1')
        self.assertTrue(response.context['is_own_profile'])
        
    def test_other_user_profile_view(self):
        """Test viewing another user's profile"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(f'/profile/{self.user2.id}/')
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'testuser2')
        self.assertFalse(response.context['is_own_profile'])
        
    def test_profile_view_nonexistent_user(self):
        """Test viewing profile of nonexistent user"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get('/profile/999/')
        
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('User not found' in str(m) for m in messages))
        self.assertRedirects(response, '/')
        
    def test_profile_statistics_display(self):
        """Test that profile statistics are calculated correctly"""
        # Create a game with result
        game = Game.objects.create(
            tournament=self.tournament,
            team1=self.tournament_team,
            team2=self.tournament_team2,
            date=date.today(),
            result={'result': [2, 1]},  # Win for team1
            winner=1
        )
        
        # Create team state game
        TeamStateGame.objects.create(
            game=game,
            tournament_team=self.tournament_team,
            team_player=self.team_player,
            status='played'
        )
        
        # Create statistic type and statistic
        stat_type = StatisticType.objects.create(
            name='Goals',
            discipline=self.discipline
        )
        
        Statistic.objects.create(
            statistic_type=stat_type,
            value=2.0,
            game=game,
            team_player=self.team_player
        )
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get('/profile/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['games'], 1)
        self.assertEqual(response.context['wins'], 1)
        self.assertEqual(response.context['draws'], 0)
        self.assertEqual(response.context['losses'], 0)
        
    def test_profile_friend_status(self):
        """Test friend status display on profile"""
        # Make users friends
        Friend.objects.create(friend1=self.account1, friend2=self.account2)
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(f'/profile/{self.user2.id}/')
        
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['is_friend'])


