from django.urls import path
from . import views

app_name = "player"

urlpatterns = [
    path("create-team/", views.create_team_view, name="create-team"),
]