package database

import (
	"context"
	"time"

	"github.com/jackc/pgx/v5"

	"twinrealms/server/internal/config"
)

// Match is one battle royale as it is stored. A match row is opened when the arena
// opens and closed when the result is written; the players live in its memory only.
type Match struct {
	ID        string
	Mode      string
	StartedAt time.Time
	Humans    int
	Bots      int
}

// Result is one human player's outcome in a match, as it is stored and paid.
type Result struct {
	MatchID     string
	CharacterID int64
	Place       int // overall place, bots included
	HumanPlace  int // place among the humans
	PlayerKills int
	BotKills    int
	Damage      int
	SurvivedS   int
	Class       string
	Gold, XP    int
}

func (db *DB) OpenMatch(ctx context.Context, m Match) error {
	_, err := db.pool.Exec(ctx, `INSERT INTO royale_matches (id, mode, started_at, humans, bots)
		VALUES ($1, $2, $3, $4, $5)`, m.ID, m.Mode, m.StartedAt, m.Humans, m.Bots)
	return translate(err)
}

func (db *DB) CloseMatch(ctx context.Context, id string, ended time.Time) error {
	_, err := db.pool.Exec(ctx, `UPDATE royale_matches SET ended_at = $2 WHERE id = $1`, id, ended)
	return translate(err)
}

// Settle writes one result and pays it to the original character in a single
// transaction. It reports whether this call paid: a result that is already stored pays
// nothing, so a repeated frame or a retried settle cannot pay twice.
//
// The character row is locked while it is read, so two results arriving together cannot
// lose one of the two increments, and the level curve is the game's own (config.Combat),
// so an account levelled here and a player levelled in a zone cannot drift apart.
// saved_at is written inside the transaction, and with the same clock every other save
// uses: a snapshot taken before the match is then refused by the save guard instead of
// overwriting the prize, and a save made after the match is not refused because two
// clocks disagree.
func (db *DB) Settle(ctx context.Context, r Result, curve config.Combat, at time.Time) (paid bool, err error) {
	err = pgx.BeginFunc(ctx, db.pool, func(tx pgx.Tx) error {
		var level, xp, points int
		if err := tx.QueryRow(ctx, `SELECT level, xp, points FROM characters WHERE id = $1 FOR UPDATE`, r.CharacterID).
			Scan(&level, &xp, &points); err != nil {
			return err
		}
		tag, err := tx.Exec(ctx, `INSERT INTO royale_results (match_id, character_id, place, human_place,
			player_kills, bot_kills, damage, survived_s, class, gold, xp)
			VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
			ON CONFLICT (match_id, character_id) DO NOTHING`,
			r.MatchID, r.CharacterID, r.Place, r.HumanPlace, r.PlayerKills, r.BotKills, r.Damage, r.SurvivedS,
			r.Class, r.Gold, r.XP)
		if err != nil {
			return err
		}
		if tag.RowsAffected() == 0 { // this result is already in the table: it paid then
			return nil
		}
		level, xp, gained := curve.Advance(level, xp, r.XP)
		// A level heals to full, the same as it does in a zone, so the column goes back to
		// NULL, which is what "full" means here.
		_, err = tx.Exec(ctx, `UPDATE characters SET gold = gold + $2, level = $3, xp = $4, points = points + $5,
			hp = CASE WHEN $6 > 0 THEN NULL ELSE hp END, mp = CASE WHEN $6 > 0 THEN NULL ELSE mp END,
			saved_at = $7 WHERE id = $1`, r.CharacterID, r.Gold, level, xp, gained, gained, at)
		paid = err == nil
		return err
	})
	return paid, translate(err)
}
