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
