from django.urls import path
from . import views

app_name = "core"

urlpatterns = [
    path("", views.index, name="index"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.register_view, name="register"),
    path("tournaments/", views.tournaments_view, name="tournaments"),
    path("teams/", views.teams_view, name="teams"),
    path("profile/", views.profile_view, name="profile"),
    path("profile/<int:user_id>/", views.profile_view, name="profile_view"),
    path("friends/", views.friends_view, name="friends"),
    path("players/", views.players_view, name="players"),
    path("send-friend-request/", views.send_friend_request, name="send_friend_request"),
]
