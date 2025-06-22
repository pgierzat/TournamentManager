CREATE TABLE player_discipline_stats (
    id SERIAL PRIMARY KEY,
    player_id INTEGER NOT NULL,
    discipline_id INTEGER NOT NULL,
    statistic_type_id INTEGER NOT NULL,
    total_value FLOAT NOT NULL DEFAULT 0,
    games_played INTEGER NOT NULL DEFAULT 0,
    UNIQUE (player_id, discipline_id, statistic_type_id)
);
