from player.services import get_winner_from_result
import json
from datetime import date, datetime
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib.messages import get_messages
from unittest.mock import patch, MagicMock

from core.models import (
    Player, Account, Team, TeamPlayer, JoinTeamRequest, 
    Tournament, TournamentTeam, Game, Discipline, 
    StatisticType, Statistic, TeamStateTournament, TeamStateGame
)

User = get_user_model()

# Create your tests here.
class MatchGenerationTest(TestCase):
    def test_get_winner_from_result_team1_won(self):
        result = {
            "result": [2, 1], 
            "details": [
                {"result": [0, 1], "details": [{"result": [0, 1], "details": []}]}, 
                {"result": [1, 0], "details": [{"result": [1, 0], "details": []}]}, 
                {"result": [1, 0], "details": [{"result": [1, 0], "details": []}]}, 
            ]}
        winner = get_winner_from_result(result)
        self.assertEqual(winner, 1)
    def test_get_winner_from_result_team2_won(self):
        result = {
            "result": [0, 3], 
            "details": [
                {"result": [0, 1], "details": [{"result": [0, 1], "details": []}]}, 
                {"result": [0, 2], "details": [
                    {"result": [1, 3], "details": []}, 
                    {"result": [0, 2], "details": []}
                    ]}, 
                {"result": [1, 3], "details": [
                    {"result": [2, 1], "details": []}, 
                    {"result": [0, 2], "details": []},
                    {"result": [0, 1], "details": []},
                    {"result": [2, 4], "details": []}
                    ]}, 
            ]}
        winner = get_winner_from_result(result)
        self.assertEqual(winner, 2)

    def test_get_winner_from_result_draw(self):
        result = {
            "result": [1, 1], 
            "details": [
                {"result": [0, 1], "details": [{"result": [0, 1], "details": []}]}, 
                {"result": [1, 0], "details": [{"result": [3, 1], "details": []}]}, 
            ]}
        winner = get_winner_from_result(result)
        self.assertEqual(winner, 0)


class BaseTestCase(TestCase):
    """Base test case with common setup for all view tests"""
    
    def setUp(self):
        # Create users
        self.user1 = User.objects.create_user(
            username='testuser1', 
            password='testpass123',
            email='test1@example.com'
        )
        self.user2 = User.objects.create_user(
            username='testuser2', 
            password='testpass123',
            email='test2@example.com'
        )
        self.user3 = User.objects.create_user(
            username='testuser3', 
            password='testpass123',
            email='test3@example.com'
        )
        
        # Create players
        self.player1 = Player.objects.create(nick='Player1')
        self.player2 = Player.objects.create(nick='Player2')
        self.player3 = Player.objects.create(nick='Player3')
        self.virtual_player = Player.objects.create(nick='VirtualPlayer', is_virtual=True)
        
        # Create accounts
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
        self.account3 = Account.objects.create(
            user=self.user3,
            birth_date=date(1992, 1, 1),
            player=self.player3
        )
        
        # Create discipline
        self.discipline = Discipline.objects.create(name='Football')
        
        # Create client
        self.client = Client()


class CreateTeamViewTests(BaseTestCase):
    
    def test_create_team_get_request(self):
        """Test GET request to create team view"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(reverse('player:create_team'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'create-team.html')
    
    def test_create_team_post_success(self):
        """Test successful team creation"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post(reverse('player:create_team'), {
            'inputTeamName': 'Test Team'
        })
        
        # Check team was created
        team = Team.objects.filter(name='Test Team', owner=self.account1).first()
        self.assertIsNotNone(team)
        
        # Check team player was created with owner role
        team_player = TeamPlayer.objects.filter(team=team, player=self.player1).first()
        self.assertIsNotNone(team_player)
        self.assertEqual(team_player.role, 'owner')
        
        # Check redirect
        self.assertEqual(response.status_code, 302)
        
        # Check success message
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('Creating team successful!' in str(m) for m in messages))
    
    def test_create_team_requires_login(self):
        """Test that create team view requires login"""
        response = self.client.get(reverse('player:create_team'))
        expected_url = reverse('core:login') + '?next=' + reverse('player:create_team')
        self.assertRedirects(response, expected_url)


