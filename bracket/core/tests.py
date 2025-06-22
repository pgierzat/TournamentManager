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


