CREATE OR REPLACE FUNCTION update_player_discipline_stats()
RETURNS TRIGGER AS $$
DECLARE
    var_discipline_id INTEGER;
    var_player_id INTEGER;
    var_old_discipline_id INTEGER;
    var_old_player_id INTEGER;
BEGIN
    IF TG_OP = 'INSERT' THEN
        -- Get discipline and player for new record
        SELECT "disciplines_idDiscipline" INTO var_discipline_id 
        FROM statistic_types 
        WHERE "idStatisticType" = NEW."idStatisticType";
        
        SELECT "idPlayer" INTO var_player_id 
        FROM team_players 
        WHERE "idTeamPlayer" = NEW."idTeamPlayer";

        -- Insert or update aggregation
        INSERT INTO player_discipline_stats (player_id, discipline_id, statistic_type_id, total_value, games_played)
        VALUES (var_player_id, var_discipline_id, NEW."idStatisticType", NEW."value", 1)
        ON CONFLICT (player_id, discipline_id, statistic_type_id)
        DO UPDATE SET
            total_value = player_discipline_stats.total_value + NEW."value",
            games_played = (
                SELECT COUNT(DISTINCT s."idGame")
                FROM statistics s
                JOIN statistic_types st ON st."idStatisticType" = s."idStatisticType"
                JOIN team_players tp ON tp."idTeamPlayer" = s."idTeamPlayer"
                WHERE tp."idPlayer" = var_player_id 
                  AND st."disciplines_idDiscipline" = var_discipline_id 
                  AND s."idStatisticType" = NEW."idStatisticType"
            );

    ELSIF TG_OP = 'UPDATE' THEN
        -- Handle old record (subtract old values)
        SELECT "disciplines_idDiscipline" INTO var_old_discipline_id 
        FROM statistic_types 
        WHERE "idStatisticType" = OLD."idStatisticType";
        
        SELECT "idPlayer" INTO var_old_player_id 
        FROM team_players 
        WHERE "idTeamPlayer" = OLD."idTeamPlayer";

        -- Handle new record (add new values)
        SELECT "disciplines_idDiscipline" INTO var_discipline_id 
        FROM statistic_types 
        WHERE "idStatisticType" = NEW."idStatisticType";
        
        SELECT "idPlayer" INTO var_player_id 
        FROM team_players 
        WHERE "idTeamPlayer" = NEW."idTeamPlayer";

        -- If the key fields changed, we need to update both old and new records
        IF var_old_player_id != var_player_id OR var_old_discipline_id != var_discipline_id OR OLD."idStatisticType" != NEW."idStatisticType" THEN
            -- Update old record (subtract)
            UPDATE player_discipline_stats
            SET total_value = total_value - OLD."value",
                games_played = (
                    SELECT COUNT(DISTINCT s."idGame")
                    FROM statistics s
                    JOIN statistic_types st ON st."idStatisticType" = s."idStatisticType"
                    JOIN team_players tp ON tp."idTeamPlayer" = s."idTeamPlayer"
                    WHERE tp."idPlayer" = var_old_player_id 
                      AND st."disciplines_idDiscipline" = var_old_discipline_id 
                      AND s."idStatisticType" = OLD."idStatisticType"
                      AND s."idStatistic" != OLD."idStatistic"  -- Exclude the current record
                )
            WHERE player_id = var_old_player_id 
              AND discipline_id = var_old_discipline_id 
              AND statistic_type_id = OLD."idStatisticType";

            -- Insert or update new record (add)
            INSERT INTO player_discipline_stats (player_id, discipline_id, statistic_type_id, total_value, games_played)
            VALUES (var_player_id, var_discipline_id, NEW."idStatisticType", NEW."value", 1)
            ON CONFLICT (player_id, discipline_id, statistic_type_id)
            DO UPDATE SET
                total_value = player_discipline_stats.total_value + NEW."value",
                games_played = (
                    SELECT COUNT(DISTINCT s."idGame")
                    FROM statistics s
                    JOIN statistic_types st ON st."idStatisticType" = s."idStatisticType"
                    JOIN team_players tp ON tp."idTeamPlayer" = s."idTeamPlayer"
                    WHERE tp."idPlayer" = var_player_id 
                      AND st."disciplines_idDiscipline" = var_discipline_id 
                      AND s."idStatisticType" = NEW."idStatisticType"
                );
        ELSE
            -- Same key fields, just update the value
            UPDATE player_discipline_stats
            SET total_value = total_value - OLD."value" + NEW."value"
            WHERE player_id = var_player_id 
              AND discipline_id = var_discipline_id 
              AND statistic_type_id = NEW."idStatisticType";
        END IF;

    ELSIF TG_OP = 'DELETE' THEN
        -- Get discipline and player for deleted record
        SELECT "disciplines_idDiscipline" INTO var_discipline_id 
        FROM statistic_types 
        WHERE "idStatisticType" = OLD."idStatisticType";
        
        SELECT "idPlayer" INTO var_player_id 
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
                WHERE tp."idPlayer" = var_player_id 
                  AND st."disciplines_idDiscipline" = var_discipline_id 
                  AND s."idStatisticType" = OLD."idStatisticType"
                  AND s."idStatistic" != OLD."idStatistic"  -- Exclude the deleted record
            )
        WHERE player_id = var_player_id 
          AND discipline_id = var_discipline_id 
          AND statistic_type_id = OLD."idStatisticType";

        -- Clean up records with 0 games played
        DELETE FROM player_discipline_stats
        WHERE player_id = var_player_id 
          AND discipline_id = var_discipline_id 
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


