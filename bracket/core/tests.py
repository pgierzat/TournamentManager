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


class FriendsViewTest(BaseTestCase):
    
    def test_friends_view_requires_login(self):
        """Test that friends view requires login"""
        response = self.client.get('/friends/')
        self.assertRedirects(response, '/login/?next=/friends/')
        
    def test_friends_view_get(self):
        """Test friends view renders correctly"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get('/friends/')
        
        self.assertEqual(response.status_code, 200)
        
    def test_friends_list_display(self):
        """Test that friends are displayed correctly"""
        # Make users friends
        Friend.objects.create(friend1=self.account1, friend2=self.account2)
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get('/friends/')
        
        self.assertEqual(response.status_code, 200)
        friend_users = response.context['friend_users']
        self.assertIn(self.user2, friend_users)
        
    def test_pending_invitations_display(self):
        """Test that pending friend invitations are displayed"""
        # Create pending invitation
        FriendInvitation.objects.create(
            inviting=self.account2,
            invited=self.account1,
            status='pending'
        )
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get('/friends/')
        
        self.assertEqual(response.status_code, 200)
        pending_invitations = response.context['pending_invitations']
        self.assertEqual(len(pending_invitations), 1)
        
    def test_friend_search(self):
        """Test friend search functionality"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get('/friends/', {'query': 'testuser2'})
        
        self.assertEqual(response.status_code, 200)
        search_results = response.context['search_results']
        self.assertEqual(len(search_results), 1)
        self.assertEqual(search_results[0]['user'], self.user2)
        
    def test_accept_friend_invitation(self):
        """Test accepting friend invitation"""
        invitation = FriendInvitation.objects.create(
            inviting=self.account2,
            invited=self.account1,
            status='pending'
        )
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post('/friends/', {
            'accept_invitation': True,
            'invitation_id': invitation.id
        })
        
        self.assertEqual(response.status_code, 200)
        
        # Check if friendship was created
        self.assertTrue(Friend.objects.filter(
            friend1=self.account2,
            friend2=self.account1
        ).exists())
        
        # Check if invitation status was updated
        invitation.refresh_from_db()
        self.assertEqual(invitation.status, 'accepted')
        
    def test_reject_friend_invitation(self):
        """Test rejecting friend invitation"""
        invitation = FriendInvitation.objects.create(
            inviting=self.account2,
            invited=self.account1,
            status='pending'
        )
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post('/friends/', {
            'reject_invitation': True,
            'invitation_id': invitation.id
        })
        
        self.assertEqual(response.status_code, 200)
        
        # Check if invitation status was updated
        invitation.refresh_from_db()
        self.assertEqual(invitation.status, 'rejected')
        
        # Check that no friendship was created
        self.assertFalse(Friend.objects.filter(
            friend1=self.account2,
            friend2=self.account1
        ).exists())
        
    def test_remove_friend(self):
        """Test removing a friend"""
        # Create friendship
        friendship = Friend.objects.create(
            friend1=self.account1,
            friend2=self.account2
        )
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post('/friends/', {
            'remove_friend': True,
            'friend_id': self.user2.id
        })
        
        self.assertEqual(response.status_code, 200)
        
        # Check if friendship was removed
        self.assertFalse(Friend.objects.filter(
            id=friendship.id
        ).exists())


class SendFriendRequestViewTest(BaseTestCase):
    
    def test_send_friend_request_requires_login(self):
        """Test that sending friend request requires login"""
        response = self.client.post('/send-friend-request/', {
            'user_id': self.user2.id
        })
        self.assertRedirects(response, '/login/?next=/send-friend-request/')
        
    def test_send_friend_request_successful(self):
        """Test successful friend request sending"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post('/send-friend-request/', {
            'user_id': self.user2.id
        })
        
        self.assertRedirects(response, reverse('core:friends'))
        
        # Check if invitation was created
        self.assertTrue(FriendInvitation.objects.filter(
            inviting=self.account1,
            invited=self.account2,
            status='pending'
        ).exists())
        
    def test_send_friend_request_already_friends(self):
        """Test sending friend request when already friends"""
        # Make users friends first
        Friend.objects.create(friend1=self.account1, friend2=self.account2)
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post('/send-friend-request/', {
            'user_id': self.user2.id
        })
        
        self.assertRedirects(response, reverse('core:friends'))
        
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('already friends' in str(m) for m in messages))
        
    def test_send_friend_request_already_pending(self):
        """Test sending friend request when one already exists"""
        # Create existing pending invitation
        FriendInvitation.objects.create(
            inviting=self.account1,
            invited=self.account2,
            status='pending'
        )
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post('/send-friend-request/', {
            'user_id': self.user2.id
        })
        
        self.assertRedirects(response, reverse('core:friends'))
        
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('already exists' in str(m) for m in messages))
        
    def test_send_friend_request_nonexistent_user(self):
        """Test sending friend request to nonexistent user"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post('/send-friend-request/', {
            'user_id': 999
        })
        
        self.assertRedirects(response, reverse('core:friends'))
        
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('User not found' in str(m) for m in messages))


