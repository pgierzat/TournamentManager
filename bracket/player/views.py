from itertools import chain
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from manager.services import add_team_to_tournament, check_tournament_registration_deadline
from core.models import Player, Account
from core.models import (
    FriendInvitation, 
    Friend,
    Team,
    JoinTeamRequest,
    TeamPlayer,
    Game,
    StatisticType,
    Statistic,
    Tournament,
    TeamStateGame,
    TeamStateTournament,
    TournamentTeam,
    JoinTournamentRequest,
)
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.urls import reverse
from player.forms import TeamRoleForm
from player.services import change_team_role, set_new_team_owner, calculate_team_games_statistics, validate_result_format, get_winner_from_result
from player.exceptions import VirtualPlayerCannotBeOwner, VirtualPlayerCannotBeManager
from itertools import groupby
from operator import attrgetter
import random
import json



@login_required(login_url='core:login')
def create_team_view(request):
    if request.method == "POST":
        name = request.POST.get("inputTeamName")

        try:
            account = Account.objects.filter(user=request.user).first()

            if Team.objects.filter(owner=account, name=name).exists():
                messages.error(request, "You already have team name " + name)
                return redirect("player:create-team")

            team = Team.objects.create(
                owner=account,
                name=name
            )

            TeamPlayer.objects.create(
                team=team,
                player=account.player,
                role="owner"
            )

            messages.success(request, "Creating team successful!")
            return redirect(reverse("player:manage_team", args=[team.id]))

        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")

    return render(request, "create-team.html")

@login_required(login_url='core:login')
def join_team_view(request):
    current_user = request.user
    user_account = Account.objects.filter(user=current_user).first()
    user_player = user_account.player
    search_query = request.GET.get("query", "")
    search_results = []

    user_teams = TeamPlayer.objects.filter(player=user_player).values_list("team", flat=True)
    
    try:
        if search_query == "":
            ids = list(Team.objects.values_list('id', flat=True))
            random_team_ids = random.sample(ids, min(10, len(ids)))
            matching_teams = Team.objects.filter(
                id__in = random_team_ids
            ).exclude(
                id__in=user_teams
            ).distinct()[:10]
            
        else:
            # Search for teams
            matching_teams = Team.objects.filter(
                Q(name__icontains=search_query) | 
                Q(owner__user__username__icontains=search_query)
            ).exclude(
                id__in=user_teams
            ).distinct()[:10]
            

        for team in matching_teams:
            #Finding pending requests 
            try:
                user_pending_requests = JoinTeamRequest.objects.filter(
                    player=user_player, team=team, status="pending"
                ).exists()
                print("user pedning status ", user_pending_requests)
                status = "pending" if user_pending_requests else "available"
                print("status ", status)
           
                search_results.append({
                    "team": team,
                    "owner": team.owner.user,
                    "status": status
                })
                print('team ', team.name, team.owner.user.username, status)
            except Account.DoesNotExist:
                pass

    except Exception as e:
        messages.error(request, f"Error searching for teams: {e}")

    user_tournaments = Tournament.objects.filter(owner=user_account.player).all()
    
    context = {
        "search_query": search_query,
        "search_results": search_results,
        "user_tournaments": user_tournaments
    }

    return render(request, "join-team.html", context)

@login_required(login_url='core:login')
def join_team_request_view(request):
    if request.method == "POST":
        user = request.user
        account = Account.objects.filter(user=user).first()

        team_id = request.POST.get("team_id")
        team = Team.objects.filter(id=team_id).first()

        next = request.POST.get("next")

        JoinTeamRequest.objects.create(
            player=account.player, 
            team=team,
            status="pending"
        )

    return redirect(next)

@login_required(login_url='core:login')
def cancel_join_team_request_view(request):
    if request.method == "POST":
        user = request.user
        account = Account.objects.filter(user=user).first()

        team_id = request.POST.get("team_id")
        team = Team.objects.filter(id=team_id).first()

        next = request.POST.get("next")
        
        pending_request = JoinTeamRequest.objects.filter(
            player=account.player,
            team=team
        )

        pending_request.delete()
        
    return redirect(next)

