from django.urls import path
from . import views

app_name = "manager"

urlpatterns = [
    path("create-tournament/", views.create_tournament_view, name="create-tournament"),
]
