from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from core.models import Tournament, Discipline

# Create your views here.


@login_required(login_url="core:login")
def create_tournament_view(request):
    """
    View to select tournament type for creation
    """
    disciplines = Discipline.objects.all()

    context = {
        "disciplines": disciplines,
    }

    return render(request, "manager/create-tournament.html", context)


@login_required(login_url="core:login")
def join_tournament_view(request):
    return render(request, "manager/join-tournament.html")


@login_required(login_url="core:login")
def manage_tournament_view(request):
    return render(request, "manager/manage-tournament.html")


@login_required(login_url="core:login")
def create_ladder_view(request):
    return render(request, "manager/ladder-tournament.html")


@login_required(login_url="core:login")
def create_laddergroups_view(request):
    return render(request, "manager/laddergroups-tournament.html")


@login_required(login_url="core:login")
def create_league_view(request):
    return render(request, "manager/league-tournament.html")
