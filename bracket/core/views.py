from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from core.models import Player, Account
from core.models import FriendInvitation, Friend
from django.db.models import Q


def index(request):
    return render(request, "core/core/index.html")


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


@login_required
def profile_view(request, user_id=None):
    if user_id is None:
        profile_user = request.user
        is_own_profile = True
    else:
        try:
            profile_user = User.objects.get(id=user_id)
            is_own_profile = profile_user == request.user
        except User.DoesNotExist:
            messages.error(request, "User not found")
            return redirect("core:index")

    try:
        account = Account.objects.get(user=profile_user)
        player = account.player
    except (Account.DoesNotExist, Player.DoesNotExist):
        messages.error(request, "User profile not set up properly")
        return redirect("core:index")

    is_friend = False
    if not is_own_profile:
        try:
            current_account = Account.objects.get(user=request.user)
            is_friend = Friend.objects.filter(
                Q(friend1=current_account, friend2=account)
                | Q(friend1=account, friend2=current_account)
            ).exists()
        except Account.DoesNotExist:
            pass

    context = {
        "profile_user": profile_user,
        "account": account,
        "player": player,
        "is_own_profile": is_own_profile,
        "is_friend": is_friend,
    }

    return render(request, "core/profile.html", context)


@login_required
def friends_view(request):
    """
    View for displaying friends, friend requests, and handling friend searches
    """
    current_user = request.user
    search_query = request.GET.get("query", "")
    search_results = []

    try:
        current_account = Account.objects.get(user=current_user)
    except Account.DoesNotExist:
        messages.error(request, "You don't have an account set up properly")
        return redirect("core:index")

    if request.method == "POST" and "remove_friend" in request.POST:
        friend_id = request.POST.get("friend_id")
        if friend_id:
            try:
                friend_user = User.objects.get(id=friend_id)
                friend_account = Account.objects.get(user=friend_user)

                friendship = Friend.objects.filter(
                    (Q(friend1=current_account) & Q(friend2=friend_account))
                    | (Q(friend1=friend_account) & Q(friend2=current_account))
                ).first()

                if friendship:
                    friendship.delete()
                    messages.success(
                        request,
                        f"Removed {friend_user.username} from your friends list",
                    )
                else:
                    messages.error(request, "Friendship not found")
            except User.DoesNotExist:
                messages.error(request, "User not found")
            except Account.DoesNotExist:
                messages.error(request, "User account not found")
            except Exception as e:
                messages.error(request, f"Error removing friend: {str(e)}")

    try:
        friends = Friend.objects.filter(
            Q(friend1=current_account) | Q(friend2=current_account)
        )

        friend_users = []
        for friendship in friends:
            if friendship.friend1.user == current_user:
                friend_users.append(friendship.friend2.user)
            else:
                friend_users.append(friendship.friend1.user)
    except Exception as e:
        friend_users = []
        print(f"Error retrieving friends: {e}")

    try:
        pending_invitations = FriendInvitation.objects.filter(
            invited__user=current_user, status="pending"
        )
    except Exception as e:
        pending_invitations = []
        print(f"Error retrieving pending invitations: {e}")

    if search_query and len(search_query) >= 3:
        try:
            matching_users = (
                User.objects.filter(
                    Q(username__icontains=search_query)
                    | Q(first_name__icontains=search_query)
                    | Q(last_name__icontains=search_query)
                    | Q(email__icontains=search_query)
                )
                .exclude(id=current_user.id)
                .exclude(id__in=[user.id for user in friend_users])[:10]
            )

            for user in matching_users:
                try:
                    account = Account.objects.get(user=user)
                    player = account.player

                    pending_request = FriendInvitation.objects.filter(
                        Q(inviting=current_account, invited__user=user)
                        | Q(inviting__user=user, invited=current_account),
                        status="pending",
                    ).exists()

                    search_results.append(
                        {
                            "user": user,
                            "player": player,
                            "account": account,
                            "pending_request": pending_request,
                        }
                    )
                except Account.DoesNotExist:
                    pass
                except Player.DoesNotExist:
                    pass

        except Exception as e:
            messages.error(request, f"Error searching for users: {e}")

    context = {
        "search_query": search_query,
        "search_results": search_results,
        "friend_users": friend_users,
        "pending_invitations": pending_invitations,
    }

    return render(request, "core/friends.html", context)


