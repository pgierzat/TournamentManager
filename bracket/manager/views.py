from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from core.models import (
    Tournament,
    Discipline,
    TournamentTeam,
    Team,
    TeamPlayer,
    Account,
    Player,
    Game,
    JoinTournamentRequest
)
from player.generator.bracket_generator import BracketGenerator
from player.generator.group_generator import GroupGenerator
from django.utils import timezone
from datetime import date
from django.db.models import Q
from manager.services import generate_matches_bracket, generate_matches_league, generate_team_states_tournament

# Create your views here.


@login_required(login_url="core:login")
def create_tournament_view(request):
    return render(request, "manager/create-tournament.html")


@login_required(login_url="core:login")
def join_tournament_view(request):

    current_date = date.today()
    tournaments_to_update = Tournament.objects.filter(
        status="registration", registration_deadline__lt=current_date
    )
    for tournament in tournaments_to_update:
        tournament.status = "ongoing"
        tournament.save()
    search_query = request.GET.get("search", "")
    selected_discipline = request.GET.get("discipline", "")
    selected_type = request.GET.get("type", "")

    tournaments = Tournament.objects.filter(
        status="registration"
    )

    if search_query:
        tournaments = tournaments.filter(name__icontains=search_query)

    if selected_discipline:
        tournaments = tournaments.filter(discipline_id=selected_discipline)

    if selected_type:
        tournaments = tournaments.filter(tournament_mode=selected_type)


    user_teams = Team.objects.filter(owner__user=request.user).distinct()

    disciplines = Discipline.objects.all()

    if request.method == "POST":
        tournament_id = request.POST.get("tournament_id")
        team_id = request.POST.get("team_id")

        try:
            tournament = Tournament.objects.get(id=tournament_id)
            print(tournament.status)
            if tournament.status != "registration":
                messages.error(request, "Registration for this tournament is closed.")
                return redirect("manager:join-tournament")
            if (
                tournament.registration_deadline
                and tournament.registration_deadline < current_date
            ):
                tournament.status = "ongoing"
                if tournament.tournament_mode == "bracket":
                    generator = BracketGenerator(
                        TournamentTeam.objects.filter(tournament=tournament)
                    )
                    tournament.structure = generator.generate()
                else:
                    generator = GroupGenerator(
                        TournamentTeam.objects.filter(tournament=tournament)
                    )
                    tournament.structure = generator.generate()
                tournament.save()
                messages.error(
                    request,
                    f"Registration for {tournament.name} has closed. The deadline was {tournament.registration_deadline}.",
                )
                return redirect("manager:join-tournament")

            team = Team.objects.get(id=team_id)
            if TournamentTeam.objects.filter(tournament=tournament, team=team).exists():
                messages.warning(
                    request,
                    f"Your team '{team.name}' is already registered for this tournament.",
                )
            else:
                team_players = TeamPlayer.objects.filter(team=team).all()
                if len(team_players) < tournament.starting_size:
                    messages.error(
                        request,
                        f"Your team doesn't have enough players. You need {tournament.starting_size} players.",
                    )
                elif tournament.is_public:
                    # Join without request if tournament is public
                    tournament_team = TournamentTeam.objects.create(
                        tournament=tournament,
                        team=team,
                        discipline=tournament.discipline,
                    )
                    # Generating TeamStateGame for every team player
                    generate_team_states_tournament(
                        tournament=tournament,
                        tournament_team=tournament_team,
                        team_players=team_players
                    )
                    messages.success(
                        request,
                        f"Your team '{team.name}' has been successfully registered for {tournament.name}!",
                    )
                else:
                    # Send request if tournament is not public
                    JoinTournamentRequest.objects.create(
                        team=team,
                        tournament=tournament,
                        status="pending"
                    )
                    messages.success(
                        request,
                        f"Request to join {tournament.name} tournament sent for team {team.name}!",
                    )
                
        except Tournament.DoesNotExist:
            messages.error(request, "Tournament not found.")
        except Team.DoesNotExist:
            messages.error(request, "Team not found.")
        except Exception as e:
            messages.error(request, f"Error joining tournament: {str(e)}")

        return redirect("manager:join-tournament")

    context = {
        "tournaments": tournaments,
        "user_teams": user_teams,
        "disciplines": disciplines,
        "search_query": search_query,
        "selected_discipline": selected_discipline,
        "selected_type": selected_type,
        "current_date": current_date,
    }

    return render(request, "manager/join-tournament.html", context)


