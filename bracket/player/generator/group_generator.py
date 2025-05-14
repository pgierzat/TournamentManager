from bracket.player.generator.exceptions import NotEnoughTeamsToGenerateGroupsError, DuplicateTeamsIdsError
import random


class GroupGenerator():
    def __init__(self, teams):
        self.teams = teams
        self.no_teams = len(teams)

        unique_teams = set(teams)
        if len(teams) != len(unique_teams):
            raise DuplicateTeamsIdsError(
                "You cannot have two teams with same ID"
            )

    def generate(self, no_groups):
        if self.no_teams <= 2 * no_groups:
            raise NotEnoughTeamsToGenerateGroupsError(no_groups)
        
        groups_sizes = self.calculate_group_sizes(no_groups)
        teams_to_draw = self.teams.copy()

        groups = []

        for size in groups_sizes:
            group = random.sample(teams_to_draw, size)
            groups.append(group)
            for team in group:
                teams_to_draw.remove(team)

        return groups
    
    def calculate_group_sizes(self, no_groups):
        base = self.no_teams // no_groups
        rest = self.no_teams - base * no_groups

        group_sizes = []

        for _ in range(no_groups):
            if rest > 0:
                group_sizes.append(base + 1)
                rest -= 1
            else: 
                group_sizes.append(base)
        
        return group_sizes