def players_view(request):
    return render(request, "core/players.html")


@login_required
def profile_view(request, user_id=None):
    if user_id is None:
        profile_user = request.user
        is_own_profile = True
    else:
        try:
            profile_user = User.objects.get(id=user_id)
            is_own_profile = profile_user == request.user
        except User.DoesNotExist:
            messages.error(request, "User not found")
            return redirect("core:index")

    try:
        account = Account.objects.get(user=profile_user)
        player = account.player
    except (Account.DoesNotExist, Player.DoesNotExist):
        messages.error(request, "User profile not set up properly")
        return redirect("core:index")

    is_friend = False
    if not is_own_profile:
        try:
            current_account = Account.objects.get(user=request.user)
            is_friend = Friend.objects.filter(
                Q(friend1=current_account, friend2=account)
                | Q(friend1=account, friend2=current_account)
            ).exists()
        except Account.DoesNotExist:
            pass

    context = {
        "profile_user": profile_user,
        "account": account,
        "player": player,
        "is_own_profile": is_own_profile,
        "is_friend": is_friend,
    }

    return render(request, "core/profile.html", context)


@login_required
def friends_view(request):
    """
    View for displaying friends, friend requests, and handling friend searches
    """
    current_user = request.user
    search_query = request.GET.get("query", "")
    search_results = []

    try:
        current_account = Account.objects.get(user=current_user)
    except Account.DoesNotExist:
        messages.error(request, "You don't have an account set up properly")
        return redirect("core:index")

    if request.method == "POST" and "remove_friend" in request.POST:
        friend_id = request.POST.get("friend_id")
        if friend_id:
            try:
                friend_user = User.objects.get(id=friend_id)
                friend_account = Account.objects.get(user=friend_user)

                friendship = Friend.objects.filter(
                    (Q(friend1=current_account) & Q(friend2=friend_account))
                    | (Q(friend1=friend_account) & Q(friend2=current_account))
                ).first()

                if friendship:
                    friendship.delete()
                    messages.success(
                        request,
                        f"Removed {friend_user.username} from your friends list",
                    )
                else:
                    messages.error(request, "Friendship not found")
            except User.DoesNotExist:
                messages.error(request, "User not found")
            except Account.DoesNotExist:
                messages.error(request, "User account not found")
            except Exception as e:
                messages.error(request, f"Error removing friend: {str(e)}")

    try:
        friends = Friend.objects.filter(
            Q(friend1=current_account) | Q(friend2=current_account)
        )

        friend_users = []
        for friendship in friends:
            if friendship.friend1.user == current_user:
                friend_users.append(friendship.friend2.user)
            else:
                friend_users.append(friendship.friend1.user)
    except Exception as e:
        friend_users = []
        print(f"Error retrieving friends: {e}")

    try:
        pending_invitations = FriendInvitation.objects.filter(
            invited__user=current_user, status="pending"
        )
    except Exception as e:
        pending_invitations = []
        print(f"Error retrieving pending invitations: {e}")

    if search_query and len(search_query) >= 3:
        try:
            matching_users = (
                User.objects.filter(
                    Q(username__icontains=search_query)
                    | Q(first_name__icontains=search_query)
                    | Q(last_name__icontains=search_query)
                    | Q(email__icontains=search_query)
                )
                .exclude(id=current_user.id)
                .exclude(id__in=[user.id for user in friend_users])[:10]
            )

            for user in matching_users:
                try:
                    account = Account.objects.get(user=user)
                    player = account.player

                    pending_request = FriendInvitation.objects.filter(
                        Q(inviting=current_account, invited__user=user)
                        | Q(inviting__user=user, invited=current_account),
                        status="pending",
                    ).exists()

                    search_results.append(
                        {
                            "user": user,
                            "player": player,
                            "account": account,
                            "pending_request": pending_request,
                        }
                    )
                except Account.DoesNotExist:
                    pass
                except Player.DoesNotExist:
                    pass

        except Exception as e:
            messages.error(request, f"Error searching for users: {e}")

    context = {
        "search_query": search_query,
        "search_results": search_results,
        "friend_users": friend_users,
        "pending_invitations": pending_invitations,
    }

    return render(request, "core/friends.html", context)


def players_view(request):
    return render(request, "core/players.html")

def tournaments_view(request):
    return render(request, "core/tournaments.html")

def teams_view(request):
    return render(request, "core/teams.html")