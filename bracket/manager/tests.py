from django.test import TestCase
from django.contrib.auth.models import User
from core.models import (
    Tournament,
    TournamentTeam,
    Team,
    Player,
    Account,
    Discipline,
    Game,
)
from manager.services import (
    generate_matches_bracket,
    generate_from_winners_bracket,
    generate_matches_league,
    calculate_group_standings,
)
from datetime import date, timedelta
from django.utils import timezone

# Create your tests here.


class MatchGenerationTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="12345")
        self.player = Player.objects.create(nick="testplayer")
        self.account = Account.objects.create(
            user=self.user, player=self.player, birth_date=date(2000, 1, 1)
        )
        self.discipline = Discipline.objects.create(name="Test Discipline")
        self.tournament = Tournament.objects.create(
            name="Test Tournament",
            discipline=self.discipline,
            tournament_mode="bracket",
            starting_size=4,
            bench_size=5,
            size=16,
            owner=self.player,
            status="scheduled",
            start_date=timezone.now().date(),
        )
        self.teams = []
        self.tournament_teams = []
        for i in range(4):
            player = Player.objects.create(nick=f"teamowner{i}")
            user = User.objects.create(username=f"user{i}", password="123")
            team_owner = Account.objects.create(
                user=user, player=player, birth_date=date(2000, 1, 1)
            )
            team = Team.objects.create(name=f"Team {i}", owner=team_owner)
            self.teams.append(team)
            tournament_team = TournamentTeam.objects.create(
                tournament=self.tournament, team=team, discipline=self.discipline
            )
            self.tournament_teams.append(tournament_team)
        game1 = Game.objects.create(
            tournament=self.tournament,
            team1=self.tournament_teams[0],
            team2=self.tournament_teams[1],
            winner=1,
            date=timezone.now().date(),
            round=1
        )
        game2 = Game.objects.create(
            tournament=self.tournament,
            team1=self.tournament_teams[2],
            team2=self.tournament_teams[3],
            winner=1,
            date=timezone.now().date(),
            round=1
        )
        self.games = [game1, game2]

    def test_generate_matches_bracket(self):
        self.tournament.structure = [
            [self.teams[0].id, self.teams[1].id],
            [self.teams[2].id, self.teams[3].id],
        ]
        self.tournament.save()

        generated_games = generate_matches_bracket(self.tournament)

        self.assertEqual(len(generated_games), 2)
        for game in generated_games:
            self.assertEqual(game.round, 1)
            self.assertTrue(game.is_knockout)
        match1 = generated_games[0]
        self.assertEqual(match1.tournament, self.tournament)
        self.assertEqual(match1.team1.team.id, self.teams[0].id)
        self.assertEqual(match1.team2.team.id, self.teams[1].id)

    def test_generate_matches_bracket_with_byes(self):
        """Test generating matches for a bracket tournament with byes"""
        # Create a bracket structure with a bye
        self.tournament.structure = [
            [self.teams[0].id, self.teams[1].id],
            [self.teams[2].id],  # Bye for team 3
        ]
        self.tournament.save()

        generated_games = generate_matches_bracket(self.tournament)

        # Should generate 2 games
        self.assertEqual(len(generated_games), 2)

        # First game should be a regular match
        match1 = generated_games[0]
        self.assertEqual(match1.tournament, self.tournament)
        self.assertEqual(match1.team1.team.id, self.teams[0].id)
        self.assertEqual(match1.team2.team.id, self.teams[1].id)
        self.assertIsNone(match1.winner)  # No winner set yet
        self.assertEqual(match1.round, 1)

        # Second game should be a bye
        match2 = generated_games[1]
        self.assertEqual(match2.tournament, self.tournament)
        self.assertEqual(match2.team1.team.id, self.teams[2].id)
        self.assertIsNone(match2.team2)  # No opponent (bye)
        self.assertEqual(match2.winner, 1)  # Team1 automatically wins
        self.assertEqual(match2.round, 1)

    def test_generate_matches_bracket_with_empty_structure(self):
        """Test generating matches with an empty tournament structure"""
        self.tournament.structure = []
        self.tournament.save()

        generated_games = generate_matches_bracket(self.tournament)

        # Should not generate any games
        self.assertEqual(len(generated_games), 0)
        self.assertEqual(Game.objects.filter(tournament=self.tournament).count(), 2)  # Only from setUp


    def test_generate_matches_bracket_complex_structure(self):
        """Test generating matches for a more complex bracket structure"""
        # Create more teams and tournament teams for a larger bracket
        for i in range(4, 8):
            player = Player.objects.create(nick=f"teamowner{i}")
            user = User.objects.create(username=f"user{i}", password="123")
            team_owner = Account.objects.create(
                user=user, player=player, birth_date=date(2000, 1, 1)
            )
            team = Team.objects.create(name=f"Team {i}", owner=team_owner)
            self.teams.append(team)
            tournament_team = TournamentTeam.objects.create(
                tournament=self.tournament, team=team, discipline=self.discipline
            )
            self.tournament_teams.append(tournament_team)

        # Create a 8-team bracket structure with some byes
        self.tournament.structure = [
            [self.teams[0].id, self.teams[1].id],
            [self.teams[2].id],  # Bye
            [self.teams[3].id, self.teams[4].id],
            [self.teams[5].id, self.teams[6].id]
        ]
        self.tournament.save()

        generated_games = generate_matches_bracket(self.tournament)

        # Should generate 4 games
        self.assertEqual(len(generated_games), 4)

        # Check the bye match
        bye_match = generated_games[1]
        self.assertEqual(bye_match.team1.team.id, self.teams[2].id)
        self.assertIsNone(bye_match.team2)
        self.assertEqual(bye_match.winner, 1)  # Team1 automatically wins

        # Check that all games have the tournament set correctly
        for game in generated_games:
            self.assertEqual(game.tournament, self.tournament)

    def test_generate_matches_from_winners_bracket(self):
        generated_games = generate_from_winners_bracket(self.games)
        self.assertEqual(len(generated_games), 1)
        match1 = generated_games[0]
        self.assertEqual(match1.tournament, self.tournament)
        self.assertEqual(match1.team1.team.id, self.teams[0].id)
        self.assertEqual(match1.team2.team.id, self.teams[2].id)
        self.assertEqual(match1.round, 2)

    def test_generate_matches_league(self):
        """Test generating matches for a league tournament format"""
        self.tournament.tournament_mode = "league"

        self.tournament.structure = [
            [
                self.tournament_teams[0].id,
                self.tournament_teams[1].id,
                self.tournament_teams[2].id,
                self.tournament_teams[3].id,
            ]
        ]
        self.tournament.save()

        generated_games = generate_matches_league(self.tournament)

        expected_match_count = 6
        self.assertEqual(len(generated_games), expected_match_count)

        for game in generated_games:
            self.assertEqual(game.tournament, self.tournament)
            self.assertEqual(game.round, 1)

        match_pairs = []
        for game in generated_games:
            team_pair = (game.team1.id, game.team2.id)
            self.assertNotIn(team_pair, match_pairs)
            match_pairs.append(team_pair)

        games_per_team = {}
        for game in generated_games:
            team1_id = game.team1.id
            team2_id = game.team2.id

            if team1_id not in games_per_team:
                games_per_team[team1_id] = 0
            if team2_id not in games_per_team:
                games_per_team[team2_id] = 0

            games_per_team[team1_id] += 1
            games_per_team[team2_id] += 1

        for team_id, games_count in games_per_team.items():
            self.assertEqual(games_count, 3)



class CalculateGroupStandingsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="12345")
        self.player = Player.objects.create(nick="testplayer")
        self.account = Account.objects.create(
            user=self.user, player=self.player, birth_date=date(2000, 1, 1)
        )
        self.discipline = Discipline.objects.create(name="Football")

        self.tournament = Tournament.objects.create(
            name="Test Tournament",
            discipline=self.discipline,
            owner=self.player,
            tournament_mode="bracket_groups",
            status="ongoing",
            group_count=2,
            teams_advancing=1,
            starting_size=5,
            bench_size=0,
            size=16,
            points_win=3,
            points_draw=1,
            points_loss=0
        )

        # Create 4 teams (2 teams per group)
        self.team1 = Team.objects.create(name="Team 1", owner=self.account)
        self.team2 = Team.objects.create(name="Team 2", owner=self.account)
        self.team3 = Team.objects.create(name="Team 3", owner=self.account)
        self.team4 = Team.objects.create(name="Team 4", owner=self.account)

        # Create tournament teams
        self.tournament_team1 = TournamentTeam.objects.create(
            tournament=self.tournament, team=self.team1, discipline=self.discipline
        )
        self.tournament_team2 = TournamentTeam.objects.create(
            tournament=self.tournament, team=self.team2, discipline=self.discipline
        )
        self.tournament_team3 = TournamentTeam.objects.create(
            tournament=self.tournament, team=self.team3, discipline=self.discipline
        )
        self.tournament_team4 = TournamentTeam.objects.create(
            tournament=self.tournament, team=self.team4, discipline=self.discipline
        )

        # Set up tournament structure with 2 groups
        self.tournament.structure = [
            [self.tournament_team1.id, self.tournament_team2.id],  # Group 1
            [self.tournament_team3.id, self.tournament_team4.id]   # Group 2
        ]
        self.tournament.save()

        # Create matches for Group 1
        self.group1_match = Game.objects.create(
            tournament=self.tournament,
            team1=self.tournament_team1,
            team2=self.tournament_team2,
            date=timezone.now(),
            is_knockout=False,
            group=1,
            round=1
        )

        # Create matches for Group 2
        self.group2_match = Game.objects.create(
            tournament=self.tournament,
            team1=self.tournament_team3,
            team2=self.tournament_team4,
            date=timezone.now(),
            is_knockout=False,
            group=2,
            round=1
        )

    def test_empty_standings_when_no_completed_matches(self):
        """Test that standings are calculated correctly when no matches are completed."""
        # Arrange - all matches are already created in setUp

        # Act
        standings = calculate_group_standings(self.tournament)

        # Assert
        self.assertEqual(len(standings), 2)  # 2 groups

        # Check Group 1
        self.assertEqual(len(standings[1]), 2)  # 2 teams in group 1
        self.assertEqual(standings[1][0]['team'], self.tournament_team1)
        self.assertEqual(standings[1][0]['played'], 0)
        self.assertEqual(standings[1][0]['wins'], 0)
        self.assertEqual(standings[1][0]['draws'], 0)
        self.assertEqual(standings[1][0]['losses'], 0)
        self.assertEqual(standings[1][0]['points'], 0)

        # Check Group 2
        self.assertEqual(len(standings[2]), 2)  # 2 teams in group 2
        self.assertEqual(standings[2][0]['team'], self.tournament_team3)
        self.assertEqual(standings[2][0]['played'], 0)
        self.assertEqual(standings[2][0]['wins'], 0)
        self.assertEqual(standings[2][0]['draws'], 0)
        self.assertEqual(standings[2][0]['losses'], 0)
        self.assertEqual(standings[2][0]['points'], 0)

    def test_standings_with_team1_win(self):
        """Test standings when team1 wins a match."""
        # Arrange
        self.group1_match.status = 'completed'
        self.group1_match.winner = 1  # team1 wins
        self.group1_match.save()

        # Act
        standings = calculate_group_standings(self.tournament)

        # Assert
        # Team1 should be first with 3 points (win)
        self.assertEqual(standings[1][0]['team'], self.tournament_team1)
        self.assertEqual(standings[1][0]['played'], 1)
        self.assertEqual(standings[1][0]['wins'], 1)
        self.assertEqual(standings[1][0]['points'], 3)
        self.assertEqual(standings[1][0]['goals_for'], 0)
        self.assertEqual(standings[1][0]['goals_against'], 0)

        # Team2 should be second with 0 points (loss)
        self.assertEqual(standings[1][1]['team'], self.tournament_team2)
        self.assertEqual(standings[1][1]['played'], 1)
        self.assertEqual(standings[1][1]['losses'], 1)
        self.assertEqual(standings[1][1]['points'], 0)
        self.assertEqual(standings[1][1]['goals_for'], 0)
        self.assertEqual(standings[1][1]['goals_against'], 0)

    def test_standings_with_team2_win(self):
        """Test standings when team2 wins a match."""
        # Arrange
        self.group1_match.status = 'completed'
        self.group1_match.winner = 2  # team2 wins
        self.group1_match.save()

        # Act
        standings = calculate_group_standings(self.tournament)

        # Assert
        # Team2 should be first with 3 points (win)
        self.assertEqual(standings[1][0]['team'], self.tournament_team2)
        self.assertEqual(standings[1][0]['played'], 1)
        self.assertEqual(standings[1][0]['wins'], 1)
        self.assertEqual(standings[1][0]['points'], 3)
        self.assertEqual(standings[1][0]['goals_for'], 0)
        self.assertEqual(standings[1][0]['goals_against'], 0)

        # Team1 should be second with 0 points (loss)
        self.assertEqual(standings[1][1]['team'], self.tournament_team1)
        self.assertEqual(standings[1][1]['played'], 1)
        self.assertEqual(standings[1][1]['losses'], 1)
        self.assertEqual(standings[1][1]['points'], 0)
        self.assertEqual(standings[1][1]['goals_for'], 0)
        self.assertEqual(standings[1][1]['goals_against'], 0)

    def test_standings_with_draw(self):
        """Test standings when match ends in a draw."""
        # Arrange
        self.group1_match.status = 'completed'
        self.group1_match.winner = 0  # draw
        self.group1_match.save()

        # Act
        standings = calculate_group_standings(self.tournament)

        # Assert - both teams should have 1 point (draw)
        self.assertEqual(standings[1][0]['team'], self.tournament_team1)
        self.assertEqual(standings[1][0]['played'], 1)
        self.assertEqual(standings[1][0]['draws'], 1)
        self.assertEqual(standings[1][0]['points'], 1)

        self.assertEqual(standings[1][1]['team'], self.tournament_team2)
        self.assertEqual(standings[1][1]['played'], 1)
        self.assertEqual(standings[1][1]['draws'], 1)
        self.assertEqual(standings[1][1]['points'], 1)
