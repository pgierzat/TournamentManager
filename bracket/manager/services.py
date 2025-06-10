from core.models import Game, TournamentTeam, Tournament
from datetime import datetime
from django.utils import timezone
from django.db.models import Q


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


def calculate_league_standings(tournament):
    """Calculate the current standings for a league tournament."""
    teams = TournamentTeam.objects.filter(tournament=tournament)
    standings = []

    for team in teams:
        team_games = Game.objects.filter(
            Q(team1=team) | Q(team2=team),
            tournament=tournament
        )

        played = team_games.filter(status='completed').count()
        wins = 0
        draws = 0
        losses = 0
        points = 0
        goals_for = 0
        goals_against = 0

        for game in team_games.filter(status='completed'):
            if game.team1 == team:
                goals_for += game.score1 or 0
                goals_against += game.score2 or 0
                if game.winner == game.team1:
                    wins += 1
                    points += tournament.points_win
                elif game.winner == game.team2:
                    losses += 1
                    points += tournament.points_loss
                else:
                    draws += 1
                    points += tournament.points_draw
            else:
                goals_for += game.score2 or 0
                goals_against += game.score1 or 0
                if game.winner == game.team2:
                    wins += 1
                    points += tournament.points_win
                elif game.winner == game.team1:
                    losses += 1
                    points += tournament.points_loss
                else:
                    draws += 1
                    points += tournament.points_draw

        standings.append({
            'team': team,
            'played': played,
            'wins': wins,
            'draws': draws,
            'losses': losses,
            'goals_for': goals_for,
            'goals_against': goals_against,
            'goal_difference': goals_for - goals_against,
            'points': points
        })

    standings.sort(key=lambda x: (-x['points'], -x['goal_difference'], -x['goals_for']))

    for i, team in enumerate(standings):
        team['position'] = i + 1

    return standings