CREATE OR REPLACE FUNCTION update_player_discipline_stats()
RETURNS TRIGGER AS $$
DECLARE
    discipline_id INTEGER;
    player_id INTEGER;
    old_discipline_id INTEGER;
    old_player_id INTEGER;
BEGIN
    IF TG_OP = 'INSERT' THEN
        -- Get discipline and player for new record
        SELECT "disciplines_idDiscipline" INTO discipline_id 
        FROM statistic_types 
        WHERE "idStatisticType" = NEW."idStatisticType";
        
        SELECT "idPlayer" INTO player_id 
        FROM team_players 
        WHERE "idTeamPlayer" = NEW."idTeamPlayer";

        -- Insert or update aggregation
        INSERT INTO player_discipline_stats (player_id, discipline_id, statistic_type_id, total_value, games_played)
        VALUES (player_id, discipline_id, NEW."idStatisticType", NEW."value", 1)
        ON CONFLICT (player_id, discipline_id, statistic_type_id)
        DO UPDATE SET
            total_value = player_discipline_stats.total_value + NEW."value",
            games_played = (
                SELECT COUNT(DISTINCT s."idGame")
                FROM statistics s
                JOIN statistic_types st ON st."idStatisticType" = s."idStatisticType"
                JOIN team_players tp ON tp."idTeamPlayer" = s."idTeamPlayer"
                WHERE tp."idPlayer" = player_id 
                  AND st."disciplines_idDiscipline" = discipline_id 
                  AND s."idStatisticType" = NEW."idStatisticType"
            );

    ELSIF TG_OP = 'UPDATE' THEN
        -- Handle old record (subtract old values)
        SELECT "disciplines_idDiscipline" INTO old_discipline_id 
        FROM statistic_types 
        WHERE "idStatisticType" = OLD."idStatisticType";
        
        SELECT "idPlayer" INTO old_player_id 
        FROM team_players 
        WHERE "idTeamPlayer" = OLD."idTeamPlayer";

        -- Handle new record (add new values)
        SELECT "disciplines_idDiscipline" INTO discipline_id 
        FROM statistic_types 
        WHERE "idStatisticType" = NEW."idStatisticType";
        
        SELECT "idPlayer" INTO player_id 
        FROM team_players 
        WHERE "idTeamPlayer" = NEW."idTeamPlayer";

        -- If the key fields changed, we need to update both old and new records
        IF old_player_id != player_id OR old_discipline_id != discipline_id OR OLD."idStatisticType" != NEW."idStatisticType" THEN
            -- Update old record (subtract)
            UPDATE player_discipline_stats
            SET total_value = total_value - OLD."value",
                games_played = (
                    SELECT COUNT(DISTINCT s."idGame")
                    FROM statistics s
                    JOIN statistic_types st ON st."idStatisticType" = s."idStatisticType"
                    JOIN team_players tp ON tp."idTeamPlayer" = s."idTeamPlayer"
                    WHERE tp."idPlayer" = old_player_id 
                      AND st."disciplines_idDiscipline" = old_discipline_id 
                      AND s."idStatisticType" = OLD."idStatisticType"
                      AND s."idStatistic" != OLD."idStatistic"  -- Exclude the current record
                )
            WHERE player_id = old_player_id 
              AND discipline_id = old_discipline_id 
              AND statistic_type_id = OLD."idStatisticType";

            -- Insert or update new record (add)
            INSERT INTO player_discipline_stats (player_id, discipline_id, statistic_type_id, total_value, games_played)
            VALUES (player_id, discipline_id, NEW."idStatisticType", NEW."value", 1)
            ON CONFLICT (player_id, discipline_id, statistic_type_id)
            DO UPDATE SET
                total_value = player_discipline_stats.total_value + NEW."value",
                games_played = (
                    SELECT COUNT(DISTINCT s."idGame")
                    FROM statistics s
                    JOIN statistic_types st ON st."idStatisticType" = s."idStatisticType"
                    JOIN team_players tp ON tp."idTeamPlayer" = s."idTeamPlayer"
                    WHERE tp."idPlayer" = player_id 
                      AND st."disciplines_idDiscipline" = discipline_id 
                      AND s."idStatisticType" = NEW."idStatisticType"
                );
        ELSE
            -- Same key fields, just update the value
            UPDATE player_discipline_stats
            SET total_value = total_value - OLD."value" + NEW."value"
            WHERE player_id = player_id 
              AND discipline_id = discipline_id 
              AND statistic_type_id = NEW."idStatisticType";
        END IF;

    ELSIF TG_OP = 'DELETE' THEN
        -- Get discipline and player for deleted record
        SELECT "disciplines_idDiscipline" INTO discipline_id 
        FROM statistic_types 
        WHERE "idStatisticType" = OLD."idStatisticType";
        
        SELECT "idPlayer" INTO player_id 
        FROM team_players 
        WHERE "idTeamPlayer" = OLD."idTeamPlayer";

        -- Update aggregation (subtract deleted values)
        UPDATE player_discipline_stats
        SET total_value = total_value - OLD."value",
            games_played = (
                SELECT COUNT(DISTINCT s."idGame")
                FROM statistics s
                JOIN statistic_types st ON st."idStatisticType" = s."idStatisticType"
                JOIN team_players tp ON tp."idTeamPlayer" = s."idTeamPlayer"
                WHERE tp."idPlayer" = player_id 
                  AND st."disciplines_idDiscipline" = discipline_id 
                  AND s."idStatisticType" = OLD."idStatisticType"
                  AND s."idStatistic" != OLD."idStatistic"  -- Exclude the deleted record
            )
        WHERE player_id = player_id 
          AND discipline_id = discipline_id 
          AND statistic_type_id = OLD."idStatisticType";

        -- Clean up records with 0 games played
        DELETE FROM player_discipline_stats
        WHERE player_id = player_id 
          AND discipline_id = discipline_id 
          AND statistic_type_id = OLD."idStatisticType"
          AND games_played = 0;
    END IF;

    RETURN NULL; -- AFTER triggers return NULL
END;
$$ LANGUAGE plpgsql;

-- Drop and recreate the trigger
DROP TRIGGER IF EXISTS trigger_update_player_discipline_stats ON statistics;

CREATE TRIGGER trigger_update_player_discipline_stats
    AFTER INSERT OR UPDATE OR DELETE ON statistics
    FOR EACH ROW
    EXECUTE FUNCTION update_player_discipline_stats();