@login_required(login_url='core:login')
def team_view(request, team_id=None):
    team = Team.objects.filter(id=team_id).first()
    if not team:
        messages.error(request, "Team not found")
        return redirect("player:join_team")
    
    user = request.user
    account = Account.objects.filter(user=user).first()
    player = account.player

    if team.owner == account:
        return redirect(reverse("player:manage_team", args=[team_id]))

    if TeamPlayer.objects.filter(player=player, team=team).exists():
        status = "member"
    elif JoinTeamRequest.objects.filter(player=player, team=team).exists():
        status = "pending"
    else:
        status = "available"

    team_players = list(TeamPlayer.objects.filter(team_id=team_id).all())

    for player in team_players:
        if player.role == "owner":
            owner = player

    try:        
        team_players.remove(owner)
        team_players = [owner] + team_players
    except ValueError: 
        messages.error(request, "Team without owner")
        return redirect("core:index")
    
    # Statistics
    # Only completed status
    team_games = Game.objects.filter(
        Q(status="completed") & (Q(team1__team_id = team_id) | Q(team2__team_id = team_id))
    ).order_by("tournament__discipline__name").all()

    disciplines_games = {
        discipline: list(group) for discipline, group in groupby(team_games, key=attrgetter("tournament.discipline.name"))
    }

    statistics = {
        discipline: calculate_team_games_statistics(team, statistics) for discipline, statistics in disciplines_games.items()
    }
    statistics["total"] = calculate_team_games_statistics(team, team_games)

    #User tournaments for tournaments invitations
    user_tournaments = Tournament.objects.filter(owner=account.player).all()

    context = {
        "team": team,
        "status": status,
        "team_players": team_players,
        "statistics": statistics,
        "user_tournaments": user_tournaments
    }
    return render(request, "team.html", context)

@login_required(login_url='core:login')    
def manage_team_view(request, team_id=None):
    team = Team.objects.filter(id=team_id).first()
    if not team:
        messages.error(request, "Team not found")
        return redirect("core:index")
    
    user = request.user
    account = Account.objects.filter(user=user).first()

    if team.owner != account:
        return redirect(reverse("player:team", args=[team_id]))
    
    if request.method == "POST":
        player_id = int(request.POST.get("player_id"))
        new_role = request.POST.get("role")

        player_account = Account.objects.filter(player__id = player_id).first()

        try:
            change_team_role(team_id, player_id, new_role)

        except VirtualPlayerCannotBeOwner as e:
            messages.error(e)
        except VirtualPlayerCannotBeManager as e:
            messages.error(e)
        finally:
            return redirect(reverse("player:manage_team", args=[team_id]))
        
    team_players = list(TeamPlayer.objects.filter(team_id=team_id).order_by("date_joined").all())

    for team_player in team_players:
        if team_player.role == "owner":
            owner = team_player
        team_player.form = TeamRoleForm(role=team_player.role, player_id=team_player.player.id)


    try:        
        team_players.remove(owner)
        team_players = [owner] + team_players
    except: 
        messages.error(request, "Team without owner")
        return redirect("core:index")
    
    # Join team requests
    join_team_requests = JoinTeamRequest.objects.filter(team=team).all()
    
    # Tournament invitations
    tournament_invitations = JoinTournamentRequest.objects.filter(
        team=team,
        status="pending"
    ).all()

    # Statistics

    team_games = Game.objects.filter(
        Q(status="completed") & (Q(team1__team_id = team_id) | Q(team2__team_id = team_id))
    ).order_by("tournament__discipline__name").all()

    disciplines_games = {
        discipline: list(group) for discipline, group in groupby(team_games, key=attrgetter("tournament.discipline.name"))
    }

    statistics = {
        discipline: calculate_team_games_statistics(team, statistics) for discipline, statistics in disciplines_games.items()
    }
    statistics["total"] = calculate_team_games_statistics(team, team_games)

    context = {
        "team": team,
        "team_players": team_players,
        "join_team_requests": join_team_requests,
        "tournament_invitations": tournament_invitations,
        "statistics" : statistics
    }

    return render(request, "manage-team.html", context)

@login_required(login_url='core:login')   
def accept_join_team_request_view(request):
    if request.method == "POST":
        join_request_id = request.POST.get("request_id")
        next_url = request.POST.get("next")

        join_request = JoinTeamRequest.objects.filter(id=join_request_id).first()
        if join_request.team.owner.user != request.user:
            messages.error(request, "You don't haver permission to accept this request")
            return redirect("core:index")
        
        try:
            TeamPlayer.objects.create(
                team=join_request.team,
                player=join_request.player
                )
            
            join_request.delete()

            messages.success(request, f"Player {join_request.player.nick} added to your team")
        except Exception as e:
            messages.error(request, f"Error accepting request: {str(e)}")
        
        return redirect(next_url if next_url else "core:index")
    
    return redirect("core:index")

