// Package database is the only code that talks to PostgreSQL.
package database

import (
	"context"
	"embed"
	"errors"
	"fmt"
	"io/fs"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
)

//go:embed migrations/*.sql
var migrations embed.FS

var (
	ErrTaken    = errors.New("already taken")
	ErrNotFound = errors.New("not found")
	ErrLimit    = errors.New("limit reached")
)

type Account struct {
	ID           int64
	PasswordHash string
	Banned       bool
}

type Character struct {
	ID         int64
	Name       string
	Class      string
	Appearance int
	Level      int
	MapID      string
	X, Y       float64

	XP, Points                          int
	Strength, Agility, Vitality, Spirit int // points spent by the player
	HP, MP                              int // -1 means full
	Gold                                int
	State                               []byte // bag, gear and quests as JSON; nil for a new character
}

type DB struct{ pool *pgxpool.Pool }

// Open connects (retrying while PostgreSQL starts) and applies migrations.
func Open(ctx context.Context, url string) (*DB, error) {
	pool, err := pgxpool.New(ctx, url)
	if err != nil {
		return nil, err
	}
	for try := 0; ; try++ {
		if err = pool.Ping(ctx); err == nil {
			break
		}
		if try >= 30 || ctx.Err() != nil {
			pool.Close()
			return nil, fmt.Errorf("database unreachable: %w", err)
		}
		time.Sleep(time.Second)
	}
	db := &DB{pool}
	if err := db.migrate(ctx); err != nil {
		pool.Close()
		return nil, err
	}
	return db, nil
}

func (db *DB) Close() { db.pool.Close() }

func (db *DB) migrate(ctx context.Context) error {
	files, err := fs.Glob(migrations, "migrations/*.sql") // sorted by name
	if err != nil {
		return err
	}
	return pgx.BeginFunc(ctx, db.pool, func(tx pgx.Tx) error {
		// serialises servers that start at the same time
		if _, err := tx.Exec(ctx, `SELECT pg_advisory_xact_lock(727001)`); err != nil {
			return err
		}
		if _, err := tx.Exec(ctx, `CREATE TABLE IF NOT EXISTS schema_migrations (
			name TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())`); err != nil {
			return err
		}
		for _, f := range files {
			tag, err := tx.Exec(ctx, `INSERT INTO schema_migrations (name) VALUES ($1) ON CONFLICT DO NOTHING`, f)
			if err != nil {
				return err
			}
			if tag.RowsAffected() == 0 {
				continue
			}
			sql, err := migrations.ReadFile(f)
			if err != nil {
				return err
			}
			if _, err := tx.Exec(ctx, string(sql)); err != nil {
				return fmt.Errorf("migration %s: %w", f, err)
			}
		}
		return nil
	})
}

func translate(err error) error {
	var pg *pgconn.PgError
	if errors.As(err, &pg) && pg.Code == "23505" {
		return ErrTaken
	}
	if errors.Is(err, pgx.ErrNoRows) {
		return ErrNotFound
	}
	return err
}

func (db *DB) CreateAccount(ctx context.Context, username, hash string) (int64, error) {
	var id int64
	err := db.pool.QueryRow(ctx, `INSERT INTO accounts (username, password_hash) VALUES ($1, $2) RETURNING id`, username, hash).Scan(&id)
	return id, translate(err)
}

func (db *DB) AccountByName(ctx context.Context, username string) (Account, error) {
	var a Account
	err := db.pool.QueryRow(ctx, `SELECT id, password_hash, coalesce(banned_until > now(), false)
		FROM accounts WHERE lower(username) = lower($1)`, username).Scan(&a.ID, &a.PasswordHash, &a.Banned)
	return a, translate(err)
}

// StartSession stores a hashed token and drops the account's older ones.
func (db *DB) StartSession(ctx context.Context, accountID int64, tokenHash []byte, ttl time.Duration) error {
	return pgx.BeginFunc(ctx, db.pool, func(tx pgx.Tx) error {
		if _, err := tx.Exec(ctx, `DELETE FROM player_sessions WHERE account_id = $1 OR expires_at < now()`, accountID); err != nil {
			return err
		}
		if _, err := tx.Exec(ctx, `UPDATE accounts SET last_login_at = now() WHERE id = $1`, accountID); err != nil {
			return err
		}
		_, err := tx.Exec(ctx, `INSERT INTO player_sessions (token_hash, account_id, expires_at) VALUES ($1, $2, $3)`,
			tokenHash, accountID, time.Now().Add(ttl))
		return err
	})
}