@login_required(login_url="core:login")
def manage_tournament_view(request):
    return render(request, "manager/manage-tournament.html")


@login_required(login_url="core:login")
def create_ladder_view(request):
    disciplines = Discipline.objects.all()

    context = {
        "disciplines": disciplines,
    }

    if request.method == "POST":
        try:
            name = request.POST.get("tournament_name")
            discipline_id = request.POST.get("discipline")
            description = request.POST.get("description")
            size = request.POST.get("tournament_size")
            start_size = request.POST.get("starting_team_size")
            bench_size = request.POST.get("bench_size")
            result_depth = request.POST.get("result_depth")
            start_date = request.POST.get("start_date")
            end_date = request.POST.get("end_date")
            reg_deadline = request.POST.get("registration_deadline")
            allow_non_registered = request.POST.get("allow_non_registered") == "on"
            is_public = request.POST.get("is_public") == "on"
            seeding = request.POST.get("seeding_method")
            user = request.user

            player = Player.objects.get(nick=user.username)
            discipline = Discipline.objects.get(id=discipline_id)
            tournament = Tournament.objects.create(
                name=name,
                discipline=discipline,
                description=description,
                tournament_mode="bracket",
                size=size,
                result_depth=result_depth,
                starting_size=start_size,
                bench_size=bench_size,
                start_date=start_date if start_date else None,
                end_date=end_date if end_date else None,
                registration_deadline=reg_deadline if reg_deadline else None,
                allow_non_registered=allow_non_registered,
                is_public=is_public,
                seeding_method=seeding,
                owner=player,
            )
            messages.success(request, f"Tournament '{name}' created successfully!")
            return redirect("manager:manage-tournament")
        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")
    return render(request, "manager/ladder-tournament.html", context)


@login_required(login_url="core:login")
def create_laddergroups_view(request):
    disciplines = Discipline.objects.all()

    context = {
        "disciplines": disciplines,
    }

    if request.method == "POST":
        try:
            name = request.POST.get("tournament_name")
            discipline_id = request.POST.get("discipline")
            description = request.POST.get("description")
            size = request.POST.get("tournament_size")
            group_count = request.POST.get("group_count")
            teams_advancing = request.POST.get("teams_advancing")
            start_size = request.POST.get("starting_team_size")
            bench_size = request.POST.get("bench_size")
            result_depth = request.POST.get("result_depth")
            start_date = request.POST.get("start_date")
            end_date = request.POST.get("end_date")
            reg_deadline = request.POST.get("registration_deadline")
            allow_non_registered = request.POST.get("allow_non_registered") == "on"
            is_public = request.POST.get("is_public") == "on"
            seeding = request.POST.get("seeding_method")
            user = request.user

            player = Player.objects.get(nick=user.username)
            discipline = Discipline.objects.get(id=discipline_id)
            tournament = Tournament.objects.create(
                name=name,
                discipline=discipline,
                description=description,
                tournament_mode="bracket_groups",
                size=size,
                group_count=group_count,
                teams_advancing=teams_advancing,
                result_depth=result_depth,
                starting_size=start_size,
                bench_size=bench_size,
                start_date=start_date if start_date else None,
                end_date=end_date if end_date else None,
                registration_deadline=reg_deadline if reg_deadline else None,
                allow_non_registered=allow_non_registered,
                is_public=is_public,
                seeding_method=seeding,
                owner=player,
            )
            messages.success(request, f"Tournament '{name}' created successfully!")
            return redirect("manager:manage-tournament")
        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")
    return render(request, "manager/laddergroups-tournament.html", context)