--------------------------------------------------------------------------------------
--- TRIGGER TO CALCLULATE WON GAMES
--------------------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION update_player_stats_on_game_result()
RETURNS TRIGGER AS $$
DECLARE
    rec RECORD;
    old_game_result INTEGER;
    new_game_result INTEGER;
    player_team_id INTEGER;
    tournament_team1_id INTEGER;
    tournament_team2_id INTEGER;
    current_game_id INTEGER;
BEGIN
    IF TG_OP = 'INSERT' AND NEW.winner IS NOT NULL AND NEW.status = 'completed' THEN
        current_game_id := NEW."idGame";
        
        -- Get tournament team IDs from the game
        SELECT tt1."idTournamentTeam", tt2."idTournamentTeam" 
        INTO tournament_team1_id, tournament_team2_id
        FROM tournament_teams tt1, tournament_teams tt2
        WHERE tt1."idTournamentTeam" = NEW."idTeam1" 
          AND tt2."idTournamentTeam" = NEW."idTeam2";
        
        -- Loop through all players who participated in this game
        FOR rec IN 
            SELECT DISTINCT 
                tp."idPlayer" as player_id,
                tp."idTeam" as team_id,
                st."disciplines_idDiscipline" as discipline_id
            FROM team_state_games tsg
            JOIN team_players tp ON tp."idTeamPlayer" = tsg."idTeamPlayer"
            JOIN statistics s ON s."idTeamPlayer" = tsg."idTeamPlayer" AND s."idGame" = current_game_id
            JOIN statistic_types st ON st."idStatisticType" = s."idStatisticType"
            WHERE tsg."idGame" = current_game_id
        LOOP
            -- Determine game result for this player's team
            new_game_result := CASE
                WHEN NEW.winner = 0 THEN 0  -- Draw
                WHEN NEW.winner = 1 AND rec.team_id = tournament_team1_id THEN 1   -- Team1 won, player on team1
                WHEN NEW.winner = 1 AND rec.team_id = tournament_team2_id THEN -1  -- Team1 won, player on team2
                WHEN NEW.winner = 2 AND rec.team_id = tournament_team1_id THEN -1  -- Team2 won, player on team1
                WHEN NEW.winner = 2 AND rec.team_id = tournament_team2_id THEN 1   -- Team2 won, player on team2
                ELSE NULL
            END;
            
            -- Add new result
            IF new_game_result = 1 THEN
                UPDATE player_discipline_game_stats
                SET games_won = games_won + 1
                WHERE player_id = rec.player_id 
                  AND discipline_id = rec.discipline_id;
                
                -- Insert record if it doesn't exist
                IF NOT FOUND THEN
                    INSERT INTO player_discipline_game_stats (player_id, discipline_id, games_won)
                    VALUES (rec.player_id, rec.discipline_id, 1);
                END IF;
            ELSIF new_game_result = 0 THEN
                UPDATE player_discipline_game_stats
                SET games_drawn = games_drawn + 1
                WHERE player_id = rec.player_id 
                  AND discipline_id = rec.discipline_id;
                
                -- Insert record if it doesn't exist
                IF NOT FOUND THEN
                    INSERT INTO player_discipline_game_stats (player_id, discipline_id, games_drawn)
                    VALUES (rec.player_id, rec.discipline_id, 1);
                END IF;
            ELSIF new_game_result = -1 THEN
                UPDATE player_discipline_game_stats
                SET games_lost = games_lost + 1
                WHERE player_id = rec.player_id 
                  AND discipline_id = rec.discipline_id;
                
                -- Insert record if it doesn't exist
                IF NOT FOUND THEN
                    INSERT INTO player_discipline_game_stats (player_id, discipline_id, games_lost)
                    VALUES (rec.player_id, rec.discipline_id, 1);
                END IF;
            END IF;
        END LOOP;
        
    ELSIF TG_OP = 'UPDATE' AND (OLD.winner IS DISTINCT FROM NEW.winner) AND NEW.status = 'completed' THEN
        current_game_id := NEW."idGame";
        
        -- Get tournament team IDs from the game
        SELECT tt1."idTournamentTeam", tt2."idTournamentTeam" 
        INTO tournament_team1_id, tournament_team2_id
        FROM tournament_teams tt1, tournament_teams tt2
        WHERE tt1."idTournamentTeam" = NEW."idTeam1" 
          AND tt2."idTournamentTeam" = NEW."idTeam2";
        
        -- Loop through all players who participated in this game
        FOR rec IN 
            SELECT DISTINCT 
                tp."idPlayer" as player_id,
                tp."idTeam" as team_id,
                st."disciplines_idDiscipline" as discipline_id
            FROM team_state_games tsg
            JOIN team_players tp ON tp."idTeamPlayer" = tsg."idTeamPlayer"
            JOIN statistics s ON s."idTeamPlayer" = tsg."idTeamPlayer" AND s."idGame" = NEW."idGame"
            JOIN statistic_types st ON st."idStatisticType" = s."idStatisticType"
            WHERE tsg."idGame" = NEW."idGame"
        LOOP
            -- Determine old game result for this player's team
            old_game_result := CASE
                WHEN OLD.winner IS NULL THEN NULL
                WHEN OLD.winner = 0 THEN 0  -- Draw
                WHEN OLD.winner = 1 AND rec.team_id = tournament_team1_id THEN 1   -- Team1 won, player on team1
                WHEN OLD.winner = 1 AND rec.team_id = tournament_team2_id THEN -1 -- Team1 won, player on team2
                WHEN OLD.winner = 2 AND rec.team_id = tournament_team1_id THEN -1 -- Team2 won, player on team1
                WHEN OLD.winner = 2 AND rec.team_id = tournament_team2_id THEN 1  -- Team2 won, player on team2
                ELSE NULL
            END;
            
            -- Determine new game result for this player's team
            new_game_result := CASE
                WHEN NEW.winner IS NULL THEN NULL
                WHEN NEW.winner = 0 THEN 0  -- Draw
                WHEN NEW.winner = 1 AND rec.team_id = tournament_team1_id THEN 1   -- Team1 won, player on team1
                WHEN NEW.winner = 1 AND rec.team_id = tournament_team2_id THEN -1 -- Team1 won, player on team2
                WHEN NEW.winner = 2 AND rec.team_id = tournament_team1_id THEN -1 -- Team2 won, player on team1
                WHEN NEW.winner = 2 AND rec.team_id = tournament_team2_id THEN 1  -- Team2 won, player on team2
                ELSE NULL
            END;
            
            -- Update player stats if the result actually changed
            IF old_game_result IS DISTINCT FROM new_game_result THEN
                -- Subtract old result
                IF old_game_result = 1 THEN
                    UPDATE player_discipline_game_stats
                    SET games_won = games_won - 1
                    WHERE player_id = rec.player_id 
                      AND discipline_id = rec.discipline_id;
                ELSIF old_game_result = 0 THEN
                    UPDATE player_discipline_game_stats
                    SET games_drawn = games_drawn - 1
                    WHERE player_id = rec.player_id 
                      AND discipline_id = rec.discipline_id;
                ELSIF old_game_result = -1 THEN
                    UPDATE player_discipline_game_stats
                    SET games_lost = games_lost - 1
                    WHERE player_id = rec.player_id 
                      AND discipline_id = rec.discipline_id;
                END IF;
                
                -- Add new result
                IF new_game_result = 1 THEN
                    UPDATE player_discipline_game_stats
                    SET games_won = games_won + 1
                    WHERE player_id = rec.player_id 
                      AND discipline_id = rec.discipline_id;
                    
                    -- Insert record if it doesn't exist
                    IF NOT FOUND THEN
                        INSERT INTO player_discipline_game_stats (player_id, discipline_id, games_won)
                        VALUES (rec.player_id, rec.discipline_id, 1);
                    END IF;
                ELSIF new_game_result = 0 THEN
                    UPDATE player_discipline_game_stats
                    SET games_drawn = games_drawn + 1
                    WHERE player_id = rec.player_id 
                      AND discipline_id = rec.discipline_id;
                    
                    -- Insert record if it doesn't exist
                    IF NOT FOUND THEN
                        INSERT INTO player_discipline_game_stats (player_id, discipline_id, games_drawn)
                        VALUES (rec.player_id, rec.discipline_id, 1);
                    END IF;
                ELSIF new_game_result = -1 THEN
                    UPDATE player_discipline_game_stats
                    SET games_lost = games_lost + 1
                    WHERE player_id = rec.player_id 
                      AND discipline_id = rec.discipline_id;
                    
                    -- Insert record if it doesn't exist
                    IF NOT FOUND THEN
                        INSERT INTO player_discipline_game_stats (player_id, discipline_id, games_lost)
                        VALUES (rec.player_id, rec.discipline_id, 1);
                    END IF;
                END IF;
            END IF;
        END LOOP;
        
    ELSIF TG_OP = 'DELETE' AND OLD.winner IS NOT NULL AND OLD.status = 'completed' THEN
        current_game_id := OLD."idGame";
        
        -- Get tournament team IDs from the game
        SELECT tt1."idTournamentTeam", tt2."idTournamentTeam" 
        INTO tournament_team1_id, tournament_team2_id
        FROM tournament_teams tt1, tournament_teams tt2
        WHERE tt1."idTournamentTeam" = OLD."idTeam1" 
          AND tt2."idTournamentTeam" = OLD."idTeam2";
        
        -- Loop through all players who participated in this game
        FOR rec IN 
            SELECT DISTINCT 
                tp."idPlayer" as player_id,
                tp."idTeam" as team_id,
                st."disciplines_idDiscipline" as discipline_id
            FROM team_state_games tsg
            JOIN team_players tp ON tp."idTeamPlayer" = tsg."idTeamPlayer"
            JOIN statistics s ON s."idTeamPlayer" = tsg."idTeamPlayer" AND s."idGame" = current_game_id
            JOIN statistic_types st ON st."idStatisticType" = s."idStatisticType"
            WHERE tsg."idGame" = current_game_id
        LOOP
            -- Determine game result for this player's team
            old_game_result := CASE
                WHEN OLD.winner = 0 THEN 0  -- Draw
                WHEN OLD.winner = 1 AND rec.team_id = tournament_team1_id THEN 1   -- Team1 won, player on team1
                WHEN OLD.winner = 1 AND rec.team_id = tournament_team2_id THEN -1 -- Team1 won, player on team2
                WHEN OLD.winner = 2 AND rec.team_id = tournament_team1_id THEN -1 -- Team2 won, player on team1
                WHEN OLD.winner = 2 AND rec.team_id = tournament_team2_id THEN 1  -- Team2 won, player on team2
                ELSE NULL
            END;
            
            -- Subtract old result
            IF old_game_result = 1 THEN
                UPDATE player_discipline_game_stats
                SET games_won = games_won - 1
                WHERE player_id = rec.player_id 
                  AND discipline_id = rec.discipline_id;
            ELSIF old_game_result = 0 THEN
                UPDATE player_discipline_game_stats
                SET games_drawn = games_drawn - 1
                WHERE player_id = rec.player_id 
                  AND discipline_id = rec.discipline_id;
            ELSIF old_game_result = -1 THEN
                UPDATE player_discipline_game_stats
                SET games_lost = games_lost - 1
                WHERE player_id = rec.player_id 
                  AND discipline_id = rec.discipline_id;
            END IF;
        END LOOP;
    END IF;

    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Create the trigger
DROP TRIGGER IF EXISTS trigger_update_player_stats_on_game_result ON games;

CREATE TRIGGER trigger_update_player_stats_on_game_result
    AFTER INSERT OR UPDATE OR DELETE ON games
    FOR EACH ROW
    EXECUTE FUNCTION update_player_stats_on_game_result();