from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from core.models import Player, Account
from core.models import FriendInvitation, Friend, Team
from django.db.models import Q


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
