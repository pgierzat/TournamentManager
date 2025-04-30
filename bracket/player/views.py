from django.shortcuts import render

# Create your views here.


def create_team_view(request):
    return render(request, "create-team.html")