class JoinTeamViewTests(BaseTestCase):
    
    def setUp(self):
        super().setUp()
        # Create some teams for testing
        self.team1 = Team.objects.create(owner=self.account2, name='Team Alpha')
        self.team2 = Team.objects.create(owner=self.account3, name='Team Beta')
        
        # Create team players
        TeamPlayer.objects.create(team=self.team2, player=self.player2, role='owner')
    
    def test_join_team_view_get_no_query(self):
        """Test join team view with no search query (shows random teams)"""
        self.client.login(username='testuser1', password='testpass123')
        
        with patch('random.sample') as mock_sample:
            mock_sample.return_value = [self.team1.id, self.team2.id]
            response = self.client.get(reverse('player:join_team'))
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('search_results', response.context)
    
    def test_join_team_view_with_search_query(self):
        """Test join team view with search query"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(reverse('player:join_team'), {'query': 'Alpha'})
        
        self.assertEqual(response.status_code, 200)
        search_results = response.context['search_results']
        self.assertTrue(any(result['team'].name == 'Team Alpha' for result in search_results))
    
    def test_join_team_excludes_user_teams(self):
        """Test that join team view excludes teams user is already member of"""
        # Add user1 to team1
        TeamPlayer.objects.create(team=self.team1, player=self.player1, role='member')
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(reverse('player:join_team'), {'query': 'Team'})
        
        search_results = response.context['search_results']
        team_names = [result['team'].name for result in search_results]
        self.assertNotIn('Team Alpha', team_names)  # Should be excluded
        self.assertIn('Team Beta', team_names)  # Should be included
    
    def test_join_team_shows_pending_status(self):
        """Test join team view shows pending status for existing requests"""
        # Create pending request
        JoinTeamRequest.objects.create(
            player=self.player1,
            team=self.team1,
            status='pending'
        )
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(reverse('player:join_team'), {'query': 'Alpha'})
        
        search_results = response.context['search_results']
        alpha_result = next(r for r in search_results if r['team'].name == 'Team Alpha')
        self.assertEqual(alpha_result['status'], 'pending')


class JoinTeamRequestViewTests(BaseTestCase):
    
    def setUp(self):
        super().setUp()
        self.team = Team.objects.create(owner=self.account2, name='Test Team')
    
    def test_join_team_request_success(self):
        """Test successful join team request creation"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post(reverse('player:join_team_request'), {
            'team_id': self.team.id,
            'next': reverse('player:join_team')
        })
        
        # Check request was created
        request = JoinTeamRequest.objects.filter(
            player=self.player1,
            team=self.team
        ).first()
        self.assertIsNotNone(request)
        self.assertEqual(request.status, 'pending')
        
        # Check redirect
        self.assertRedirects(response, reverse('player:join_team'))
    
    def test_cancel_join_team_request(self):
        """Test canceling join team request"""
        # Create request first
        request = JoinTeamRequest.objects.create(
            player=self.player1,
            team=self.team,
            status='pending'
        )
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post(reverse('player:cancel_join_team_request'), {
            'team_id': self.team.id,
            'next': reverse('player:join_team')
        })
        
        # Check request was deleted
        self.assertFalse(JoinTeamRequest.objects.filter(id=request.id).exists())
        
        # Check redirect
        self.assertRedirects(response, reverse('player:join_team'))


class TeamViewTests(BaseTestCase):
    
    def setUp(self):
        super().setUp()
        self.team = Team.objects.create(owner=self.account2, name='Test Team')
        self.team_player_owner = TeamPlayer.objects.create(
            team=self.team, 
            player=self.player2, 
            role='owner'
        )
        self.team_player_member = TeamPlayer.objects.create(
            team=self.team, 
            player=self.player3, 
            role='member'
        )
        
        # Create tournament and game for statistics
        self.tournament = Tournament.objects.create(
            owner=self.player1,
            name='Test Tournament',
            discipline=self.discipline,
            size=8,
            starting_size=5,
            bench_size=3
        )
    
    def test_team_view_as_non_member(self):
        """Test team view as non-member"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(reverse('player:team', args=[self.team.id]))
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['status'], 'available')
        self.assertEqual(response.context['team'], self.team)
    
    def test_team_view_as_member(self):
        """Test team view as team member"""
        TeamPlayer.objects.create(team=self.team, player=self.player1, role='member')
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(reverse('player:team', args=[self.team.id]))
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['status'], 'member')
    
    def test_team_view_with_pending_request(self):
        """Test team view with pending join request"""
        JoinTeamRequest.objects.create(
            player=self.player1,
            team=self.team,
            status='pending'
        )
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(reverse('player:team', args=[self.team.id]))
        
        self.assertEqual(response.context['status'], 'pending')
    
    def test_team_view_owner_redirects_to_manage(self):
        """Test that team owner is redirected to manage team view"""
        self.client.login(username='testuser2', password='testpass123')
        response = self.client.get(reverse('player:team', args=[self.team.id]))
        
        self.assertRedirects(response, reverse('player:manage_team', args=[self.team.id]))
    
    def test_team_view_nonexistent_team(self):
        """Test team view with nonexistent team"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(reverse('player:team', args=[999]))
        
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('Team not found' in str(m) for m in messages))
        self.assertRedirects(response, reverse('player:join_team'))