@login_required(login_url="core:login")
def create_league_view(request):
    disciplines = Discipline.objects.all()

    context = {
        "disciplines": disciplines,
    }

    if request.method == "POST":
        try:
            name = request.POST.get("tournament_name")
            discipline_id = request.POST.get("discipline")
            description = request.POST.get("description")
            size = request.POST.get("tournament_size")
            start_size = request.POST.get("starting_team_size")
            bench_size = request.POST.get("bench_size")
            result_depth = request.POST.get("result_depth")
            points_win = request.POST.get("points_win")
            points_draw = request.POST.get("points_draw")
            points_loss = request.POST.get("points_loss")
            start_date = request.POST.get("start_date")
            end_date = request.POST.get("end_date")
            reg_deadline = request.POST.get("registration_deadline")
            allow_non_registered = request.POST.get("allow_non_registered") == "on"
            is_public = request.POST.get("is_public") == "on"
            seeding = request.POST.get("seeding_method")
            user = request.user

            player = Player.objects.get(nick=user.username)
            discipline = Discipline.objects.get(id=discipline_id)
            tournament = Tournament.objects.create(
                name=name,
                discipline=discipline,
                description=description,
                tournament_mode="league",
                size=size,
                points_win=points_win,
                points_draw=points_draw,
                points_loss=points_loss,
                result_depth=result_depth,
                starting_size=start_size,
                bench_size=bench_size,
                start_date=start_date if start_date else None,
                end_date=end_date if end_date else None,
                registration_deadline=reg_deadline if reg_deadline else None,
                allow_non_registered=allow_non_registered,
                is_public=is_public,
                seeding_method=seeding,
                owner=player,
                group_count=1,
            )
            messages.success(request, f"Tournament '{name}' created successfully!")
            return redirect("manager:manage-tournament")
        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")
    return render(request, "manager/league-tournament.html", context)


@login_required(login_url="core:login")
def tournament_details_view(request, tournament_id):
    try:
        tournament = Tournament.objects.get(id=tournament_id)
        is_owner = False
        if hasattr(tournament, "owner"):
            is_owner = tournament.owner.nick == request.user.username

        user_teams = Team.objects.filter(owner__user=request.user).distinct()
        is_participating = TournamentTeam.objects.filter(
            tournament=tournament, team__in=user_teams
        ).exists()

        teams = TournamentTeam.objects.filter(tournament=tournament)

        # Get all games associated with this tournamente

        games = Game.objects.filter(tournament=tournament).order_by("date")

        # Organize games by round (for bracket visualization)
        rounds_games = {}
        if tournament.tournament_mode == "bracket":
            for game in games:
                round_num = game.round
                if round_num not in rounds_games:
                    rounds_games[round_num] = []
                rounds_games[round_num].append(game)

            # Convert to ordered list of rounds
            ordered_rounds = []
            for round_num in sorted(rounds_games.keys()):
                ordered_rounds.append(rounds_games[round_num])

        # Organize games by group (for group stage visualization)
        groups_games = {}
        if tournament.tournament_mode == "bracket_groups":
            for game in games:
                if game.is_knockout:
                    round_key = f"knockout_{game.round}"
                else:
                    round_key = f"group_{game.group}"

                if round_key not in groups_games:
                    groups_games[round_key] = []
                groups_games[round_key].append(game)

        # Determine if the user has a team playing in any upcoming games
        user_team_playing = False
        if is_participating:
            user_team_ids = user_teams.values_list("id", flat=True)
            user_team_playing = games.filter(
                Q(team1__team__in=user_team_ids) | Q(team2__team__in=user_team_ids),
                Q(status="scheduled") | Q(status="in_progress"),
            ).exists()

        # Get pending requests to join tournament
        join_requests = JoinTournamentRequest.objects.filter(
            tournament=tournament,
            status="pending"
        )
        user_team_ids = user_teams.values_list("id", flat=True)
        context = {
            "tournament": tournament,
            "is_owner": is_owner,
            "is_participating": is_participating,
            "user_teams": user_teams,
            "user_teams_ids":user_team_ids,
            "teams": teams,
            "games": games,
            "ordered_rounds": (
                ordered_rounds if tournament.tournament_mode == "bracket" else []
            ),
            "groups_games": (
                groups_games if tournament.tournament_mode == "bracket_groups" else {}
            ),
            "user_team_playing": user_team_playing,
            "join_requests": join_requests
        }

        return render(request, "manager/tournament-details.html", context)

    except Tournament.DoesNotExist:
        messages.error(request, "Tournament not found.")
        return redirect("manager:manage-tournament")


