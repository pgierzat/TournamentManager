class VirtualPlayerCannotBeOwner(Exception):
    def __init__(self, player_id, message=None):
        self.player_id = player_id
        if message is None:
            message = f"Virtual player with id {player_id} cannot be a team owner."
        super().__init__(message)

class VirtualPlayerCannotBeManager(Exception):
    def __init__(self, player_id, message=None):
        self.player_id = player_id
        if message is None:
            message = f"Virtual player with id {player_id} cannot be a team manager."
        super().__init__(message)