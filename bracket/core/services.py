from core.exceptions import TeamPlayerNotPlayedInGameException, GameWithNoResultException

def game_result_for_team_player(game, team_player):
    player_team = team_player.team
    game_winner = game.winner
    
    # 1 for win, 0 for draw, -1 for lost
    match game_winner:
        case 1:
            game_result = 1
        case 2: 
            game_result = -1
        case 0:
            game_result = 0
        case _:
            raise GameWithNoResultException(game)
        
    if player_team == game.team1.team:
        return game_result
    if player_team == game.team2.team:
        return -game_result
    raise TeamPlayerNotPlayedInGameException(player_id=team_player.id, game_id=game.id)
    