func (db *DB) AccountBySession(ctx context.Context, tokenHash []byte) (Account, error) {
	var a Account
	err := db.pool.QueryRow(ctx, `SELECT a.id, coalesce(a.banned_until > now(), false)
		FROM player_sessions s JOIN accounts a ON a.id = s.account_id
		WHERE s.token_hash = $1 AND s.expires_at > now()`, tokenHash).Scan(&a.ID, &a.Banned)
	return a, translate(err)
}

func (db *DB) EndSession(ctx context.Context, tokenHash []byte) error {
	_, err := db.pool.Exec(ctx, `DELETE FROM player_sessions WHERE token_hash = $1`, tokenHash)
	return err
}

const charCols = `id, name, class, appearance, level, map_id, x, y, xp, points, strength, agility, vitality, spirit, coalesce(hp, -1), coalesce(mp, -1), gold, state`

func scanCharacter(row pgx.CollectableRow) (Character, error) {
	var c Character
	err := row.Scan(&c.ID, &c.Name, &c.Class, &c.Appearance, &c.Level, &c.MapID, &c.X, &c.Y,
		&c.XP, &c.Points, &c.Strength, &c.Agility, &c.Vitality, &c.Spirit, &c.HP, &c.MP, &c.Gold, &c.State)
	return c, err
}

func (db *DB) Characters(ctx context.Context, accountID int64) ([]Character, error) {
	rows, err := db.pool.Query(ctx, `SELECT `+charCols+` FROM characters WHERE account_id = $1 ORDER BY id`, accountID)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, scanCharacter)
}

// Character loads a character only if the account owns it.
func (db *DB) Character(ctx context.Context, accountID, id int64) (Character, error) {
	rows, err := db.pool.Query(ctx, `SELECT `+charCols+` FROM characters WHERE account_id = $1 AND id = $2`, accountID, id)
	if err != nil {
		return Character{}, err
	}
	c, err := pgx.CollectExactlyOneRow(rows, scanCharacter)
	return c, translate(err)
}

func (db *DB) CreateCharacter(ctx context.Context, accountID int64, c Character, limit int) error {
	err := pgx.BeginFunc(ctx, db.pool, func(tx pgx.Tx) error {
		// lock the account row so parallel requests cannot exceed the limit
		var n int
		if _, err := tx.Exec(ctx, `SELECT 1 FROM accounts WHERE id = $1 FOR UPDATE`, accountID); err != nil {
			return err
		}
		if err := tx.QueryRow(ctx, `SELECT count(*) FROM characters WHERE account_id = $1`, accountID).Scan(&n); err != nil {
			return err
		}
		if n >= limit {
			return ErrLimit
		}
		_, err := tx.Exec(ctx, `INSERT INTO characters (account_id, name, class, appearance, map_id, x, y)
			VALUES ($1, $2, $3, $4, $5, $6, $7)`, accountID, c.Name, c.Class, c.Appearance, c.MapID, c.X, c.Y)
		return err
	})
	return translate(err)
}

// SaveCharacter stores progress and position. It ignores snapshots older than the one already stored.
// SetAppearance stores the look a character is played with, after a class lost one of them.
func (db *DB) SetAppearance(ctx context.Context, id int64, appearance int) error {
	_, err := db.pool.Exec(ctx, `UPDATE characters SET appearance = $2 WHERE id = $1`, id, appearance)
	return err
}

// SaveCharacter stores progress and position. A snapshot older than the one already
// stored is ignored, and it reports whether the row was written: false means a newer
// save is there, or there is no such character. The caller that must not go on without
// the save (a match's drop) reads that answer; nothing else can tell a refused write
// from a written one, because an UPDATE that matches no row is not an error.
func (db *DB) SaveCharacter(ctx context.Context, c Character, at time.Time) (bool, error) {
	tag, err := db.pool.Exec(ctx, `UPDATE characters SET map_id = $2, x = $3, y = $4, level = $5, xp = $6, points = $7,
		strength = $8, agility = $9, vitality = $10, spirit = $11, hp = $12, mp = $13, gold = $15, state = coalesce($16, state), saved_at = $14
		WHERE id = $1 AND (saved_at IS NULL OR saved_at <= $14)`,
		c.ID, c.MapID, c.X, c.Y, c.Level, c.XP, c.Points, c.Strength, c.Agility, c.Vitality, c.Spirit, c.HP, c.MP, at, c.Gold, c.State)
	if err != nil {
		return false, translate(err)
	}
	return tag.RowsAffected() == 1, nil
}
