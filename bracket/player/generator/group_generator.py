from bracket.player.generator.exceptions import NotEnoughTeamsToGenerateGroupsError, DuplicateTeamsIdsError
import random


class GroupGenerator():
    def __init__(self, teams, no_groups):
        self.teams = teams
        self.no_teams = len(teams)
        self.no_groups = no_groups

        if self.no_teams <= 2 * self.no_groups:
            raise NotEnoughTeamsToGenerateGroupsError(no_groups)
        
        unique_teams = set(teams)
        if len(teams) != len(unique_teams):
            raise DuplicateTeamsIdsError(
                "You cannot have two teams with same ID"
            )

    def generate(self):
        groups_sizes = self.calculate_group_sizes()
        teams_to_draw = self.teams.copy()

        groups = []

        for size in groups_sizes:
            group = random.sample(teams_to_draw, size)
            groups.append(group)
            for team in group:
                teams_to_draw.remove(team)

        return groups
    
    def calculate_group_sizes(self):
        base = self.no_teams // self.no_groups
        rest = self.no_teams - base * self.no_groups

        group_sizes = []

        for _ in range(self.no_groups):
            if rest > 0:
                group_sizes.append(base + 1)
                rest -= 1
            else: 
                group_sizes.append(base)
        
        return group_sizes
