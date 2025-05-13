class DuplicateTeamsIdsError(Exception):
    def __init__(self, team_id):
        super().__init__(f"Multiple teams with id: {team_id}.")


class NotEnoughTeamsToGenerateGroupsError(Exception):
    def __init__(self, no_groups):
        super().__init__(
            f"You need to have minimum {2 * no_groups + 1} teams to generate {no_groups} groups."
            )
        
class NotEnoughTeamsToGenerateBracketError(Exception):
    def __init__(self):
        super().__init__(
            f"You need to have minimum 2 teams to generate bracket."
            )