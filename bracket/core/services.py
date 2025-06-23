from core.exceptions import TeamNotPlayedInGameException, TeamPlayerNotPlayedInGameException, GameWithNoResultException

def game_result_for_team(game, team):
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
        
    if team == game.team1.team:
        return game_result
    if team == game.team2.team:
        return -game_result
    raise TeamNotPlayedInGameException(player_id=team.id, game_id=game.id)

def game_result_for_team_player(game, team_player):
    player_team = team_player.team
    
    try:
        return game_result_for_team(game, player_team)
    except TeamNotPlayedInGameException:
        raise TeamPlayerNotPlayedInGameException