CREATE OR REPLACE FUNCTION update_player_discipline_stats()
RETURNS TRIGGER AS $$
DECLARE
    discipline_id INTEGER;
    player_id INTEGER;
    stat_type_id INTEGER;
    value_diff FLOAT;
BEGIN
    IF TG_OP = 'INSERT' THEN
        -- Get discipline and player
        SELECT discipline_id INTO discipline_id FROM statistic_types WHERE id = NEW.idStatisticType;
        SELECT player_id INTO player_id FROM team_players WHERE id = NEW.idTeamPlayer;

        -- Insert or update aggregation
        INSERT INTO player_discipline_stats (player_id, discipline_id, statistic_type_id, total_value, games_played)
        VALUES (player_id, discipline_id, NEW.idStatisticType, NEW.value, 1)
        ON CONFLICT (player_id, discipline_id, statistic_type_id)
        DO UPDATE SET
            total_value = player_discipline_stats.total_value + NEW.value,
            games_played = player_discipline_stats.games_played + 1;

    ELSIF TG_OP = 'UPDATE' THEN
        -- Handle change in value or player/statistic_type
        -- Subtract old value first
        SELECT discipline_id INTO discipline_id FROM statistic_types WHERE id = OLD.idStatisticType;
        SELECT player_id INTO player_id FROM team_players WHERE id = OLD.idTeamPlayer;
        UPDATE player_discipline_stats
        SET total_value = total_value - OLD.value,
            games_played = games_played - 1
        WHERE player_id = player_id AND discipline_id = discipline_id AND statistic_type_id = OLD.idStatisticType;

        -- Add new value
        SELECT discipline_id INTO discipline_id FROM statistic_types WHERE id = NEW.idStatisticType;
        SELECT player_id INTO player_id FROM team_players WHERE id = NEW.idTeamPlayer;
        INSERT INTO player_discipline_stats (player_id, discipline_id, statistic_type_id, total_value, games_played)
        VALUES (player_id, discipline_id, NEW.idStatisticType, NEW.value, 1)
        ON CONFLICT (player_id, discipline_id, statistic_type_id)
        DO UPDATE SET
            total_value = player_discipline_stats.total_value + NEW.value,
            games_played = player_discipline_stats.games_played + 1;

    ELSIF TG_OP = 'DELETE' THEN
        -- Subtract deleted value
        SELECT discipline_id INTO discipline_id FROM statistic_types WHERE id = OLD.idStatisticType;
        SELECT player_id INTO player_id FROM team_players WHERE id = OLD.idTeamPlayer;
        UPDATE player_discipline_stats
        SET total_value = total_value - OLD.value,
            games_played = games_played - 1
        WHERE player_id = player_id AND discipline_id = discipline_id AND statistic_type_id = OLD.idStatisticType;
    END IF;

    RETURN NULL; -- Triggers after operation; return value not needed
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trigger_update_player_discipline_stats ON statistics;

CREATE TRIGGER trigger_update_player_discipline_stats
AFTER INSERT OR UPDATE OR DELETE ON statistics
FOR EACH ROW
EXECUTE FUNCTION update_player_discipline_stats();
