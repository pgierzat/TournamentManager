from core.models import TeamPlayer, Player, Team, Account
from player.exceptions import VirtualPlayerCannotBeOwner, VirtualPlayerCannotBeManager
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

def calculate_team_games_statistics(games):
    no_games = len(games)
    won = 0
    lost = 0
    first_depth_points_won = 0
    first_depth_points_lost = 0
    for game in games:
        won += random.choice([0, 1])
        first_depth_points_won += random.choice([0, 1, 2, 3])
        first_depth_points_lost += random.choice([0, 1, 2, 3])
        
    lost = no_games - won

    summary = {
        "games": no_games,
        "wins": won,
        "losses": lost,
        "first_depth_points_won": first_depth_points_won,
        "first_depth_points_lost": first_depth_points_lost 
    }

    return summary