@login_required(login_url='core:login')   
def reject_join_team_request_view(request):
    if request.method == "POST":
        join_request_id = request.POST.get("request_id")
        next_url = request.POST.get("next")

        join_request = JoinTeamRequest.objects.filter(id=join_request_id).first()
        if join_request.team.owner.user != request.user:
            messages.error(request, "You don't haver permission to reject this request")
            return redirect("core:index")
        
        try:
            join_request.delete()

            messages.error(request, f"{join_request.player.nick}'s join request rejected")
        except Exception as e:
            messages.error(request, f"Error rejecting request: {str(e)}")
        
        return redirect(next_url if next_url else "core:index")
    
    return redirect("core:index")

@login_required(login_url='core:login') 
def leave_team_view(request):
    if request.method == "POST":
        team_id = int(request.POST.get("team_id"))
        team = Team.objects.filter(id=team_id).first()
        next_url = request.POST.get("next")
        user = request.user
        user_account = Account.objects.filter(user=user).first()
        user_player = user_account.player
        user_team_player = TeamPlayer.objects.filter(player=user_player, team=team_id).first()

        print(user_team_player == True)

        if not user_team_player:
            messages.error(request, f"Player {user_player.nick} is not a member of team with id {team_id}")
            return redirect("core:index")
        
        # try:
        if team.owner.player == user_team_player.player:
            # Owner leaves team
            team_players = TeamPlayer.objects.filter(team=team).all()

            if len(team_players) == 1:
                # Remove team players
                for player in team_players:
                    player.delete()

                # Removing pending join team requests
                pending_requests = TeamPlayer.objects.filter(team=team).all()

                for request in pending_requests:
                    pending_requests.delete()
                
                # Remove team
                team.delete()

                # TODO when implented cancel join tournament requests 
                # and consideer what to do with tournaments with this team
            else:
                # Set new owner
                set_new_team_owner(team)

        user_team_player.delete()  
        messages.success(request, f"You left {team.name} team")

        return redirect(next_url if next_url else "core:index")
    
    return redirect("core:index")

@login_required(login_url='core:login') 
def my_teams_view(request):
    user_account = Account.objects.filter(user=request.user).first()

    user_teams = TeamPlayer.objects.filter(player=user_account.player).all()
    no_teams = len(user_teams)

    own_teams = []
    member_teams = []

    for team in user_teams:
        if team.role == "owner":
            own_teams.append(team)
            print("own", team.team.name)
        else:
            member_teams.append(team)
            print("member", team.team.name)

    print(len(own_teams), len(member_teams))
    context = {
        "own_teams": own_teams,
        "member_teams": member_teams,
        "no_teams": no_teams
    }

    return render(request, "my-teams.html", context)

