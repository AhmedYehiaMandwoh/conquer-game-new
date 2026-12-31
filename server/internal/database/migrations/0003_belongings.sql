ALTER TABLE characters
    ADD COLUMN gold  INTEGER NOT NULL DEFAULT 0 CHECK (gold >= 0),
    ADD COLUMN state JSONB; -- bag, gear and quests; NULL until the starter kit is handed out

CREATE TABLE guilds (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name       TEXT NOT NULL CHECK (name ~ '^[A-Za-z][A-Za-z0-9 ]{1,18}[A-Za-z0-9]$'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX guilds_name_key ON guilds (lower(name));

ALTER TABLE characters
    ADD COLUMN guild_id        BIGINT REFERENCES guilds (id) ON DELETE SET NULL,
    ADD COLUMN guild_leader    BOOLEAN NOT NULL DEFAULT false,
    ADD COLUMN guild_joined_at TIMESTAMPTZ;
CREATE INDEX characters_guild_idx ON characters (guild_id);
