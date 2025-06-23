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
    path("tournament/<int:tournament_id>/", views.tournament_details_view, name="tournament-details"),
    path("tournament/<int:tournament_id>/close-registration/", views.close_registration_view, name="close-registration"),
    path("tournament/<int:tournament_id>/start/", views.start_tournament_view, name="start-tournament"),
    path("tournament/<int:tournament_id>/cancel/", views.cancel_tournament_view, name="cancel-tournament"),
    path("tournament/<int:tournament_id>/edit/", views.edit_tournament_view, name="edit-tournament"),
    path("tournament/<int:tournament_id>/invite-teams/", views.invite_teams_view, name="invite-teams"),
    path("tournament/<int:tournament_id>/manage-seeding/", views.manage_seeding_view, name="manage-seeding"),
    path("tournament/<int:tournament_id>/remove-team/<int:team_id>/", views.remove_team_view, name="remove-team"),
    path('tournament/<int:tournament_id>/generate-next-round/', views.generate_next_round_view, name='generate-next-round'),
    path('tournament/<int:tournament_id>/generate-knockout/', views.generate_knockout_bracket_view, name='generate-knockout'),
    path('tournament/<int:tournament_id>/complete/', views.complete_tournament_view, name='complete-tournament'),

]