@login_required(login_url='core:login') 
def game_view(request, game_id=None):
    game = Game.objects.filter(id=game_id).first()
    if not game:
        messages.error(request, "Game not found")
        return redirect("core:index")
    
    depth = game.tournament.result_depth

    user = request.user
    account = Account.objects.filter(user=user).first()
    player = account.player

    if request.method == "POST":
        result_data = {}

        if depth == 1:
            team1_score = int(request.POST.get("team1_score", 0))
            team2_score = int(request.POST.get("team2_score", 2))

            result_data = {
                "result": [team1_score, team2_score],
                "details": []
            }

        elif depth == 2:
            set_count = len([key for key in request.POST.keys() if key.startswith("team1_set")])
            sets = []

            for i in range(1, set_count + 1):
                team1 = int(request.POST.get(f"team1_set{i}", 0))
                team2 = int(request.POST.get(f"team2_set{i}", 0))

                sets.append({
                    "result": [team1, team2],
                    "details": []
                })

            team1_sets_won = sum(1 for s in sets if s["result"][0] > s["result"][1])
            team2_sets_won = sum(1 for s in sets if s["result"][1] > s["result"][0])

            result_data = {
                "result": [team1_sets_won, team2_sets_won],
                "details": sets
            }

        elif depth == 3:
            set_count = len([key for key in request.POST.keys() if key.startswith("team1_set") and key.count("_") == 1])
            sets = []

            for i in range(1, set_count + 1):
                game_count = len([key for key in request.POST.keys() if key.startswith(f"team1_set{i}_game")])
                games = []

                for j in range(1, game_count + 1):
                    team1 = int(request.POST.get(f"team1_set{i}_game{j}", 0))
                    team2 = int(request.POST.get(f"team2_set{i}_game{j}", 0))

                    games.append({
                        "result": [team1, team2],
                        "details": []
                    })

                team1_games_won = sum(1 for g in games if g["result"][0] > g["result"][1])
                team2_games_won = sum(1 for g in games if g["result"][1] > g["result"][0])

                sets.append({
                    "result": [team1_games_won, team2_games_won],
                    "details": games
                })

            team1_sets_won = sum(1 for s in sets if s["result"][0] > s["result"][1])
            team2_sets_won = sum(1 for s in sets if s["result"][1] > s["result"][0])

            result_data = {
                "result": [team1_sets_won, team2_sets_won],
                "details": sets
            }

    team1_players = TeamPlayer.objects.filter(team=game.team1.team).all()
    team2_players = TeamPlayer.objects.filter(team=game.team2.team).all()

    for player in chain(team1_players, team2_players):
        stats = Statistic.objects.filter(team_player=player, game=game).all()
        player.stats = stats

    available_statistics = StatisticType.objects.filter(discipline=game.tournament.discipline).all()

    context = {
        "game": game,
        "team1": game.team1.team,
        "team2": game.team2.team,
        "date": game.date,
        "team1_players": team1_players,
        "team2_players": team2_players,
        "available_statistics": available_statistics,
        "depth": game.tournament.result_depth,
        "result": json.dumps(game.result)
    }
    if game.tournament.owner == account.player:
        return render(request, "game-editor.html", context)
    else:
        return render(request, "game-viewer.html", context)

@login_required
def save_game_result(request, game_id):
    if request.method != "POST":
       return HttpResponse(status=405)

    game = Game.objects.filter(id=game_id).first()
    if not game:
        return HttpResponse(status=404)
        
    result = json.loads(request.POST.get('result'))
    if not (result and validate_result_format(result, game.tournament.result_depth)):
        messages.error(request, "Failed to save result")
        return HttpResponse(status=400)
    
    user = request.user
    account = Account.objects.filter(user=user).first()
    
    if game.tournament.owner != account.player:
        return HttpResponse(status=403)
    
    # Save the result
    game.result = result

    # Change game status
    game.status = "completed"

    # Save winner
    winner = get_winner_from_result(result)
    game.winner = winner

    game.save()

    messages.success(request, "Result saved")

    # TODO Copy TeamTournamentStatus, if changing TeamStateGame inmplemented change here
    team_state_game = TeamStateGame.objects.filter(game=game).all()
    for state in team_state_game:
        state.delete()
    
    team1_state_tournament = TeamStateTournament.objects.filter(tournament_team=game.team1).all()
    team2_state_tournament = TeamStateTournament.objects.filter(tournament_team=game.team2).all()
    for state in chain(team1_state_tournament, team2_state_tournament):
        print(state)
        TeamStateGame.objects.create(
            game=game,
            tournament_team=state.tournament_team,
            team_player=state.team_player,
            status=state.status
        )

    return HttpResponse(status=200)

@login_required(login_url='core:login')
def update_statistic_view(request, game_id):
    if request.method != 'POST':
        return HttpResponse(status=405)
    
    game = Game.objects.filter(id=game_id).first()
    if not game:
        return HttpResponse(status=404)
    
    player_id = request.POST.get('player_id')
    stat_type_id = request.POST.get('stat_type')
    value = request.POST.get('stat_value')

    if not all([player_id, stat_type_id, value]):
        return HttpResponse(status=400)

    try:
        player = TeamPlayer.objects.get(id=player_id)
        stat_type = StatisticType.objects.get(id=stat_type_id)
        
        # Create or update statistic
        Statistic.objects.update_or_create(
            team_player=player,
            game=game,
            statistic_type=stat_type,
            defaults={'value': value}
        )
        
        return HttpResponse(status=200)
    except (TeamPlayer.DoesNotExist, StatisticType.DoesNotExist) as e:
        print(f"Error: {str(e)}")  # Add logging to help debug
        return HttpResponse(status=404)

