CREATE TABLE player_discipline_stats (
    id SERIAL PRIMARY KEY,
    player_id INTEGER NOT NULL,
    discipline_id INTEGER NOT NULL,
    statistic_type_id INTEGER NOT NULL,
    total_value FLOAT NOT NULL DEFAULT 0,
    games_played INTEGER NOT NULL DEFAULT 0,
    UNIQUE (player_id, discipline_id, statistic_type_id)
);


CREATE TABLE player_discipline_game_stats (
    id SERIAL PRIMARY KEY,
    player_id INTEGER NOT NULL,
    discipline_id INTEGER NOT NULL,
    games_won INTEGER DEFAULT 0,
    games_lost INTEGER DEFAULT 0,
    games_drawn INTEGER DEFAULT 0,
    CONSTRAINT unique_player_discipline UNIQUE (player_id, discipline_id)
);

-- Create indexes for better performance
CREATE INDEX idx_player_discipline_game_stats_player ON player_discipline_game_stats(player_id);
CREATE INDEX idx_player_discipline_game_stats_discipline ON player_discipline_game_stats(discipline_id);

