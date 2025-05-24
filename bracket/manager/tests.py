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
            size=4,
            team_size=5,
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

