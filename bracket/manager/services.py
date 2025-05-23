from core.models import Game, TournamentTeam, Tournament
from datetime import datetime
from django.utils import timezone

def generate_matches_bracket(tournament):
    games = []
    for match in tournament.structure:
        team1 = TournamentTeam.objects.get(tournament=tournament, id=match[0])
        team2 = TournamentTeam.objects.get(tournament=tournament, id=match[1])
        game = Game.objects.create(tournament=tournament, team1=team1, team2=team2, date=timezone.now().date())
        games.append(game)
    return games


def generate_from_winners_bracket(games):
    for game in games: