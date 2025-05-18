from django.urls import path
from . import views

app_name = "manager"

urlpatterns = [
    path("create-tournament/", views.create_tournament_view, name="create-tournament"),
    path("join-tournament/", views.join_tournament_view, name="join-tournament"),
    path("manage-tournament/", views.manage_tournament_view, name="manage-tournament"),
    path("ladder_details/", views.create_ladder_view, name="ladder-tournament"),
    path(
        "laddergroups_details/",
        views.create_laddergroups_view,
        name="laddergroups-tournament",
    ),
    path("league_details/", views.create_league_view, name="league-tournament"),
    path(
        "join_tournament_team/", views.join_tournament_view, name="join_tournament_team"
    ),
]
