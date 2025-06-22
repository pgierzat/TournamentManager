class TeamNotPlayedInGameException(Exception):
    def __init__(self, team_id, game_id, message=None):
        self.game_id = game_id
        self.team_id = team_id
        if message is None:
            message = f"Team with id {team_id} did not play in game with id {game_id}"
        super().__init__(message)   

class TeamPlayerNotPlayedInGameException(Exception):
    def __init__(self, player_id, game_id, message=None):
        self.game_id = game_id
        self.player_id = player_id
        if message is None:
            message = f"TeamPlayer with id {player_id} did not play in game with id {game_id}"
        super().__init__(message)   


class GameWithNoResultException(Exception):
    def __init__(self, game_id, message=None):
        self.game_id = game_id
        if message is None:
            message = f"Cannot define result for player if game ({game_id}) result is not set "
        super().__init__(message)   