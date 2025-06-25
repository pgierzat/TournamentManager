from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from core.models import Player, Account, Game
from core.models import FriendInvitation, Friend, TeamStateGame, Discipline, Team, TeamPlayer, Statistic
from django.db.models import Q
from django.db import connection
from core.services import game_result_for_team_player
from django.core.serializers.json import DjangoJSONEncoder
import json
from collections import defaultdict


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


@login_required(login_url='core:login')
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
        account = Account.objects.select_related('player').get(user=profile_user)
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

    # Teams
    player_teams = list(
        TeamPlayer.objects.filter(
            player=player
        ).order_by("-date_joined")
    )
    # Get game results and basic stats (keep this for last games and win/loss calculation)
    games_played = TeamStateGame.objects.select_related(
        "tournament_team",
        "game__tournament__discipline",
        "team_player__team",
        "game__team1__team",
        "game__team1__team",
        "game__team2__team"
    ).filter(
        team_player__player=player
    ).order_by('-game__date')

    tournaments_played = set()
    played_disciplines = dict()
    
    last_games = []
    first_three = 3 # TO DELETE


    user_disciplines_names = set()
    wins = losses = draws = num_games = 0


    with connection.cursor() as cursor:
        query = """
        SELECT 
            d.name as discipline_name,
            pdgs.games_won,
            pdgs.games_lost,
            pdgs.games_drawn
        FROM player_discipline_game_stats pdgs
        JOIN disciplines d ON d."idDiscipline" = pdgs.discipline_id
        WHERE pdgs.player_id = %s
        ORDER BY d.name
        """
    
        cursor.execute(query, (player.id,))
        results = cursor.fetchall()
    


        # Build the disciplines_stats dictionary
        disciplines_stats = {}
        
        for row in results:
            discipline_name = row[0]  # or row['discipline_name'] if using RealDictCursor
            games_won = row[1]        # or row['games_won']
            games_lost = row[2]       # or row['games_lost']
            games_drawn = row[3]      # or row['games_drawn']
            
            # Calculate total games
            total_games = games_won + games_lost + games_drawn
            
            wins += games_won
            draws += games_drawn
            losses += games_lost
            num_games += total_games


            played_disciplines[discipline_name] = played_disciplines.get(discipline_name, 0) + total_games


            disciplines_stats[discipline_name] = {
                "games": total_games,
                "wins": games_won,
                "draws": games_drawn,
                "losses": games_lost,
                "stats": {}  # You can populate this with additional stats if needed
            }

        
        


    for game_state in games_played:
        game = game_state.game
        team_player = game_state.team_player
        discipline = game.tournament.discipline.name

        tournaments_played.add(game.tournament.id)

        # Consider optimization, move discipline to game

        if first_three:
            if game.result and "result" in game.result:
                result_str = f"{game.result['result'][0]}:{game.result['result'][1]}"
            else:
                result_str = "N/A"

            last_games.append({
                "date": game.date,
                "team1": game.team1.team.name,
                "team2": game.team2.team.name,
                "result": result_str,
                "home_game": game.team1.id == game_state.tournament_team.id,
                "discipline": discipline
            })

            first_three -= 1

    # Get aggregated statistics from the optimization table using raw SQL
    disciplines_stats_per_game = {discipine:{} for discipine in played_disciplines}
    
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT 
                d."name" as discipline_name,
                st."name" as statistic_name,
                pds."total_value",
                pds."games_played"
            FROM player_discipline_stats pds
            JOIN disciplines d ON d."idDiscipline" = pds."discipline_id"
            JOIN statistic_types st ON st."idStatisticType" = pds."statistic_type_id"
            WHERE pds."player_id" = %s
            ORDER BY d."name", st."name"
        """, [player.id])
        
        for row in cursor.fetchall():
            discipline_name, statistic_name, total_value, num_games_played = row
            
            # Initialize discipline stats if not exists
            disciplines_stats[discipline_name]["stats"][statistic_name] = total_value


            # Calculate per-game average
            if num_games_played > 0:
                disciplines_stats_per_game[discipline_name][statistic_name] = f"{total_value / num_games_played:.2f}"
            else:
                disciplines_stats_per_game[discipline_name][statistic_name] = "0.00"
            
    # Sorting disciplines starting from most played
    played_disciplines = dict(reversed(sorted(played_disciplines.items(), key=lambda item: item[1])))

    winrate_chart_data = [
        {'label': 'Wins', 'value': wins, 'color': 'green'},
        {'label': 'Losses', 'value': losses, 'color': 'red'},
        {'label': 'Draws', 'value': draws, 'color': 'yellow'}
    ]

    context = {
        "profile_user": profile_user,
        "account": account,
        "player": player,
        "is_own_profile": is_own_profile,
        "is_friend": is_friend,
        "games": num_games,
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "tournaments": len(tournaments_played),
        "disciplines": played_disciplines,
        "last_games": last_games,
        "teams": list(player_teams),
        "winrate_chart_data": json.dumps(winrate_chart_data, cls=DjangoJSONEncoder),
        "disciplines_stats": disciplines_stats,
        "disciplines_stats_per_game": disciplines_stats_per_game        
    }

    return render(request, "core/profile.html", context)

@login_required(login_url='core:login')
def friends_view(request):
    """
    View for displaying friends, friend requests, and handling friend searches
    """
    current_user = request.user
    search_query = request.GET.get("query", "")
    search_results = []

    try:
        current_account = Account.objects.select_related('user').get(user=current_user)
    except Account.DoesNotExist:
        messages.error(request, "You don't have an account set up properly")
        return redirect("core:index")

    if request.method == "POST":

        if "remove_friend" in request.POST:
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

        elif "accept_invitation" in request.POST:
            invitation_id = request.POST.get("invitation_id")
            if invitation_id:
                try:
                    invitation = FriendInvitation.objects.get(
                        id=invitation_id, invited=current_account, status="pending"
                    )
                    Friend.objects.create(
                        friend1=invitation.inviting, friend2=invitation.invited
                    )
                    invitation.status = "accepted"
                    invitation.save()

                    messages.success(
                        request,
                        f"You are now friends with {invitation.inviting.user.username}",
                    )

                except FriendInvitation.DoesNotExist:
                    messages.error(
                        request, "Friend request not found or already processed"
                    )
                except Exception as e:
                    messages.error(request, f"Error accepting friend request: {str(e)}")

        elif "reject_invitation" in request.POST:
            invitation_id = request.POST.get("invitation_id")
            if invitation_id:
                try:
                    invitation = FriendInvitation.objects.get(
                        id=invitation_id, invited=current_account, status="pending"
                    )

                    invitation.status = "rejected"
                    invitation.save()

                    messages.success(
                        request,
                        f"You have rejected the friend request from {invitation.inviting.user.username}",
                    )

                except FriendInvitation.DoesNotExist:
                    messages.error(
                        request, "Friend request not found or already processed"
                    )
                except Exception as e:
                    messages.error(request, f"Error rejecting friend request: {str(e)}")

    try:
        friends = Friend.objects.select_related('friend1__user', 'friend2__user').filter(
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
        pending_invitations = FriendInvitation.objects.select_related(
            'invited__user', 'inviting__user'
        ).filter(
            invited=current_account, status="pending"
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
                .exclude(
                    id__in=[user.id for user in friend_users]
                )[
                    :10
                ]
            )

            for user in matching_users:
                try:
                    account = Account.objects.get(user=user)
                    player = account.player

                    pending_request = FriendInvitation.objects.filter(
                        (
                            Q(inviting=current_account, invited=account)
                            | Q(inviting=account, invited=current_account)
                        ),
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


@login_required
def send_friend_request(request):
    """Handle sending friend requests"""
    if request.method == "POST":
        sender_user = request.user
        receiver_id = request.POST.get(
            "user_id"
        )

        try:
            sender_account = Account.objects.get(user=sender_user)
            receiver_user = User.objects.get(id=receiver_id)
            receiver_account = Account.objects.get(user=receiver_user)

            existing_request = FriendInvitation.objects.filter(
                (
                    Q(inviting=sender_account, invited=receiver_account)
                    | Q(inviting=receiver_account, invited=sender_account)
                ),
                status="pending",
            )

            already_friends = Friend.objects.filter(
                (
                    Q(friend1=sender_account, friend2=receiver_account)
                    | Q(friend1=receiver_account, friend2=sender_account)
                )
            ).exists()

            if already_friends:
                messages.warning(
                    request, f"You are already friends with {receiver_user.username}"
                )
            elif existing_request.exists():
                messages.warning(
                    request,
                    f"A friend request with {receiver_user.username} already exists",
                )
            else:
                FriendInvitation.objects.create(
                    inviting=sender_account, invited=receiver_account, status="pending"
                )
                messages.success(
                    request, f"Friend request sent to {receiver_user.username}"
                )

        except User.DoesNotExist:
            messages.error(request, "User not found")
        except Account.DoesNotExist:
            messages.error(request, "User account not found")
        except Exception as e:
            messages.error(request, f"Error sending friend request: {str(e)}")

    return redirect("core:friends")


@login_required(login_url='core:login')
def tournaments_view(request):
    return render(request, "core/tournaments.html")

@login_required(login_url='core:login')
def teams_view(request):
    return render(request, "core/teams.html")
