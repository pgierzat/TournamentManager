INSERT INTO player_discipline_stats (
    player_id,
    discipline_id,
    statistic_type_id,
    total_value,
    games_played
)
SELECT
    tp."idPlayer",
    st."disciplines_idDiscipline" AS discipline_id,
    s."idStatisticType" AS statistic_type_id,
    SUM(s."value") AS total_value,
    COUNT(DISTINCT s."idGame") AS games_played
FROM
    statistics s
JOIN
    statistic_types st ON st."idStatisticType" = s."idStatisticType"
JOIN
    team_players tp ON tp."idTeamPlayer" = s."idTeamPlayer"
GROUP BY
    tp."idPlayer", st."disciplines_idDiscipline", s."idStatisticType";


------------------------------------------------------------------------------
-- For the table with player per sport games statistics
------------------------------------------------------------------------------

-- Clear existing data (if needed)
--TRUNCATE TABLE player_discipline_game_stats RESTART IDENTITY;

-- Insert initial data for all players with their win/loss/draw counts per discipline
INSERT INTO player_discipline_game_stats (player_id, discipline_id, games_won, games_lost, games_drawn)
WITH player_game_results AS (
    SELECT 
        tp."idPlayer" as player_id,
        st."disciplines_idDiscipline" as discipline_id,
        CASE
            WHEN g.winner = 0 THEN 0  -- Draw
            WHEN g.winner = 1 AND tt1."teams_idTeam" = tp."idTeam" THEN 1   -- Team1 won, player on team1
            WHEN g.winner = 1 AND tt2."teams_idTeam" = tp."idTeam" THEN -1 -- Team1 won, player on team2
            WHEN g.winner = 2 AND tt1."teams_idTeam" = tp."idTeam" THEN -1 -- Team2 won, player on team1
            WHEN g.winner = 2 AND tt2."teams_idTeam" = tp."idTeam" THEN 1  -- Team2 won, player on team2
            ELSE NULL
        END as game_result
    FROM games g
    JOIN tournament_teams tt1 ON tt1."idTournamentTeam" = g."idTeam1"
    JOIN tournament_teams tt2 ON tt2."idTournamentTeam" = g."idTeam2"
    JOIN team_state_games tsg ON tsg."idGame" = g."idGame"
    JOIN team_players tp ON tp."idTeamPlayer" = tsg."idTeamPlayer"
    JOIN statistics s ON s."idTeamPlayer" = tsg."idTeamPlayer" AND s."idGame" = g."idGame"
    JOIN statistic_types st ON st."idStatisticType" = s."idStatisticType"
    WHERE g.winner IS NOT NULL AND g.status = 'completed'
)
SELECT 
    player_id,
    discipline_id,
    COUNT(*) FILTER (WHERE game_result = 1) as games_won,
    COUNT(*) FILTER (WHERE game_result = -1) as games_lost,
    COUNT(*) FILTER (WHERE game_result = 0) as games_drawn
FROM player_game_results
WHERE game_result IS NOT NULL
GROUP BY player_id, discipline_id;
