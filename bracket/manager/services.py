from pyexpat.errors import messages
from player.generator.bracket_generator import BracketGenerator
from player.generator.group_generator import GroupGenerator
from core.models import Game, TournamentTeam, Tournament, TeamStateTournament
from datetime import date, datetime
from django.utils import timezone


def generate_matches_bracket(tournament):
    games = []
    for match in tournament.structure:
        if len(match) == 1:
            team1 = TournamentTeam.objects.get(tournament=tournament, id=match[0])
            game = Game.objects.create(
                tournament=tournament,
                team1=team1,
                team2=None,
                date=timezone.now().date(),
                winner=1,
                round=1
            )
            games.append(game)
        else:
            team1 = TournamentTeam.objects.get(tournament=tournament, id=match[0])
            team2 = TournamentTeam.objects.get(tournament=tournament, id=match[1])
            game = Game.objects.create(
                tournament=tournament, team1=team1, team2=team2, date=timezone.now().date(), round=1
            )
            games.append(game)
    return games

def generate_from_winners_bracket(games):
    tournament = games[0].tournament
    if not games:
        return []
    current_round = games[0].round if games[0].round is not None else 1
    next_round = current_round + 1
    winner_games = []
    i = 0
    while i + 1 < len(games):
        winner_id1 = games[i].winner
        if winner_id1 == 0:
            return f"Game {i} ended with a draw, resolve conflict to generate properly"
        elif winner_id1 == 1:
            winner1 = TournamentTeam.objects.get(
                tournament=tournament, id=games[i].team1.id
            )
        else:
            winner1 = TournamentTeam.objects.get(
                tournament=tournament, id=games[i].team2.id
            )

        winner_id2 = games[i + 1].winner
        if winner_id2 == 0:
            return (
                f"Game {i + 1} ended with a draw, resolve conflict to generate properly"
            )
        elif winner_id2 == 1:
            winner2 = TournamentTeam.objects.get(
                tournament=tournament, id=games[i + 1].team1.id
            )
        else:
            winner2 = TournamentTeam.objects.get(
                tournament=tournament, id=games[i + 1].team2.id
            )

        game = Game.objects.create(
            tournament=tournament,
            team1=winner1,
            team2=winner2,
            date=timezone.now().date(),
            round=next_round,
            is_knockout=True
        )
        winner_games.append(game)
        i += 2
    return winner_games


def generate_matches_league(tournament):
    games = []
    for group_idx, group in enumerate(tournament.structure):
        group_num = group_idx + 1
        left = 0
        right = 1

        while left < len(group) - 1:
            team1 = TournamentTeam.objects.get(tournament=tournament, id=group[left])
            team2 = TournamentTeam.objects.get(tournament=tournament, id=group[right])
            game = Game.objects.create(
                tournament=tournament, team1=team1, team2=team2, date=None, round=1, group=group_num, is_knockout=False
            )
            games.append(game)
            right += 1
            if right >= len(group):
                left += 1
                right = left + 1
    return games

def generate_team_states_tournament(tournament, tournament_team, team_players):
    starting = tournament.starting_size
    bench = tournament.bench_size
    
    for player in team_players:
        if starting:
            status = "starting"
            starting -= 1
        elif bench:
            status = "bench"
            bench -=1
        else:
            status = "out"

        TeamStateTournament.objects.create(
            tournament=tournament,
            tournament_team=tournament_team,
            team_player=player,
            status=status
        )

def check_tournament_registration_deadline(request, tournament, redirect):
    current_date = date.today()
    if (
        tournament.registration_deadline
        and tournament.registration_deadline < current_date
    ):
        tournament.status = "ongoing"
        if tournament.tournament_mode == "bracket":
            generator = BracketGenerator(
                TournamentTeam.objects.filter(tournament=tournament)
            )
            tournament.structure = generator.generate()
        else:
            generator = GroupGenerator(
                TournamentTeam.objects.filter(tournament=tournament)
            )
            tournament.structure = generator.generate()
        tournament.save()
        messages.error(
            request,
            f"Registration for {tournament.name} has closed. The deadline was {tournament.registration_deadline}.",
        )
        return redirect(redirect)

def add_team_to_tournament(team, team_players, tournament):
    # Join without request if tournament is public
    tournament_team = TournamentTeam.objects.create(
        tournament=tournament,
        team=team,
        discipline=tournament.discipline,
    )
    # Generating TeamStateGame for every team player
    generate_team_states_tournament(
        tournament=tournament,
        tournament_team=tournament_team,
        team_players=team_players
    )