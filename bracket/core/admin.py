from django.contrib import admin
from .models import Player, Account, FriendInvitation, Friend, Discipline, Team
from .models import TeamPlayer, Tournament, TournamentTeam, Game, JoinTournamentRequest, JoinTeamRequest
from .models import StatisticType, Statistic, TeamStateGame, TeamStateTournament
from .models import TournamentTeamInvitation


# Register core models
@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = ("id", "nick")
    search_fields = ("nick",)


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "get_username",
        "get_first_name",
        "get_last_name",
        "birth_date",
    )
    search_fields = ("user__username", "user__first_name", "user__last_name")

    def get_username(self, obj):
        return obj.user.username

    get_username.short_description = "Username"

    def get_first_name(self, obj):
        return obj.user.first_name

    get_first_name.short_description = "First Name"

    def get_last_name(self, obj):
        return obj.user.last_name

    get_last_name.short_description = "Last Name"


@admin.register(TeamPlayer)
class TeamPlayerAdmin(admin.ModelAdmin):
    list_display = ('id', 'player', 'team', 'role', 'date_joined')
    list_filter = ('role', 'team', 'date_joined')
    search_fields = ('player__nick', 'team__name')
    readonly_fields = ('date_joined',) 

admin.site.register(FriendInvitation)
admin.site.register(Friend)
admin.site.register(Discipline)
admin.site.register(Team)
admin.site.register(Tournament)
admin.site.register(TournamentTeam)
admin.site.register(Game)
admin.site.register(JoinTournamentRequest)
admin.site.register(JoinTeamRequest)
admin.site.register(StatisticType)
admin.site.register(Statistic)
admin.site.register(TeamStateGame)
admin.site.register(TeamStateTournament)
admin.site.register(TournamentTeamInvitation)
