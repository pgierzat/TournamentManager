from django.db import models
from django.contrib.auth.models import AbstractUser
from django.contrib.auth import get_user_model
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator

User = get_user_model()


class Player(models.Model):
    id = models.AutoField(primary_key=True, db_column="idPlayer")
    nick = models.CharField(max_length=50, db_column="nick")
    is_virtual = models.BooleanField(db_column="isVirtual", default=False)

    class Meta:
        db_table = "players"


class Account(models.Model):
    id = models.AutoField(primary_key=True, db_column="idAccount")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    birth_date = models.DateField(db_column="date")
    player = models.ForeignKey(
        Player, on_delete=models.CASCADE, related_name="accounts", db_column="idPlayer"
    )

    class Meta:
        db_table = "accounts"


class FriendInvitation(models.Model):
    id = models.AutoField(primary_key=True, db_column="idFriendsInvitation")
    inviting = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name="sent_friend_invitations",
        db_column="idInviting",
    )
    invited = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name="received_friend_invitations",
        db_column="idInvited",
    )
    status = models.CharField(max_length=10, db_column="status")

    class Meta:
        db_table = "friends_invitations"


class Friend(models.Model):
    id = models.AutoField(primary_key=True, db_column="idFriend")
    friend1 = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name="friend1_relations",
        db_column="idAccount1",
    )
    friend2 = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name="friend2_relations",
        db_column="idAccount2",
    )

    class Meta:
        db_table = "friends"
        unique_together = (("friend1", "friend2"),)


class Discipline(models.Model):
    id = models.AutoField(primary_key=True, db_column="idDiscipline")
    name = models.CharField(max_length=50, db_column="name")

    class Meta:
        db_table = "disciplines"


class Team(models.Model):
    id = models.AutoField(primary_key=True, db_column="idTeam")
    owner = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name="teams",
        db_column="idOwner",
    )
    name = models.CharField(max_length=50, db_column="name")

    class Meta:
        db_table = "teams"


class TeamPlayer(models.Model):
    TEAM_ROLES = [
        ("owner", "Owner"),
        ("manager", "Manager"),
        ("member", "Member"),
    ]
    id = models.AutoField(primary_key=True, db_column="idTeamPlayer")
    player = models.ForeignKey(
        Player,
        on_delete=models.CASCADE,
        related_name="team_links",
        db_column="idPlayer",
    )
    team = models.ForeignKey(
        Team, on_delete=models.CASCADE, related_name="players", db_column="idTeam"
    )
    role = models.CharField(
        max_length=50, db_column="role", choices=TEAM_ROLES, default="member"
    )

    date_joined = models.DateTimeField(auto_now_add=True, db_column="dateJoined")

    class Meta:
        db_table = "team_players"


class Tournament(models.Model):

    TOURNAMENT_MODES = [
        ("bracket", "Bracket"),
        ("bracket_groups", "Bracket with Groups"),
        ("league", "League"),
    ]

    SEEDING_METHODS = [
        ("random", "Random"),
        ("manual", "Manual"),
    ]

    STATUS_CHOICES = [
        ("registration", "Registration Open"),
        ("scheduled", "Scheduled"),
        ("ongoing", "In Progress"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]
    id = models.AutoField(primary_key=True, db_column="idTournament")
    owner = models.ForeignKey(
        Player,
        on_delete=models.CASCADE,
        related_name="tournaments",
        db_column="idOwner",
    )
    name = models.CharField(max_length=50, db_column="name")
    structure = models.JSONField(db_column="structure", null=True, blank=True)
    result_depth = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(3)],
        default=1,
        db_column="result_depth",
    )
    discipline = models.ForeignKey(
        Discipline,
        on_delete=models.CASCADE,
        related_name="tournaments",
        db_column="idDiscipline",
    )
    description = models.CharField(
        max_length=300, db_column="description", null=True, blank=True
    )
    tournament_mode = models.CharField(
        max_length=50,
        db_column="tournamentMode",
        choices=TOURNAMENT_MODES,
        default="ladder",
    )
    size = models.IntegerField(db_column="size")
    seeding_method = models.CharField(
        max_length=20,
        db_column="seedingMethod",
        choices=SEEDING_METHODS,
        default="random",
        null=True,
        blank=True,
    )
    start_date = models.DateField(db_column="startDate", null=True, blank=True)
    end_date = models.DateField(db_column="endDate", null=True, blank=True)
    registration_deadline = models.DateField(
        db_column="registrationDeadline", null=True, blank=True
    )
    allow_non_registered = models.BooleanField(
        db_column="allowNonRegistered", default=False
    )
    is_public = models.BooleanField(db_column="isPublic", default=True)

    # Group-specific fields (for bracket_groups)
    group_count = models.IntegerField(db_column="groupCount", null=True, blank=True)
    teams_advancing = models.IntegerField(
        db_column="teamsAdvancing", null=True, blank=True
    )

    # League-specific fields
    round_format = models.CharField(
        max_length=20, db_column="roundFormat", null=True, blank=True
    )
    points_win = models.IntegerField(
        db_column="pointsWin", default=3, null=True, blank=True
    )
    points_draw = models.IntegerField(
        db_column="pointsDraw", default=1, null=True, blank=True
    )
    points_loss = models.IntegerField(
        db_column="pointsLoss", default=0, null=True, blank=True
    )
    starting_size = models.IntegerField(
        db_column="startingSize", null=False, blank=False
    )
    bench_size = models.IntegerField(
        db_column="benchSize", null=True, blank=True
    )
    status = models.CharField(
        max_length=20,
        db_column="status",
        choices=STATUS_CHOICES,
        default="registration",
    )

    class Meta:
        db_table = "tournaments"


class TournamentTeam(models.Model):
    id = models.AutoField(primary_key=True, db_column="idTournamentTeam")
    tournament = models.ForeignKey(
        Tournament,
        on_delete=models.CASCADE,
        related_name="teams",
        db_column="idTournament",
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="tournaments",
        db_column="teams_idTeam",
    )
    discipline = models.ForeignKey(
        Discipline,
        on_delete=models.CASCADE,
        related_name="tournament_teams",
        db_column="idDiscipline",
    )

    class Meta:
        db_table = "tournament_teams"
        unique_together = (("team", "tournament"),)


class Game(models.Model):
    WINNER_CHOICES = [
        (0, "Draw"),
        (1, "Team 1"),
        (2, "Team 2"),
    ]
    id = models.AutoField(primary_key=True, db_column="idGame")
    tournament = models.ForeignKey(
        Tournament,
        on_delete=models.CASCADE,
        related_name="games",
        db_column="idTournament",
    )
    date = models.DateField(null=True, blank=True, db_column="date")
    team1 = models.ForeignKey(
        TournamentTeam,
        on_delete=models.CASCADE,
        related_name="home_games",
        db_column="idTeam1",
    )
    team2 = models.ForeignKey(
        TournamentTeam,
        on_delete=models.CASCADE,
        related_name="away_games",
        db_column="idTeam2",
        null=True,
        blank=True,
    )
    winner = models.IntegerField(
        db_column="winner",
        choices=WINNER_CHOICES,
        null=True,
        blank=True,
        help_text="0=Draw, 1=Team1 won, 2=Team2 won, null=Not decided",
    )
    round = models.IntegerField(
        db_column="round",
        null=True,
        blank=True,
        help_text="Tournament round number"
    )
    is_knockout = models.BooleanField(
        db_column="isKnockout",
        default=True,
        help_text="True for knockout games, False for group stage games"
    )
    group = models.IntegerField(
        db_column="group",
        null=True,
        blank=True,
        help_text="Group number for group stage games"
    )
    status = models.CharField(
        max_length=20,
        db_column="status",
        default="scheduled",
        choices=[
            ('scheduled', 'Scheduled'),
            ('in_progress', 'In Progress'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled'),
        ],
        null=True,
        blank=True
    )
    result = models.JSONField(
        db_column="result",
        null=True,
        blank=True
    )

    class Meta:
        db_table = "games"


class JoinTournamentRequest(models.Model):
    id = models.AutoField(primary_key=True, db_column="idRequest")
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="join_tournament_requests",
        db_column="idTeam",
    )
    tournament = models.ForeignKey(
        Tournament,
        on_delete=models.CASCADE,
        related_name="join_tournament_requests",
        db_column="idTournament",
    )
    status = models.CharField(max_length=10, db_column="status")

    class Meta:
        db_table = "join_tournament_requests"
        unique_together = (("team", "tournament", "id"),)


