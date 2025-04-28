from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.models import User
from core.models import Player, Account


def index(request):
    return render(request, "core/index.html")


def login_view(request):
    if request.method == "POST":
        email_or_username = request.POST.get("inputEmail")
        password = request.POST.get("inputPassword")

        user = authenticate(request, username=email_or_username, password=password)

        if user is not None:
            login(request, user)
            return redirect("/")
        else:
            messages.error(request, "Invalid email/username or password")

    return render(request, "core/login.html")


def logout_view(request):
    logout(request)
    return redirect("/")


def register_view(request):
    if request.method == "POST":
        username = request.POST.get("inputUsername")
        email = request.POST.get("inputEmail")
        password = request.POST.get("inputPassword")
        confirm_password = request.POST.get("inputPasswordConfirm")
        first_name = request.POST.get("inputFirstName")
        last_name = request.POST.get("inputLastName")
        birth_date = request.POST.get("inputBirthDate")

        if password != confirm_password:
            messages.error(request, "Passwords do not match")
            return render(request, "core/register.html")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
            return render(request, "core/register.html")

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists")
            return render(request, "core/register.html")

        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )

            player = Player.objects.create(nick=username)

            account = Account.objects.create(
                user=user,
                birth_date=birth_date,
                player=player,
            )

            login(request, user, backend="login.backends.EmailBackend")
            messages.success(request, "Registration successful!")
            return redirect("/")

        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")

    return render(request, "core/register.html")

def tournaments_view(request):
    return render(request, "core/tournaments.html")

def teams_view(request):
    return render(request, "core/teams.html")