@login_required(login_url='core:login')   
def delete_statistic_view(request, game_id, statistic_id):
    if request.method != "DELETE":
        return HttpResponse(status=405)
    
    try:
        statistic = Statistic.objects.get(id=statistic_id)
        statistic.delete()
        return HttpResponse(status=200)
    except Statistic.DoesNotExist:
        return HttpResponse(status=404)

@login_required(login_url='core:login')
def add_virtual_player_view(request, team_id):
    if request.method == "POST":
        team = Team.objects.filter(id=team_id).first()
        user = request.user
        account = Account.objects.filter(user=user).first()
        
        if team.owner != account:
            messages.error(request, "Only team owner can add virtual players")
            return redirect("core:index")
        
        try:
            virtual_player_name = request.POST.get("virtual_player_name")
            if not virtual_player_name:
                messages.error(request, "Player name is required")
                return redirect(reverse("player:manage_team", args=[team_id]))
            
            # Create virtual player
            virtual_player = Player.objects.create(
                nick=virtual_player_name,
                is_virtual=True
            )
            
            # Add player to team
            TeamPlayer.objects.create(
                team=team,
                player=virtual_player,
                role="member"
            )
            
            messages.success(request, f"Virtual player {virtual_player_name} added successfully")
            
        except Exception as e:
            messages.error(request, f"Error adding virtual player: {str(e)}")
        
        return redirect(reverse("player:manage_team", args=[team_id]))
    
    return redirect("core:index")

@login_required(login_url='core:login')
def team_tournament_view(request, team_id):
    team = TournamentTeam.objects.filter(id=team_id).first()
    tournament = team.tournament
    
    if not team:
        messages.error(request, "Team not found")
        return redirect("core:index")
    
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            starting_players = data.get('starting', [])
            bench_players = data.get('bench', [])
            
            # Validate squad size
            if len(starting_players) > tournament.starting_size:
                return JsonResponse({"error": "Too many starting players"}, status=400)
            if len(bench_players) > tournament.bench_size:
                return JsonResponse({"error": "Too many bench players"}, status=400)
            
            # Update player statuses
            TeamStateTournament.objects.filter(tournament_team=team, tournament=tournament).update(status='out')
            
            # Set starting players
            TeamStateTournament.objects.filter(id__in=starting_players).update(status='starting')
            
            # Set bench players
            TeamStateTournament.objects.filter(id__in=bench_players).update(status='bench')
            
            return JsonResponse({"status": "success"})
            
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)
        except Exception as e:
            print(e)
            return JsonResponse({"error": str(e)}, status=500)
    
    # Get all players in the team
    team_state = TeamStateTournament.objects.filter(tournament_team=team).all()
    
    context = {
        "team": team,
        "tournament": tournament,
        "players": team_state,
    }
    
    return render(request, "tournament-team.html", context)

@login_required(login_url='core:login')   
def accept_join_tournament_request_view(request):
    if request.method == "POST":
        join_request_id = request.POST.get("request_id")
        next_url = request.POST.get("next")

        join_request = JoinTournamentRequest.objects.filter(id=join_request_id).first()
        #TODO tournament owner should be account not player, or add account to player model
        tournament_owner_user = Account.objects.filter(player=join_request.tournament.owner).first().user
        print("tournament owner", tournament_owner_user.first_name, request.user.first_name)
        if tournament_owner_user != request.user:
            messages.error(request, "You don't have permission to accept this request")
            return redirect("core:index")
        
        try:
            TournamentTeam.objects.create(
                tournament=join_request.tournament,
                team=join_request.team,
                discipline=join_request.tournament.discipline
                )
            
            join_request.delete()

            messages.success(request, f"Team {join_request.team.name}'s request accepted")
        except Exception as e:
            messages.error(request, f"Error accepting request: {str(e)}")
        
        return redirect(next_url if next_url else "core:index")
    
    return redirect("core:index")

