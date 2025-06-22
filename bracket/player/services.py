from core.models import TeamPlayer, Player, Team, Account
from player.exceptions import VirtualPlayerCannotBeOwner, VirtualPlayerCannotBeManager
from core.services import game_result_for_team
import random


def change_team_role(team_id, player_id, role):
    player_account = Account.objects.filter(player__id=player_id).first()
    team = Team.objects.filter(id=team_id).first()
    current_owner = team.owner

    if current_owner.player_id == player_id:
        print("changed his own role")
        # Owner changed his own role
        previous_owner_player = current_owner.player
        set_new_team_owner(team)

        # Change previous owner to member
        change_player_role(previous_owner_player, team, role)

    else:
        print("owner change role of other player")
        # Owner changed role of other player
        if role == "owner":
            if player_account is None:
                # Virtual player cannot be owner
                raise VirtualPlayerCannotBeOwner(player_id)
            # Change team owner
            team.owner = player_account
            team.save()

            # Change previous owner TeamPlayer role to memeber
            change_player_role(team.owner.player, team, "member")

        if role == "manager":
            if player_account is None:
                # Virtual player cannot be manager
                raise VirtualPlayerCannotBeManager(player_id)
            # Change previous manager TeamPlayer role to member
            previous_manager = TeamPlayer.objects.filter(team=team, role="manager").first()
            if previous_manager:
                previous_manager.role = "member"
                previous_manager.save()

        # Change player role
        print("before change")
        change_player_role(player_account.player, team=team, new_role=role)
        print("return from call")
        print(player_account.player.nick)
        print(TeamPlayer.objects.filter(player=player_account.player, team=team).first().role)

def set_new_team_owner(team):
    print("setting new team owner")
    new_owner_account = None
    manager_team_player = TeamPlayer.objects.filter(team=team, role="manager").first()
    if manager_team_player:
        # Manager becomes owner if exists
        manager_team_player.role = "owner"
        manager_team_player.save()

        new_owner_account = Account.objects.filter(player=manager_team_player.player).first()
    else:
        # No team manager
        member_team_player = get_longest_standing_member(team.id)
        member_team_player.role = "owner"
        member_team_player.save()

        new_owner_account = Account.objects.filter(player=member_team_player.player).first()

    # Change team owner
    team.owner = new_owner_account
    team.save()

def change_player_role(player, team, new_role):
    team_player = TeamPlayer.objects.filter(player=player, team=team).first()
    team_player.role = new_role
    team_player.save()

def get_longest_standing_member(team_id):
    member = TeamPlayer.objects.filter(team_id=team_id, role="member").order_by("date_joined").first()
    return member

def calculate_team_games_statistics(team, games):
    # TODO caluclate real statistics
    no_games = len(games)
    wins = 0
    draws = 0
    losses = 0
    first_depth_points_won = 0
    first_depth_points_lost = 0
    for game in games:
        game_result = game_result_for_team(game, team)

        first_depth_result = game.result["result"]
        winner_goals = max(first_depth_result)
        loser_goals = min(first_depth_result)

        match game_result:
            case 1:
                wins += 1
                first_depth_points_won += winner_goals
                first_depth_points_lost += loser_goals
            case 0:
                draws += 1
                first_depth_points_won += winner_goals
                first_depth_points_lost += loser_goals
            case -1:
                losses += 1
                first_depth_points_won += loser_goals
                first_depth_points_lost += winner_goals
        
    summary = {
        "games": no_games,
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "first_depth_points_won": first_depth_points_won,
        "first_depth_points_lost": first_depth_points_lost
    }

    print(summary)

    return summary

def validate_result_format(result, depth):
    """
    Validate game result format based on tournament depth
    Returns bool indicating if format is valid
    """
    try:
        if not isinstance(result, dict) or 'result' not in result or 'details' not in result:
            return False

        match_result = result['result']
        if not isinstance(match_result, list) or len(match_result) != 2:
            return False

        if not all(isinstance(x, int) and x >= 0 for x in match_result):
            return False

        if depth == 1:
            if len(result['details']) > 0:
                return False
            return True

        sets = result['details']
        if not isinstance(sets, list) or len(sets) == 0:
            return False

        for set_result in sets:
            if not isinstance(set_result, dict) or 'result' not in set_result or 'details' not in set_result:
                return False
            
            set_scores = set_result['result']
            if not isinstance(set_scores, list) or len(set_scores) != 2:
                return False
            
            if not all(isinstance(x, int) and x >= 0 for x in set_scores):
                return False

            if depth == 3:
                games = set_result['details']
                if not isinstance(games, list) or len(games) == 0:
                    return False

                for game in games:
                    if not isinstance(game, dict) or 'result' not in game:
                        return False
                    
                    game_scores = game['result']
                    if not isinstance(game_scores, list) or len(game_scores) != 2:
                        return False
                    
                    if not all(isinstance(x, int) and x >= 0 for x in game_scores):
                        return False

                team1_games = sum(1 for g in games if g['result'][0] > g['result'][1])
                team2_games = sum(1 for g in games if g['result'][1] > g['result'][0])
                if set_scores != [team1_games, team2_games]:
                    return False

        team1_sets = sum(1 for s in sets if s['result'][0] > s['result'][1])
        team2_sets = sum(1 for s in sets if s['result'][1] > s['result'][0])
        if match_result != [team1_sets, team2_sets]:
            return False

        return True

    except Exception:
        return False
    
def get_winner_from_result(result):
    first_depth_result = result["result"]

    # Team1 won
    if first_depth_result[0] > first_depth_result[1]:
        return 1
    
    # Team2 won
    if first_depth_result[1] > first_depth_result[0]:
        return 2
    
    # Draw
    return 0
    
    