@login_required(login_url="core:login")
def close_registration_view(request, tournament_id):
    try:
        tournament = Tournament.objects.get(id=tournament_id)

        if tournament.owner.nick != request.user.username:
            messages.error(request, "You don't have permission to perform this action.")
            return redirect("manager:tournament-details", tournament_id=tournament_id)

        if request.method == "POST":
            tournament.status = "scheduled"
            teams = list(TournamentTeam.objects.filter(tournament=tournament))
            team_ids = [team.id for team in teams]
            if tournament.tournament_mode == "bracket":
                generator = BracketGenerator(team_ids)
                tournament.structure = generator.generate()
                tournament.save()
            elif tournament.tournament_mode == "bracket_groups":
                generator = GroupGenerator(teams=team_ids)
                tournament.structure = generator.generate(tournament.group_count)
                tournament.save()
            elif tournament.tournament_mode == "league":
                generator = GroupGenerator(teams=team_ids)
                tournament.structure = generator.generate(tournament.group_count)
                tournament.save()

            if tournament.tournament_mode == "bracket":
                generate_matches_bracket(tournament)
            else:
                generate_matches_league(tournament)
            messages.success(
                request,
                "Registration closed successfully. Tournament structure has been generated.",
            )

        return redirect("manager:tournament-details", tournament_id=tournament_id)

    except Tournament.DoesNotExist:
        messages.error(request, "Tournament not found.")
        return redirect("manager:manage-tournament")


@login_required(login_url="core:login")
def start_tournament_view(request, tournament_id):
    try:
        tournament = Tournament.objects.get(id=tournament_id)
        if tournament.owner.nick != request.user.username:
            messages.error(request, "You don't have permission to perform this action.")
            return redirect("manager:tournament-details", tournament_id=tournament_id)

        if request.method == "POST":
            tournament.status = "ongoing"
            tournament.save()
            messages.success(request, "Tournament started successfully.")

        return redirect("manager:tournament-details", tournament_id=tournament_id)

    except Tournament.DoesNotExist:
        messages.error(request, "Tournament not found.")
        return redirect("manager:manage-tournament")


@login_required(login_url="core:login")
def cancel_tournament_view(request, tournament_id):
    try:
        tournament = Tournament.objects.get(id=tournament_id)
        if tournament.owner.nick != request.user.username:
            messages.error(request, "You don't have permission to perform this action.")
            return redirect("manager:tournament-details", tournament_id=tournament_id)

        if request.method == "POST":
            tournament.status = "cancelled"
            tournament.save()
            messages.success(request, "Tournament cancelled successfully.")

        return redirect("manager:tournament-details", tournament_id=tournament_id)

    except Tournament.DoesNotExist:
        messages.error(request, "Tournament not found.")
        return redirect("manager:manage-tournament")



@login_required(login_url="core:login")
def edit_tournament_view(request, tournament_id):
    try:
        tournament = Tournament.objects.get(id=tournament_id)
        if tournament.owner.nick != request.user.username:
            messages.error(request, "You don't have permission to perform this action.")
            return redirect("manager:tournament-details", tournament_id=tournament_id)
    except Tournament.DoesNotExist:
        messages.error(request, "Tournament not found.")
        return redirect("manager:manage-tournament")

    disciplines = Discipline.objects.all()


    context = {
        "tournament": tournament,
        "disciplines": disciplines
    }

    if request.method == "POST":
        try:
            updates = {
                'name': request.POST.get("name"),
                'discipline': disciplines.get(id =request.POST.get("discipline")),
                'description': request.POST.get("description"),
                'start_date': request.POST.get("start_date"),
                'end_date': request.POST.get("end_date"),
                'starting_size': request.POST.get("team_size"),
                'bench_size': request.POST.get("bench_size"),
                'is_public': request.POST.get("is_public") == 'on',
                'allow_non_registered': request.POST.get("allow_non_registered") == 'on'
            }

            for field, value in updates.items():
                if value is not None:
                    setattr(tournament, field, value)


            tournament.save()

            messages.info(request, "The changes saved successfuly")        


        except Exception as e:
            import traceback
            traceback.print_exc()

            messages.error(request, "Error occoured while trying to save the edited data")

        return redirect("manager:tournament-details", tournament_id=tournament_id)


    return render(request, "manager/tournament-edit.html", context)




