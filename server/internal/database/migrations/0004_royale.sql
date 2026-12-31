-- Last Banner: a match and what each human took out of it. Additive: no column of an
-- existing table changes. The result row is the guard that pays a prize once, and it is
-- written in the same transaction that adds the prize to the character.
CREATE TABLE royale_matches (
    id             TEXT PRIMARY KEY,
    mode           TEXT NOT NULL,
    started_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    ended_at       TIMESTAMPTZ,
    humans         INTEGER NOT NULL DEFAULT 0 CHECK (humans >= 0),
    bots           INTEGER NOT NULL DEFAULT 0 CHECK (bots >= 0),
    rated          BOOLEAN NOT NULL DEFAULT false,
    config_version TEXT NOT NULL DEFAULT ''
);

-- one row per human player; bots are not stored
CREATE TABLE royale_results (
    match_id     TEXT NOT NULL REFERENCES royale_matches (id) ON DELETE CASCADE,
    character_id BIGINT NOT NULL REFERENCES characters (id) ON DELETE CASCADE,
    place        INTEGER NOT NULL CHECK (place >= 1),
    human_place  INTEGER NOT NULL CHECK (human_place >= 1),
    player_kills INTEGER NOT NULL DEFAULT 0 CHECK (player_kills >= 0),
    bot_kills    INTEGER NOT NULL DEFAULT 0 CHECK (bot_kills >= 0),
    damage       INTEGER NOT NULL DEFAULT 0 CHECK (damage >= 0),
    survived_s   INTEGER NOT NULL DEFAULT 0 CHECK (survived_s >= 0),
    class        TEXT NOT NULL,
    gold         INTEGER NOT NULL DEFAULT 0 CHECK (gold >= 0),
    xp           INTEGER NOT NULL DEFAULT 0 CHECK (xp >= 0),
    paid_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (match_id, character_id)
);
CREATE INDEX royale_results_character_idx ON royale_results (character_id);
