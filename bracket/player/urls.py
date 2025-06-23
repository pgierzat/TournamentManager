from django.urls import path
from . import views

app_name = "player"

urlpatterns = [
    path("create-team/", views.create_team_view, name="create_team"),
    path("join-team/", views.join_team_view, name="join_team"),
    path("team/<int:team_id>/", views.team_view, name="team"),
    path("manage-team/<int:team_id>/", views.manage_team_view, name="manage_team"),
    path("leave-team/", views.leave_team_view, name="leave_team"),
    path("join-team-request/", views.join_team_request_view, name="join_team_request"),
    path("cancel-join-team-request/", views.cancel_join_team_request_view, name="cancel_join_team_request"),
    path("accept-join-team-request/", views.accept_join_team_request_view, name="accept_join_team_request"),
    path("reject-join-team-request/", views.reject_join_team_request_view, name="reject_join_team_request"),
    path("leave-team/", views.leave_team_view, name="leave_team"),
    path("my-teams/", views.my_teams_view, name="my_teams"),
    path("game/<int:game_id>/", views.game_view, name="game"),
    path("game/<int:game_id>/save-result", views.save_game_result, name="save_game_result"),
    path("game/<int:game_id>/statistic/", views.update_statistic_view, name="statistic"),
    path("team/<int:team_id>/add-virtual-player/", views.add_virtual_player_view, name="add_virtual_player"),
    path("game/<int:game_id>/statistic/<int:statistic_id>/", views.delete_statistic_view, name="delete_statistic"),
    path("tournament/team/<int:team_id>", views.team_tournament_view, name="team_composition"),
    path("accept-join-tournament-request/", views.accept_join_tournament_request_view, name="accept_join_tournament_request"),
    path("reject-join-tournament-request/", views.reject_join_tournament_request_view, name="reject_join_tournament_request"),
    path("sent-tournament-invitation/", views.sent_tournament_invitation_view, name="sent_tournament_invitation"),
    path("accept-tournament-invitation/", views.accept_tournament_invitation_view, name="accept_tournament_invitation"),
    path("reject-tournament-invitation/", views.reject_tournament_invitation_view, name="reject_tournament_invitation"),
]