@login_required(login_url="core:login")
def invite_teams_view(request, tournament_id):
    try:
        tournament = Tournament.objects.get(id=tournament_id)

        if tournament.owner.nick != request.user.username:
            messages.error(request, "You don't have permission to perform this action.")
            return redirect("manager:tournament-details", tournament_id=tournament_id)

        messages.info(
            request, "Team invitation functionality will be implemented soon."
        )
        return redirect("manager:tournament-details", tournament_id=tournament_id)

    except Tournament.DoesNotExist:
        messages.error(request, "Tournament not found.")
        return redirect("manager:manage-tournament")


@login_required(login_url="core:login")
def manage_seeding_view(request, tournament_id):
    try:
        tournament = Tournament.objects.get(id=tournament_id)
        if tournament.owner.nick != request.user.username:
            messages.error(request, "You don't have permission to perform this action.")
            return redirect("manager:tournament-details", tournament_id=tournament_id)

        messages.info(
            request, "Seeding management functionality will be implemented soon."
        )
        return redirect("manager:tournament-details", tournament_id=tournament_id)

    except Tournament.DoesNotExist:
        messages.error(request, "Tournament not found.")
        return redirect("manager:manage-tournament")


@login_required(login_url="core:login")
def remove_team_view(request, tournament_id, team_id):
    try:
        tournament = Tournament.objects.get(id=tournament_id)
        if tournament.owner.nick != request.user.username:
            messages.error(request, "You don't have permission to perform this action.")
            return redirect("manager:tournament-details", tournament_id=tournament_id)

        if request.method == "POST":
            tournament_team = TournamentTeam.objects.filter(
                tournament=tournament, id=team_id
            ).first()

            if tournament_team:
                team_name = tournament_team.team.name
                tournament_team.delete()
                messages.success(
                    request,
                    f"Team '{team_name}' removed from the tournament successfully.",
                )
            else:
                messages.error(request, "Team not found in this tournament.")

        return redirect("manager:tournament-details", tournament_id=tournament_id)

    except Tournament.DoesNotExist:
        messages.error(request, "Tournament not found.")
        return redirect("manager:manage-tournament")


@login_required(login_url="core:login")
def manage_tournament_view(request):
    user_account = Account.objects.filter(user=request.user).first()
    user_player = user_account.player if user_account else None

    owned_tournaments = Tournament.objects.filter(owner=user_player)
    teams_by_tournament = {
    tournament.id: TournamentTeam.objects.filter(tournament=tournament)
    for tournament in owned_tournaments}

    player_teams = TeamPlayer.objects.filter(player=user_player).values_list(
        "team", flat=True
    )
    tournament_teams = TournamentTeam.objects.filter(team__in=player_teams)
    participating_tournament_ids = tournament_teams.values_list("tournament", flat=True)
    participating_tournaments = (
        Tournament.objects.filter(id__in=participating_tournament_ids)
        .exclude(status__in=["completed", "cancelled"])
        .distinct()
        .order_by("-start_date")
    )
    completed_tournaments = (
        Tournament.objects.filter(
            Q(owner=user_player) | Q(teams__team__in=player_teams)
        )
        .filter(status__in=["completed", "cancelled"])
        .distinct()
        .order_by("-end_date")
    )

    for tournament in participating_tournaments:
        team_entry = tournament_teams.filter(tournament=tournament).first()
        if team_entry:
            tournament.my_team = team_entry.team

    for tournament in completed_tournaments:
        if tournament.owner != user_player:
            teams_in_tournament = TournamentTeam.objects.filter(
                tournament=tournament, team__in=player_teams
            )
            if teams_in_tournament.exists():
                tournament.my_team = teams_in_tournament.first().team

    context = {
        "owned_tournaments": owned_tournaments,
        "participating_tournaments": participating_tournaments,
        "completed_tournaments": completed_tournaments,
        "teams_by_tournament": teams_by_tournament,
        "tournament_teams": tournament_teams,
    }

    return render(request, "manager/manage-tournament.html", context)
