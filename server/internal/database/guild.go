package database

import (
	"context"
	"errors"

	"github.com/jackc/pgx/v5"
)

var ErrMember = errors.New("already in a guild")

type Guild struct {
	ID     int64
	Name   string
	Leader bool // whether the character asked about leads it
}

type GuildMember struct {
	ID     int64
	Name   string
	Class  string
	Level  int
	Leader bool
}

// GuildOf returns a zero Guild for a character without one.
func (db *DB) GuildOf(ctx context.Context, character int64) (g Guild, err error) {
	err = db.pool.QueryRow(ctx, `SELECT g.id, g.name, c.guild_leader FROM characters c JOIN guilds g ON g.id = c.guild_id
		WHERE c.id = $1`, character).Scan(&g.ID, &g.Name, &g.Leader)
	if errors.Is(err, pgx.ErrNoRows) {
		return Guild{}, nil
	}
	return g, err
}

func (db *DB) CharacterByName(ctx context.Context, name string) (id int64, err error) {
	err = db.pool.QueryRow(ctx, `SELECT id FROM characters WHERE lower(name) = lower($1)`, name).Scan(&id)
	return id, translate(err)
}

func (db *DB) CreateGuild(ctx context.Context, founder int64, name string) (id int64, err error) {
	err = pgx.BeginFunc(ctx, db.pool, func(tx pgx.Tx) error {
		if err := tx.QueryRow(ctx, `INSERT INTO guilds (name) VALUES ($1) RETURNING id`, name).Scan(&id); err != nil {
			return err
		}
		tag, err := tx.Exec(ctx, `UPDATE characters SET guild_id = $2, guild_leader = true, guild_joined_at = now()
			WHERE id = $1 AND guild_id IS NULL`, founder, id)
		if err == nil && tag.RowsAffected() == 0 {
			return ErrMember
		}
		return err
	})
	return id, translate(err)
}

func (db *DB) JoinGuild(ctx context.Context, character, guild int64, limit int) error {
	err := pgx.BeginFunc(ctx, db.pool, func(tx pgx.Tx) error {
		// the row lock keeps parallel joins under the limit and the guild alive
		var n int
		if err := tx.QueryRow(ctx, `SELECT 1 FROM guilds WHERE id = $1 FOR UPDATE`, guild).Scan(&n); err != nil {
			return err
		}
		if err := tx.QueryRow(ctx, `SELECT count(*) FROM characters WHERE guild_id = $1`, guild).Scan(&n); err != nil {
			return err
		}
		if n >= limit {
			return ErrLimit
		}
		tag, err := tx.Exec(ctx, `UPDATE characters SET guild_id = $2, guild_leader = false, guild_joined_at = now()
			WHERE id = $1 AND guild_id IS NULL`, character, guild)
		if err == nil && tag.RowsAffected() == 0 {
			return ErrMember
		}
		return err
	})
	return translate(err)
}

// LeaveGuild removes a member. The longest-serving one takes over from a leader;
// an empty guild disappears.
func (db *DB) LeaveGuild(ctx context.Context, character, guild int64) error {
	return pgx.BeginFunc(ctx, db.pool, func(tx pgx.Tx) error {
		if _, err := tx.Exec(ctx, `SELECT 1 FROM guilds WHERE id = $1 FOR UPDATE`, guild); err != nil {
			return err
		}
		if _, err := tx.Exec(ctx, `UPDATE characters SET guild_id = NULL, guild_leader = false, guild_joined_at = NULL
			WHERE id = $1 AND guild_id = $2`, character, guild); err != nil {
			return err
		}
		if _, err := tx.Exec(ctx, `UPDATE characters SET guild_leader = true WHERE id = (
			SELECT id FROM characters WHERE guild_id = $1 ORDER BY guild_joined_at, id LIMIT 1)
			AND NOT EXISTS (SELECT 1 FROM characters WHERE guild_id = $1 AND guild_leader)`, guild); err != nil {
			return err
		}
		_, err := tx.Exec(ctx, `DELETE FROM guilds WHERE id = $1 AND NOT EXISTS (SELECT 1 FROM characters WHERE guild_id = $1)`, guild)
		return err
	})
}

func (db *DB) GuildMembers(ctx context.Context, guild int64) ([]GuildMember, error) {
	rows, err := db.pool.Query(ctx, `SELECT id, name, class, level, guild_leader FROM characters WHERE guild_id = $1
		ORDER BY guild_leader DESC, guild_joined_at, id`, guild)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[GuildMember])
}
