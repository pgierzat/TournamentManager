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
from datetime import date
from django.utils import timezone

class MatchGenerationTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="12345")
        self.player = Player.objects.create(nick="testplayer")
        self.account = Account.objects.create(
            user=self.user,
            player=self.player,
            birth_date=date(2000, 1, 1),
        )
        self.discipline = Discipline.objects.create(name="Test Discipline")
        self.tournament = Tournament.objects.create(
            name="Test Tournament",
            discipline=self.discipline,
            tournament_mode="bracket",
            size=4,
            starting_size=4,
            owner=self.player,
            status="scheduled",
            start_date=timezone.now().date(),
        )
        self.teams = []
        self.tournament_teams = []
        # Create 4 teams
        for i in range(4):
            player = Player.objects.create(nick=f"teamowner{i}")
            user = User.objects.create_user(username=f"user{i}", password="123")
            team_owner = Account.objects.create(
                user=user,
                player=player,
                birth_date=date(2000, 1, 1),
            )
            team = Team.objects.create(name=f"Team {i}", owner=team_owner)
            tt = TournamentTeam.objects.create(
                tournament=self.tournament,
                team=team,
                discipline=self.discipline,
            )
            self.teams.append(team)
            self.tournament_teams.append(tt)

        # Create two round‑1 games in setup so they exist before recreating
        Game.objects.all().delete()
        self.games = [
            Game.objects.create(
                tournament=self.tournament,
                team1=self.tournament_teams[0],
                team2=self.tournament_teams[1],
                winner=1,
                date=timezone.now().date(),
                round=1,
            ),
            Game.objects.create(
                tournament=self.tournament,
                team1=self.tournament_teams[2],
                team2=self.tournament_teams[3],
                winner=1,
                date=timezone.now().date(),
                round=1,
            ),
        ]

    def test_generate_matches_bracket(self):
        self.tournament.structure = [
            [self.teams[0].id, self.teams[1].id],
            [self.teams[2].id, self.teams[3].id],
        ]
        self.tournament.save()

        generated = generate_matches_bracket(self.tournament)
        self.assertEqual(len(generated), 2)
        for g in generated:
            self.assertEqual(g.round, 1)
            self.assertTrue(g.is_knockout)
            self.assertEqual(g.tournament, self.tournament)

        g0 = generated[0]
        self.assertEqual(g0.team1.team.id, self.teams[0].id)
        self.assertEqual(g0.team2.team.id, self.teams[1].id)

    def test_generate_matches_bracket_with_byes(self):
        self.tournament.structure = [
            [self.teams[0].id, self.teams[1].id],
            [self.teams[2].id],  # bye for team 2
        ]
        self.tournament.save()

        generated = generate_matches_bracket(self.tournament)
        self.assertEqual(len(generated), 2)

        g0, g1 = generated
        # normal match
        self.assertEqual(g0.team1.team.id, self.teams[0].id)
        self.assertEqual(g0.team2.team.id, self.teams[1].id)
        self.assertIsNone(g0.winner)
        self.assertEqual(g0.round, 1)

        # bye match
        self.assertEqual(g1.team1.team.id, self.teams[2].id)
        self.assertIsNone(g1.team2)
        self.assertEqual(g1.winner, 1)
        self.assertEqual(g1.round, 1)

    def test_generate_matches_bracket_with_empty_structure(self):
        self.tournament.structure = []
        self.tournament.save()

        generated = generate_matches_bracket(self.tournament)
        self.assertEqual(len(generated), 0)
        # only the setUp games remain
        self.assertEqual(Game.objects.filter(tournament=self.tournament).count(), 2)

    def test_generate_matches_bracket_complex_structure(self):
        # create additional teams to reach 8 total
        for i in range(4, 8):
            player = Player.objects.create(nick=f"teamowner{i}")
            user = User.objects.create_user(username=f"user{i}", password="123")
            acc = Account.objects.create(
                user=user,
                player=player,
                birth_date=date(2000, 1, 1),
            )
            team = Team.objects.create(name=f"Team {i}", owner=acc)
            tt = TournamentTeam.objects.create(
                tournament=self.tournament,
                team=team,
                discipline=self.discipline,
            )
            self.teams.append(team)
            self.tournament_teams.append(tt)

        self.tournament.structure = [
            [self.teams[0].id, self.teams[1].id],
            [self.teams[2].id],
            [self.teams[3].id, self.teams[4].id],
            [self.teams[5].id, self.teams[6].id],
        ]
        self.tournament.size = 8
        self.tournament.save()

        generated = generate_matches_bracket(self.tournament)
        self.assertEqual(len(generated), 4)

        bye = generated[1]
        self.assertEqual(bye.team1.team.id, self.teams[2].id)
        self.assertIsNone(bye.team2)
        self.assertEqual(bye.winner, 1)
        for g in generated:
            self.assertEqual(g.tournament, self.tournament)

    def test_generate_matches_from_winners_bracket(self):
        generated = generate_from_winners_bracket(self.games)
        self.assertEqual(len(generated), 1)
        g = generated[0]
        self.assertEqual(g.tournament, self.tournament)
        self.assertEqual(g.team1.team.id, self.teams[0].id)
        self.assertEqual(g.team2.team.id, self.teams[2].id)
        self.assertEqual(g.round, 2)

    def test_generate_matches_league(self):
        self.tournament.tournament_mode = "league"
        self.tournament.size = 4
        self.tournament.structure = [[tt.id for tt in self.tournament_teams[:4]]]
        self.tournament.save()

        generated = generate_matches_league(self.tournament)
        # round‑robin 4 teams = 6 matches
        self.assertEqual(len(generated), 6)
        for g in generated:
            self.assertEqual(g.tournament, self.tournament)
            self.assertEqual(g.round, 1)
            self.assertIsNotNone(g.team1)
            self.assertIsNotNone(g.team2)

        seen = set()
        for g in generated:
            t1 = g.team1.id
            t2 = g.team2.id
            pair = tuple(sorted([t1, t2]))
            self.assertNotIn(pair, seen)
            seen.add(pair)

        # each team plays 3 matches
        counts = {}
        for g in generated:
            for tt in (g.team1.id, g.team2.id):
                counts[tt] = counts.get(tt, 0) + 1
        for tt_id, cnt in counts.items():
            self.assertEqual(cnt, 3)
