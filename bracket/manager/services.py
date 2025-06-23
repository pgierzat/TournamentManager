from pyexpat.errors import messages
from player.generator.bracket_generator import BracketGenerator
from player.generator.group_generator import GroupGenerator
from core.models import Game, TournamentTeam, Tournament, TeamStateTournament
from datetime import date, datetime
from django.utils import timezone
from django.db.models import Q
from player.generator.bracket_generator import BracketGenerator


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
                if game.winner == 1:
                    wins += 1
                    points += tournament.points_win
                    goals_for += max(game.result["result"])
                    goals_against += min(game.result["result"])
                elif game.winner == game.team2:
                    losses += 1
                    points += tournament.points_loss
                    goals_for += min(game.result["result"])
                    goals_against += max(game.result["result"])
                else:
                    draws += 1
                    points += tournament.points_draw
                    goals_for += min(game.result["result"])
                    goals_against += max(game.result["result"])
            else:
                if game.winner == game.team2:
                    wins += 1
                    points += tournament.points_win
                    goals_for += max(game.result["result"])
                    goals_against += min(game.result["result"])
                elif game.winner == game.team1:
                    losses += 1
                    points += tournament.points_loss
                    goals_for += min(game.result["result"])
                    goals_against += max(game.result["result"])
                else:
                    draws += 1
                    points += tournament.points_draw
                    goals_for += min(game.result["result"])
                    goals_against += max(game.result["result"])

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



def calculate_group_standings(tournament, group_number=None):
    """Calculate standings for each group using tournament structure."""
    p_win = tournament.points_win
    p_draw = tournament.points_draw
    p_loss = tournament.points_loss
    if tournament.structure is None:
        return {}
    groups = {}
    for i, group_teams in enumerate(tournament.structure):
        print(group_teams)
        group_num = i + 1
        groups[group_num] = []
        for team_id in group_teams:
            team = TournamentTeam.objects.get(id=team_id, tournament=tournament)
            groups[group_num].append(team)

    group_standings = {}
    for group_num, teams in groups.items():
        standings = []
        for team in teams:
            team_games = Game.objects.filter(
                Q(team1=team) | Q(team2=team),
                tournament=tournament,
                is_knockout=False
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
                    if game.winner == 1:
                        wins += 1
                        points += p_win  # Standard points for a win
                    elif game.winner == 2:
                        losses += 1
                        points += p_loss
                    else:
                        draws += 1
                        points += p_draw  # Standard point for a draw
                else:
                    if game.winner == 2:
                        wins += 1
                        points += p_win
                    elif game.winner == 1:
                        losses += 1
                        points += p_loss
                    else:
                        draws += 1
                        points += p_draw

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

        # Add position
        for i, team in enumerate(standings):
            team['position'] = i + 1

        group_standings[group_num] = standings

    return group_standings

def generate_knockout_bracket(tournament):
    """Generate knockout matches based on group standings."""

    # Get group standings
    group_standings = calculate_group_standings(tournament)

    # Create a list of teams for the knockout stage
    knockout_teams = []
    seeded_teams = []

    # For each group, take the specified number of top teams
    # Add them to the knockout teams list in a way that 1st place teams are seeded
    for group_num, standings in group_standings.items():
        advancing_teams = standings[:tournament.teams_advancing]
        for i, team_data in enumerate(advancing_teams):
            team = team_data['team']
            # Teams that finished first in their groups should be seeded
            if i == 0:
                seeded_teams.append(team.id)
            knockout_teams.append(team.id)

    # Make sure we have the right number of teams
    expected_teams = tournament.group_count * tournament.teams_advancing
    if len(knockout_teams) != expected_teams:
        return f"Expected {expected_teams} teams for knockout stage, but got {len(knockout_teams)}"

    # Generate a bracket using the BracketGenerator
    generator = BracketGenerator(knockout_teams)

    # Use seeded generation if we have group winners (seeded teams)
    # This ensures top teams from each group are distributed evenly
    bracket = generator.generate(seeded=(len(seeded_teams) > 0), no_seeds=len(seeded_teams))

    # Create the games based on the generated bracket
    games = []
    for match in bracket:
        if len(match) == 1:
            # This is a bye
            team1 = TournamentTeam.objects.get(id=match[0], tournament=tournament)
            game = Game.objects.create(
                tournament=tournament,
                team1=team1,
                team2=None,
                round=1,
                is_knockout=True,
                winner=1,  # Team1 automatically wins in a bye
                date=timezone.now().date() + timezone.timedelta(days=1)
            )
        else:
            # Regular match
            team1 = TournamentTeam.objects.get(id=match[0], tournament=tournament)
            team2 = TournamentTeam.objects.get(id=match[1], tournament=tournament)
            game = Game.objects.create(
                tournament=tournament,
                team1=team1,
                team2=team2,
                round=1,
                is_knockout=True,
                date=timezone.now().date() + timezone.timedelta(days=1)
            )
        games.append(game)

    return games