class ManageTeamViewTests(BaseTestCase):
    
    def setUp(self):
        super().setUp()
        self.team = Team.objects.create(owner=self.account1, name='Test Team')
        self.team_player_owner = TeamPlayer.objects.create(
            team=self.team, 
            player=self.player1, 
            role='owner'
        )
        self.team_player_member = TeamPlayer.objects.create(
            team=self.team, 
            player=self.player2, 
            role='member'
        )
        
        # Create join request
        self.join_request = JoinTeamRequest.objects.create(
            player=self.player3,
            team=self.team,
            status='pending'
        )
    
    def test_manage_team_view_as_owner(self):
        """Test manage team view as team owner"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(reverse('player:manage_team', args=[self.team.id]))
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['team'], self.team)
        self.assertIn('team_players', response.context)
        self.assertIn('join_requests', response.context)
    
    def test_manage_team_view_as_non_owner_redirects(self):
        """Test that non-owners are redirected to team view"""
        self.client.login(username='testuser2', password='testpass123')
        response = self.client.get(reverse('player:manage_team', args=[self.team.id]))
        
        self.assertRedirects(response, reverse('player:team', args=[self.team.id]))
    
    @patch('player.views.change_team_role')
    def test_manage_team_change_role_post(self, mock_change_role):
        """Test changing team member role via POST"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post(reverse('player:manage_team', args=[self.team.id]), {
            'player_id': self.player2.id,
            'role': 'manager'
        })
        
        mock_change_role.assert_called_once_with(self.team.id, self.player2.id, 'manager')
        self.assertRedirects(response, reverse('player:manage_team', args=[self.team.id]))
    
    def test_manage_team_nonexistent_team(self):
        """Test manage team view with nonexistent team"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(reverse('player:manage_team', args=[999]))
        
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('Team not found' in str(m) for m in messages))
        self.assertRedirects(response, reverse('core:index'))


class AcceptRejectJoinRequestTests(BaseTestCase):
    
    def setUp(self):
        super().setUp()
        self.team = Team.objects.create(owner=self.account1, name='Test Team')
        TeamPlayer.objects.create(team=self.team, player=self.player1, role='owner')
        
        self.join_request = JoinTeamRequest.objects.create(
            player=self.player2,
            team=self.team,
            status='pending'
        )
    
    def test_accept_join_request_success(self):
        """Test successfully accepting join request"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post(reverse('player:accept_join_team_request'), {
            'request_id': self.join_request.id,
            'next': reverse('player:manage_team', args=[self.team.id])
        })
        
        # Check team player was created
        team_player = TeamPlayer.objects.filter(
            team=self.team,
            player=self.player2
        ).first()
        self.assertIsNotNone(team_player)
        
        # Check join request was deleted
        self.assertFalse(JoinTeamRequest.objects.filter(id=self.join_request.id).exists())
        
        # Check success message
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any(f'Player {self.player2.nick} added to your team' in str(m) for m in messages))
    
    def test_accept_join_request_non_owner(self):
        """Test non-owner cannot accept join request"""
        self.client.login(username='testuser3', password='testpass123')
        response = self.client.post(reverse('player:accept_join_team_request'), {
            'request_id': self.join_request.id,
            'next': reverse('core:index')
        })
        
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any("You don't haver permission to accept this request" in str(m) for m in messages))
    
    def test_reject_join_request_success(self):
        """Test successfully rejecting join request"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post(reverse('player:reject_join_team_request'), {
            'request_id': self.join_request.id,
            'next': reverse('player:manage_team', args=[self.team.id])
        })
        
        # Check join request was deleted
        self.assertFalse(JoinTeamRequest.objects.filter(id=self.join_request.id).exists())
        
        # Check error message (appears to be using messages.error for rejection)
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any(f"{self.player2.nick}'s join request rejected" in str(m) for m in messages))


class LeaveTeamViewTests(BaseTestCase):
    
    def setUp(self):
        super().setUp()
        self.team = Team.objects.create(owner=self.account1, name='Test Team')
        self.owner_team_player = TeamPlayer.objects.create(
            team=self.team, 
            player=self.player1, 
            role='owner'
        )
        self.member_team_player = TeamPlayer.objects.create(
            team=self.team, 
            player=self.player2, 
            role='member'
        )
    
    def test_member_leave_team(self):
        """Test team member leaving team"""
        self.client.login(username='testuser2', password='testpass123')
        response = self.client.post(reverse('player:leave_team'), {
            'team_id': self.team.id,
            'next': reverse('core:index')
        })
        
        # Check team player was removed
        self.assertFalse(TeamPlayer.objects.filter(id=self.member_team_player.id).exists())
        
        # Check team still exists
        self.assertTrue(Team.objects.filter(id=self.team.id).exists())
        
        # Check success message
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any(f'You left {self.team.name} team' in str(m) for m in messages))
    
    @patch('player.views.set_new_team_owner')
    def test_owner_leave_team_with_members(self, mock_set_owner):
        """Test team owner leaving team when there are other members"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post(reverse('player:leave_team'), {
            'team_id': self.team.id,
            'next': reverse('core:index')
        })
        
        # Check set_new_team_owner was called
        mock_set_owner.assert_called_once_with(self.team)
        
        # Check owner team player was removed
        self.assertFalse(TeamPlayer.objects.filter(id=self.owner_team_player.id).exists())
    
    def test_owner_leave_team_alone(self):
        """Test team owner leaving team when they are the only member"""
        # Remove other member
        self.member_team_player.delete()
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post(reverse('player:leave_team'), {
            'team_id': self.team.id,
            'next': reverse('core:index')
        })
        
        # Check team was deleted
        self.assertFalse(Team.objects.filter(id=self.team.id).exists())
        
        # Check all team players were deleted
        self.assertFalse(TeamPlayer.objects.filter(team_id=self.team.id).exists())
    
    def test_leave_team_not_member(self):
        """Test leaving team when not a member"""
        self.client.login(username='testuser3', password='testpass123')
        response = self.client.post(reverse('player:leave_team'), {
            'team_id': self.team.id,
            'next': reverse('core:index')
        })
        
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any(f'Player {self.player3.nick} is not a member of team with id {self.team.id}' in str(m) for m in messages))


