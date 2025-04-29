from django.urls import path
from . import views

app_name = "core"

urlpatterns = [
    path('', views.index, name='index'),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.register_view, name="register"),
    path("tournaments/", views.tournaments_view, name="tournaments"),
    path("teams/", views.teams_view, name="teams"),
]