@login_required(login_url='core:login')   
def reject_join_tournament_request_view(request):
    if request.method == "POST":
        join_request_id = request.POST.get("request_id")
        next_url = request.POST.get("next")

        join_request = JoinTournamentRequest.objects.filter(id=join_request_id).first()
        #TODO tournament owner should be account not player, or add account to player model
        tournament_owner_user = Account.objects.filter(player=join_request.tournament.owner).first().user
        if tournament_owner_user != request.user:
            messages.error(request, "You don't have permission to reject this request")
            return redirect("core:index")
        
        try:
            join_request.delete()
            messages.error(request, f"{join_request.team.name}'s join request rejected")
        except Exception as e:
            messages.error(request, f"Error rejecting request: {str(e)}")
        
        return redirect(next_url if next_url else "core:index")
    
    return redirect("core:index")
# TODO pozmieniac nazwy i table
@login_required(login_url='core:login')
def sent_tournament_invitation_view(request):
    if request.method == "POST":
        user = request.user
        account = Account.objects.filter(user=user).first()

        team_id = request.POST.get("team_id")
        team = Team.objects.filter(id=team_id).first()
        
        tournament_id = request.POST.get("tournament_id")
        tournament = Tournament.objects.filter(id=tournament_id).first()

        next = request.POST.get("next")

        # Check if team is already in this tournaments
        tournament_team = TournamentTeam.objects.filter(
            team=team, 
            tournament=tournament
        ).first()

        if tournament_team:
            messages.error(request, f"{team.name} has already joined {tournament.name}")
            return redirect(next)

        # Check if there are pending invitations for this team

        join_request_sent = JoinTournamentRequest.objects.filter(
            team=team,
            tournament=tournament,
            status="pending"
        ).first()

        if join_request_sent:
            messages.error(request, f"You have already invited {team.name} to {tournament.name}")
            return redirect(next)

        JoinTournamentRequest.objects.create(
            tournament=tournament,
            team=team,
            status="pending"
        )
        messages.success(request, f"Invitation for {tournament.name} sent to {team.name}")

    return redirect(next)

@login_required(login_url='core:login')   
def accept_tournament_invitation_view(request):
    if request.method == "POST":
        join_request_id = request.POST.get("request_id")
        next_url = request.POST.get("next") # check if it is passed

        join_request = JoinTournamentRequest.objects.filter(id=join_request_id).first()
        if join_request.team.owner.user != request.user:
            messages.error(request, "You don't haver permission to accept this request")
            return redirect("core:index")
        
        try:
            tournament = Tournament.objects.get(id=join_request.tournament.id)

            if tournament.status != "registration":
                messages.error(request, "Registration for this tournament is closed.")
                return redirect(next_url)
            
            check_tournament_registration_deadline(request, tournament, next_url)

            team = Team.objects.get(id=join_request.team.id)
            if TournamentTeam.objects.filter(tournament=tournament, team=team).exists():
                join_request.delete()
                messages.error(
                    request,
                    f"Your team '{team.name}' is already registered for this tournament.",
                )
            else:
                team_players = TeamPlayer.objects.filter(team=team).all()
                print(len(team_players), tournament.starting_size)
                print(len(team_players) < tournament.starting_size)
                if len(team_players) > tournament.starting_size:
                    # Join without request if tournament is public
                    add_team_to_tournament(team, team_players, tournament)
                    join_request.delete()
                    messages.success(
                        request,
                        f"Your team '{team.name}' has been successfully registered for {tournament.name}!",
                    )
                else:
                    messages.error(
                        request,
                        f"Your team doesn't have enough players. You need {tournament.starting_size} players.",
                    )
                            
        except Tournament.DoesNotExist:
            join_request.delete()
            messages.error(request, "Tournament not found.")
        except Team.DoesNotExist:
            join_request.delete()
            messages.error(request, "Team not found.")
        except Exception as e:
            join_request.delete()
            messages.error(request, f"Error joining tournament: {str(e)}")

        return redirect(next_url)
    
    return redirect("core:index")

@login_required(login_url='core:login')   
def reject_tournament_invitation_view(request):
    if request.method == "POST":
        join_request_id = request.POST.get("request_id")
        next_url = request.POST.get("next")

        join_request = JoinTournamentRequest.objects.filter(id=join_request_id).first()
        if join_request.team.owner.user != request.user:
            messages.error(request, "You don't haver permission to reject this request")
            return redirect("core:index")
        
        try:
            join_request.delete()

            messages.error(request, f"Invitation for {join_request.tournament.name} rejected")
        except Exception as e:
            messages.error(request, f"Error rejecting tournament invitation: {str(e)}")
        
        return redirect(next_url if next_url else "core:index")
    
    return redirect("core:index")