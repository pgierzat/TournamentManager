from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from core.models import Player, Account
from core.models import FriendInvitation, Friend, Team, JoinTeamRequest, TeamPlayer
from django.db.models import Q
from django.http import HttpResponse
import random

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
    print('query ', search_query)
    
    try:
        if search_query == "":
            ids = list(Team.objects.values_list('id', flat=True))
            random_team_ids = random.sample(ids, min(10, len(ids)))
            matching_teams = Team.objects.filter(
                id__in = random_team_ids
            )
            print("no matching teams", len(matching_teams))
        else:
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
                print("user pedning status ", user_pending_requests)
                status = "pending" if user_pending_requests else "available"
                print("status ", status)
           
                search_results.append({
                    "team": team,
                    "owner": team.owner.user,
                    "status": status
                })
                print('team ', team.name, team.owner.user.username, status)
            except Account.DoesNotExist:
                pass

    except Exception as e:
        messages.error(request, f"Error searching for teams: {e}")
    
    context = {
        "search_query": search_query,
        "search_results": search_results,
    }

    return render(request, "join-team.html", context)

@login_required(login_url='core:login')
def join_team_request_view(request):
    if request.method == "POST":
        user = request.user
        account = Account.objects.filter(user=user).first()

        team_id = request.POST.get("team_id")
        team = Team.objects.filter(id=team_id).first()

        next = request.POST.get("next")

        JoinTeamRequest.objects.create(
            player=account.player, 
            team=team,
            status="pending"
        )

    return redirect(next)

@login_required(login_url='core:login')
def cancel_join_team_request_view(request):
    if request.method == "POST":
        user = request.user
        account = Account.objects.filter(user=user).first()

        team_id = request.POST.get("team_id")
        team = Team.objects.filter(id=team_id).first()

        next = request.POST.get("next")
        
        pending_request = JoinTeamRequest.objects.filter(
            player=account.player,
            team=team
        )

        pending_request.delete()
        
    return redirect(next)

@login_required(login_url='core:login')
def leave_team(request):
    return redirect("player:team")

@login_required(login_url='core:login')
def team_view(request, team_id=None):
    team = Team.objects.filter(id=team_id).first()
    if not team:
        messages.error(request, "Team not found")
        return redirect("player:join_team")
    
    user = request.user
    account = Account.objects.filter(user=user).first()
    player = account.player

    print(team.owner.id, account.id)

    if team.owner == account:
        return redirect("player:manage_team")

    if TeamPlayer.objects.filter(player=player, team=team).exists():
        status = "member"
    elif JoinTeamRequest.objects.filter(player=player, team=team).exists():
        status = "pending"
    else:
        status = "available"

    team_players = list(TeamPlayer.objects.filter(team_id=team_id).all())

    for player in team_players:
        if player.role == "owner":
            owner = player

    team_players.remove(owner)
    team_players = [owner] + team_players

    context ={
        "team": team,
        "status": status,
        "team_players": team_players
    }
    print("status", status)

    return render(request, "team.html", context)
    
def manage_team_view(request):
    return HttpResponse("Manage team page")