class MyTeamsViewTests(BaseTestCase):
    
    def setUp(self):
        super().setUp()
        self.owned_team = Team.objects.create(owner=self.account1, name='Owned Team')
        self.member_team = Team.objects.create(owner=self.account2, name='Member Team')
        
        TeamPlayer.objects.create(team=self.owned_team, player=self.player1, role='owner')
        TeamPlayer.objects.create(team=self.member_team, player=self.player1, role='member')
    
    def test_my_teams_view(self):
        """Test my teams view shows owned and member teams separately"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(reverse('player:my_teams'))
        
        self.assertEqual(response.status_code, 200)
        
        own_teams = response.context['own_teams']
        member_teams = response.context['member_teams']
        
        self.assertEqual(len(own_teams), 1)
        self.assertEqual(len(member_teams), 1)
        self.assertEqual(own_teams[0].team.name, 'Owned Team')
        self.assertEqual(member_teams[0].team.name, 'Member Team')
        self.assertEqual(response.context['no_teams'], 2)


class GameViewTests(BaseTestCase):
    
    def setUp(self):
        super().setUp()
        self.tournament = Tournament.objects.create(
            owner=self.player1,
            name='Test Tournament',
            discipline=self.discipline,
            size=8,
            starting_size=5,
            bench_size=3,
            result_depth=2
        )
        
        self.team1 = Team.objects.create(owner=self.account2, name='Team 1')
        self.team2 = Team.objects.create(owner=self.account3, name='Team 2')
        
        self.tournament_team1 = TournamentTeam.objects.create(
            tournament=self.tournament,
            team=self.team1,
            discipline=self.discipline
        )
        self.tournament_team2 = TournamentTeam.objects.create(
            tournament=self.tournament,
            team=self.team2,
            discipline=self.discipline
        )
        
        self.game = Game.objects.create(
            tournament=self.tournament,
            team1=self.tournament_team1,
            team2=self.tournament_team2,
            date=date.today()
        )
        
        # Create team players
        self.team1_player = TeamPlayer.objects.create(
            team=self.team1,
            player=self.player2,
            role='owner'
        )
        self.team2_player = TeamPlayer.objects.create(
            team=self.team2,
            player=self.player3,
            role='owner'
        )
        
        # Create statistic type
        self.stat_type = StatisticType.objects.create(
            name='Goals',
            discipline=self.discipline
        )
    
    def test_game_view_as_tournament_owner(self):
        """Test game view as tournament owner (should show editor)"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(reverse('player:game', args=[self.game.id]))
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'game-editor.html')
        self.assertEqual(response.context['game'], self.game)
        self.assertEqual(response.context['depth'], 2)
    
    def test_game_view_as_non_owner(self):
        """Test game view as non-tournament owner (should show viewer)"""
        self.client.login(username='testuser2', password='testpass123')
        response = self.client.get(reverse('player:game', args=[self.game.id]))
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'game-viewer.html')
    
    def test_game_view_nonexistent_game(self):
        """Test game view with nonexistent game"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(reverse('player:game', args=[999]))
        
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('Game not found' in str(m) for m in messages))
        self.assertRedirects(response, reverse('core:index'))


class SaveGameResultTests(BaseTestCase):
    
    def setUp(self):
        super().setUp()
        self.tournament = Tournament.objects.create(
            owner=self.player1,
            name='Test Tournament',
            discipline=self.discipline,
            size=8,
            starting_size=5,
            bench_size=3,
            result_depth=1
        )
        
        self.team1 = Team.objects.create(owner=self.account2, name='Team 1')
        self.team2 = Team.objects.create(owner=self.account3, name='Team 2')
        
        self.tournament_team1 = TournamentTeam.objects.create(
            tournament=self.tournament,
            team=self.team1,
            discipline=self.discipline
        )
        self.tournament_team2 = TournamentTeam.objects.create(
            tournament=self.tournament,
            team=self.team2,
            discipline=self.discipline
        )
        
        self.game = Game.objects.create(
            tournament=self.tournament,
            team1=self.tournament_team1,
            team2=self.tournament_team2
        )
    
    @patch('player.services.validate_result_format')
    @patch('player.services.get_winner_from_result')
    def test_save_game_result_success(self, mock_get_winner, mock_validate):
        """Test successful game result saving"""
        mock_validate.return_value = True
        mock_get_winner.return_value = 1
        
        result_data = {"result": [2, 1], "details": []}
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post(reverse('player:save_game_result', args=[self.game.id]), {
            'result': json.dumps(result_data)
        })
        
        self.assertEqual(response.status_code, 200)
        
        # Check game was updated
        self.game.refresh_from_db()
        self.assertEqual(self.game.result, result_data)
        self.assertEqual(self.game.winner, 1)
        
        # Check success message
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('Result saved' in str(m) for m in messages))
    
    def test_save_game_result_non_owner(self):
        """Test saving game result as non-tournament owner"""
        self.client.login(username='testuser2', password='testpass123')
        response = self.client.post(reverse('player:save_game_result', args=[self.game.id]), {
            'result': json.dumps({"result": [2, 1], "details": []})
        })
        
        self.assertEqual(response.status_code, 403)
    
    def test_save_game_result_invalid_method(self):
        """Test saving game result with invalid HTTP method"""
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.get(reverse('player:save_game_result', args=[self.game.id]))
        
        self.assertEqual(response.status_code, 405)
    
    @patch('player.services.validate_result_format')
    def test_save_game_result_invalid_format(self, mock_validate):
        """Test saving game result with invalid format"""
        mock_validate.return_value = False
        
        self.client.login(username='testuser1', password='testpass123')
        response = self.client.post(reverse('player:save_game_result', args=[self.game.id]), {
            'result': json.dumps({"invalid": "format"})
        })
        
        self.assertEqual(response.status_code, 400)
        
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('Failed to save result' in str(m) for m in messages))