class JoinTeamRequest(models.Model):
    id = models.AutoField(primary_key=True, db_column="idRequest")
    player = models.ForeignKey(
        Player,
        on_delete=models.CASCADE,
        related_name="join_team_requests",
        db_column="idPlayer",
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="join_team_requests",
        db_column="idTeam",
    )
    status = models.CharField(max_length=10, db_column="status")

    class Meta:
        db_table = "join_team_requests"
        unique_together = (("team", "player", "id"),)


class StatisticType(models.Model):
    id = models.AutoField(primary_key=True, db_column="idStatisticType")
    name = models.CharField(max_length=50, db_column="name")
    discipline = models.ForeignKey(
        Discipline,
        on_delete=models.CASCADE,
        related_name="statistic_types",
        db_column="disciplines_idDiscipline",
    )

    class Meta:
        db_table = "statistic_types"
        unique_together = (("id", "discipline"),)


class Statistic(models.Model):
    id = models.AutoField(primary_key=True, db_column="idStatistic")
    statistic_type = models.ForeignKey(
        StatisticType,
        on_delete=models.CASCADE,
        related_name="statistics",
        db_column="idStatisticType",
    )
    value = models.FloatField(db_column="value")
    game = models.ForeignKey(
        Game, on_delete=models.CASCADE, related_name="statistics", db_column="idGame"
    )
    team_player = models.ForeignKey(
        TeamPlayer,
        on_delete=models.CASCADE,
        related_name="statistics",
        db_column="idTeamPlayer",
    )

    class Meta:
        db_table = "statistics"
        unique_together = (("statistic_type", "game", "team_player"),)


class TeamStateGame(models.Model):
    id = models.AutoField(primary_key=True, db_column="idTeamStateGame")
    game = models.ForeignKey(
        Game, on_delete=models.CASCADE, related_name="team_states", db_column="idGame"
    )
    tournament_team = models.ForeignKey(
        TournamentTeam,
        on_delete=models.CASCADE,
        related_name="game_states",
        db_column="idTeam",
    )
    team_player = models.ForeignKey(
        TeamPlayer,
        on_delete=models.CASCADE,
        related_name="game_states",
        db_column="idTeamPlayer",
    )
    status = models.CharField(max_length=10, db_column="status")

    class Meta:
        db_table = "team_state_games"


class TeamStateTournament(models.Model):
    STATUS_CHOICES = [
        ("starting", "Starting"),
        ("bench", "Bench"),
        ("out", "Out"),
    ]
    id = models.AutoField(primary_key=True, db_column="idTeamStateTournaments")
    team_player = models.ForeignKey(
        TeamPlayer,
        on_delete=models.CASCADE,
        related_name="tournament_states",
        db_column="idTeamPlayer",
    )
    tournament_team = models.ForeignKey(
        TournamentTeam,
        on_delete=models.CASCADE,
        related_name="team_states",
        db_column="idTournamentTeam",
    )
    tournament = models.ForeignKey(
        Tournament,
        on_delete=models.CASCADE,
        related_name="tournamnet",
        db_column="idTournament",
    )
    status = models.CharField(
        max_length=20,
        db_column="status",
        choices=STATUS_CHOICES,
        default="out",
    )
    
    class Meta:
        db_table = "team_state_tournaments"
        unique_together = (("team_player", "tournament_team"),)


class TournamentTeamInvitation(models.Model):
    id = models.AutoField(primary_key=True, db_column="idTournamentTeamInvitation")
    tournament = models.ForeignKey(
        Tournament,
        on_delete=models.CASCADE,
        related_name="team_invitations",
        db_column="idTournament",
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="tournament_invitations",
        db_column="idTeam",
    )
    status = models.CharField(max_length=10, db_column="status")

    class Meta:
        db_table = "tournament_team_invitations"
        unique_together = (("id", "team", "tournament"),)
