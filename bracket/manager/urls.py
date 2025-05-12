from django.urls import path
from . import views

app_name = "manager"

urlpatterns = [
    path("create-tournament/", views.create_tournament_view, name="create-tournament"),
    path("join-tournament", views.join_tournament_view, name="join-tournament"),
    path("manage-tournament", views.manage_tournament_view, name="manage-tournament"),
]
