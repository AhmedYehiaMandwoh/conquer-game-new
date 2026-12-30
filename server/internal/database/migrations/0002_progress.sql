ALTER TABLE characters
    ADD COLUMN xp       INTEGER NOT NULL DEFAULT 0 CHECK (xp >= 0),
    ADD COLUMN points   INTEGER NOT NULL DEFAULT 0 CHECK (points >= 0),
    ADD COLUMN strength INTEGER NOT NULL DEFAULT 0 CHECK (strength >= 0),
    ADD COLUMN agility  INTEGER NOT NULL DEFAULT 0 CHECK (agility >= 0),
    ADD COLUMN vitality INTEGER NOT NULL DEFAULT 0 CHECK (vitality >= 0),
    ADD COLUMN spirit   INTEGER NOT NULL DEFAULT 0 CHECK (spirit >= 0),
    ADD COLUMN hp       INTEGER, -- NULL means full
    ADD COLUMN mp       INTEGER;
COMMENT ON COLUMN characters.strength IS 'points spent by the player, on top of the class base in game.json';
ALTER TABLE characters RENAME COLUMN position_saved_at TO saved_at;
