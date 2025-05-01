from django.urls import path
from . import views

app_name = "player"

urlpatterns = [
    path("create-team/", views.create_team_view, name="create_team"),
    path("join-team/", views.join_team_view, name="join_team"),
    path("join-team-request/", views.join_team_request_view, name="join_team_request"),
    path("cancel-join-team-request/", views.cancel_join_team_request_view, name="cancel_join_team_request"),
]