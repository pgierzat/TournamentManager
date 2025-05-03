from core.models import TeamPlayer, Player, Team, Account
from player.exceptions import VirtualPlayerCannotBeOwner, VirtualPlayerCannotBeManager


def change_team_role(team_id, player_id, role):
    account = Account.objects.filter(player__id=player_id).first()
    team = Team.objects.filter(id=team_id).first()
    owner = team.owner
    if owner.id == player_id:
        # Owner changed his own role
        manager_team_player = TeamPlayer.objects.filter(team=team, role="manager").first()
        if manager_team_player:
            # Manager becomes owner if exists     
            manager_team_player.role = "owner"
            manager_team_player.save()

            # Change team owner
            manager_account = Account.objects.filter(player=manager_team_player.player).first()
            team.owner = manager_account
            team.save()
        else:
            # No team manager
            member_team_player = get_longest_standing_member(team_id)
            member_team_player.role = "owner"
            member_team_player.save()

            member_account = Account.objects.filter(player=member_team_player.player).first()
            team.owner = member_account
            team.save()

        # Change previous owner to member
        owner_team_player = TeamPlayer.objects.filter(team=team, player=owner.player).first()
        owner_team_player.role = role
        owner_team_player.save()

    else:
        # Owner changed role of other player 
        if role == "owner":
            if account is None:
                # Virtual player cannot be owner
                raise VirtualPlayerCannotBeOwner(player_id)
            # Change team owner
            team.owner = account
            team.save()

            # Change previous owner TeamPlayer role to memeber
            owner_team_player = TeamPlayer.objects.filter(player=owner.player).first()
            owner_team_player.role = "member"
            owner_team_player.save()

        if role == "manager":
            if account is None:
                # Virtual player cannot be manager
                raise VirtualPlayerCannotBeManager(player_id)
            # Change previous manager TeamPlayer role to member
            previous_manager = TeamPlayer.objects.filter(role="manager").first()
            if previous_manager:
                previous_manager.role = "member"
                previous_manager.save()

        # Change player role
        team_player = TeamPlayer.objects.filter(player=account.player, team=team).first()
        team_player.role = role
        team_player.save()

def get_longest_standing_member(team_id):
    member = TeamPlayer.objects.filter(team_id=team_id, role="member").order_by("date_joined").first()
    return member