class TournamentsViewTest(BaseTestCase):
    
    def test_tournaments_view_requires_login(self):
        """Test that tournaments view requires login"""
        response = self.client.get('/tournaments/')
        self.assertRedirects(response, '/login/?next=/tournaments/')
        
    def test_tournaments_view_authenticated(self):
        """Test tournaments view for authenticated user"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get('/tournaments/')
        
        self.assertEqual(response.status_code, 200)


class TeamsViewTest(BaseTestCase):
    
    def test_teams_view_requires_login(self):
        """Test that teams view requires login"""
        response = self.client.get('/teams/')
        self.assertRedirects(response, '/login/?next=/teams/')
        
    def test_teams_view_authenticated(self):
        """Test teams view for authenticated user"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get('/teams/')
        
        self.assertEqual(response.status_code, 200)


class EdgeCaseTests(BaseTestCase):
    """Test edge cases and error conditions"""
    
    def test_profile_view_user_without_account(self):
        """Test profile view for user without proper account setup"""
        # Create user without account
        user_no_account = User.objects.create_user(
            username='noaccountuser',
            email='noaccount@example.com',
            password='testpass123'
        )
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(f'/profile/{user_no_account.id}/')
        
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('not set up properly' in str(m) for m in messages))
        self.assertRedirects(response, '/')
        
    def test_friends_view_user_without_account(self):
        """Test friends view for user without proper account setup"""
        # Create user without account
        user_no_account = User.objects.create_user(
            username='noaccountuser',
            email='noaccount@example.com',
            password='testpass123'
        )
        
        self.client.login(username='noaccountuser', password='testpass123')
        response = self.client.get('/friends/')
        
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any("don't have an account" in str(m) for m in messages))
        self.assertRedirects(response, '/')


class IntegrationTests(BaseTestCase):
    """Integration tests for complex workflows"""
    
    def test_complete_friend_workflow(self):
        """Test complete friend request workflow"""
        # User1 searches for User2
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get('/friends/', {'query': 'testuser2'})
        self.assertEqual(len(response.context['search_results']), 1)
        
        # User1 sends friend request to User2
        response = self.client.post('/send-friend-request/', {
            'user_id': self.user2.id
        })
        self.assertRedirects(response, reverse('core:friends'))
        
        # User2 logs in and sees pending invitation
        self.client.login(username='testuser2', password='testpass123')
        response = self.client.get('/friends/')
        self.assertEqual(len(response.context['pending_invitations']), 1)
        
        # User2 accepts the invitation
        invitation = FriendInvitation.objects.get(
            inviting=self.account1,
            invited=self.account2
        )
        response = self.client.post('/friends/', {
            'accept_invitation': True,
            'invitation_id': invitation.id
        })
        
        # Verify friendship was created
        self.assertTrue(Friend.objects.filter(
            friend1=self.account1,
            friend2=self.account2
        ).exists())
        
        # User1 can now see User2 as friend
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get('/friends/')
        self.assertIn(self.user2, response.context['friend_users'])
        
    def test_user_registration_and_profile_access(self):
        """Test complete user registration and profile access workflow"""
        # Register new user
        response = self.client.post('/register/', {
            'inputUsername': 'newuser',
            'inputEmail': 'newuser@example.com',
            'inputPassword': 'newpass123',
            'inputPasswordConfirm': 'newpass123',
            'inputFirstName': 'New',
            'inputLastName': 'User',
            'inputBirthDate': '1992-01-01'
        })
        
        # Should redirect to home after successful registration
        self.assertRedirects(response, '/')
        
        # User should be able to access their profile
        self.client.login(username='newuser', password='newpass123')
        response = self.client.get('/profile/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'newuser')