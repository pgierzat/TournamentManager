from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from core.models import Player, Account
from core.models import FriendInvitation, Friend, Team, JoinTeamRequest
from django.db.models import Q

@login_required(login_url='core:login')
def create_team_view(request):
    if request.method == "POST":
        name = request.POST.get("inputTeamName")

        try:
            account = Account.objects.filter(user=request.user).first()

            if Team.objects.filter(owner=account, name=name).exists():
                messages.error(request, "You already have team name " + name)
                return redirect("player:create-team")

            team = Team.objects.create(
                owner=account,
                name=name
            )

            messages.success(request, "Creating team successful!")
            return redirect("player:create-team")

        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")

    return render(request, "create-team.html")

@login_required(login_url='core:login')
def join_team_view(request):
    current_user = request.user
    user_account = Account.objects.filter(user=current_user).first()
    user_player = user_account.player
    search_query = request.GET.get("query", "")
    search_results = []

    try:
        current_account = Account.objects.get(user=current_user)
    except Account.DoesNotExist:
        messages.error(request, "You don't have an account set up properly")
        return redirect("core:index")

    # if request.method == "POST" and "remove_friend" in request.POST:
    #     friend_id = request.POST.get("friend_id")
    #     if friend_id:
    #         try:
    #             friend_user = User.objects.get(id=friend_id)
    #             friend_account = Account.objects.get(user=friend_user)

    #             friendship = Friend.objects.filter(
    #                 (Q(friend1=current_account) & Q(friend2=friend_account))
    #                 | (Q(friend1=friend_account) & Q(friend2=current_account))
    #             ).first()

    #             if friendship:
    #                 friendship.delete()
    #                 messages.success(
    #                     request,
    #                     f"Removed {friend_user.username} from your friends list",
    #                 )
    #             else:
    #                 messages.error(request, "Friendship not found")
    #         except User.DoesNotExist:
    #             messages.error(request, "User not found")
    #         except Account.DoesNotExist:
    #             messages.error(request, "User account not found")
    #         except Exception as e:
    #             messages.error(request, f"Error removing friend: {str(e)}")

    # try:
    #     friends = Friend.objects.filter(
    #         Q(friend1=current_account) | Q(friend2=current_account)
    #     )

    #     friend_users = []
    #     for friendship in friends:
    #         if friendship.friend1.user == current_user:
    #             friend_users.append(friendship.friend2.user)
    #         else:
    #             friend_users.append(friendship.friend1.user)
    # except Exception as e:
    #     friend_users = []
    #     print(f"Error retrieving friends: {e}")

    # try:
    #     pending_invitations = .objects.filter(
    #         invited__user=current_user, status="pending"
    #     )
    # except Exception as e:
    #     pending_invitations = []
    #     print(f"Error retrieving pending invitations: {e}")
    


    if search_query and len(search_query) >= 3:
        try:
            # user_teams = Team.objects.filter(members=current_account)

            # Search for teams
            matching_teams = Team.objects.filter(
                Q(name__icontains=search_query) | 
                Q(owner__user__username__icontains=search_query)
            # ).exclude(
            #     id__in=user_teams.values_list('id', flat=True)  # Exclude teams user is member of
            ).distinct()[:10]

            for team in matching_teams:
                #Finding pending requests 
                try:
                    user_pending_requests = JoinTeamRequest.objects.filter(
                        player=user_player, team=team, status="pending"
                    ).exists()
                    status = "pending" if user_pending_requests else "available"
                # except Exception as e:
                #     print(f"Error retrieving pending requests: {e}")
                # try:
                    search_results.append({
                        "team": team,
                        "owner": team.owner.user,
                        "status": status
                    })
                except Account.DoesNotExist:
                    pass

        except Exception as e:
            messages.error(request, f"Error searching for teams: {e}")
    
    context = {
        "search_query": search_query,
        "search_results": search_results,
        # "friend_users": friend_users,
        # "pending_invitations": pending_invitations,
    }

    # return render(request, "core/friends.html", context)
    return render(request, "join-team.html", context)

@login_required(login_url='core:login')
def join_team_request_view(request):
    if request.method == "POST":
        current_user = request.user
        account = Account.objects.filter(user=current_user).first()
        team_id = request.POST.get("team_id")
        team = Team.objects.filter(id=team_id).first()

        JoinTeamRequest.objects.create(
            player=account.player, 
            team=team,
            status="pending"
        )

    return redirect("player:join_team")
    