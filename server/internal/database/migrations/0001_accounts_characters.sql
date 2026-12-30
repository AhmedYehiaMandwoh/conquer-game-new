CREATE TABLE accounts (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username      TEXT NOT NULL CHECK (username ~ '^[A-Za-z0-9_]{3,20}$'),
    password_hash TEXT NOT NULL,
    banned_until  TIMESTAMPTZ,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_login_at TIMESTAMPTZ
);
CREATE UNIQUE INDEX accounts_username_key ON accounts (lower(username));

CREATE TABLE player_sessions (
    token_hash BYTEA PRIMARY KEY,
    account_id BIGINT NOT NULL REFERENCES accounts (id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX player_sessions_account_idx ON player_sessions (account_id);

CREATE TABLE characters (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    account_id BIGINT NOT NULL REFERENCES accounts (id) ON DELETE CASCADE,
    name       TEXT NOT NULL CHECK (name ~ '^[A-Za-z][A-Za-z0-9]{2,15}$'),
    class      TEXT NOT NULL,
    appearance SMALLINT NOT NULL DEFAULT 0 CHECK (appearance >= 0),
    level      INTEGER NOT NULL DEFAULT 1 CHECK (level >= 1),
    map_id     TEXT NOT NULL,
    x          DOUBLE PRECISION NOT NULL,
    y          DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- game-server clock; keeps a delayed autosave from overwriting a newer position
    position_saved_at TIMESTAMPTZ
);
CREATE UNIQUE INDEX characters_name_key ON characters (lower(name));
CREATE INDEX characters_account_idx ON characters (account_id);
