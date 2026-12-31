package database

import (
	"context"
	"errors"
	"fmt"
	"math/rand/v2"
	"os"
	"testing"
	"time"

	"twinrealms/server/internal/config"
)

// The result of a match is paid once, and it is paid to the row the drop wrote: these
// tests are the database half of that rule, without a server in the way.

// unique makes a name this test owns. The database is shared with the other packages,
// which run at the same time, so the number is random and long rather than a counter.
func unique(prefix string) string {
	return fmt.Sprintf("%s%d", prefix, rand.Int64N(1e14))
}

func openTestDB(t *testing.T) (*DB, *config.Game) {
	t.Helper()
	url := os.Getenv("TEST_DATABASE_URL")
	if url == "" {
		t.Skip("TEST_DATABASE_URL is not set")
	}
	ctx := context.Background()
	db, err := Open(ctx, url)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(db.Close)
	game, err := config.Load("../../config/game.json")
	if err != nil {
		t.Fatal(err)
	}
	return db, game
}

// aCharacter makes an account with one character and returns both ids.
func aCharacter(t *testing.T, db *DB) (account, character int64) {
	t.Helper()
	ctx := context.Background()
	account, err := db.CreateAccount(ctx, unique("u"), "hash")
	if err != nil {
		t.Fatal(err)
	}
	if err := db.CreateCharacter(ctx, account, Character{Name: unique("C"), Class: "warrior", MapID: "twin_city", X: 3, Y: 4}, 5); err != nil {
		t.Fatal(err)
	}
	list, err := db.Characters(ctx, account)
	if err != nil || len(list) != 1 {
		t.Fatalf("characters: %v %v", list, err)
	}
	return account, list[0].ID
}

// aMatch opens a match row, which every result belongs to.
func aMatch(t *testing.T, db *DB) string {
	t.Helper()
	id := unique("m")
	if err := db.OpenMatch(context.Background(), Match{ID: id, Mode: "solo", StartedAt: time.Now(), Humans: 1}); err != nil {
		t.Fatal(err)
	}
	return id
}

func row(t *testing.T, db *DB, account, character int64) Character {
	t.Helper()
	c, err := db.Character(context.Background(), account, character)
	if err != nil {
		t.Fatal(err)
	}
	return c
}

func TestASettlePaysOnce(t *testing.T) {
	db, game := openTestDB(t)
	account, character := aCharacter(t, db)
	id := aMatch(t, db)
	before := row(t, db, account, character)
	r := Result{MatchID: id, CharacterID: character, Place: 1, HumanPlace: 1, Class: "warrior", Gold: 120, XP: 0}

	paid, err := db.Settle(context.Background(), r, game.Combat, time.Now())
	if err != nil || !paid {
		t.Fatalf("the first settle paid=%v err=%v", paid, err)
	}
	if after := row(t, db, account, character); after.Gold != before.Gold+120 {
		t.Fatalf("gold %d, want %d", after.Gold, before.Gold+120)
	}
	paid, err = db.Settle(context.Background(), r, game.Combat, time.Now())
	if err != nil {
		t.Fatal(err)
	}
	if paid {
		t.Fatal("the same result paid twice")
	}
	if after := row(t, db, account, character); after.Gold != before.Gold+120 {
		t.Fatalf("the second settle paid again: gold %d", after.Gold)
	}
}

// Two results for the same character arriving together: the row lock is what keeps one
// increment from being lost.
func TestTwoResultsAtOnceBothCount(t *testing.T) {
	db, game := openTestDB(t)
	account, character := aCharacter(t, db)
	first, second := aMatch(t, db), aMatch(t, db)
	done := make(chan error, 2)
	for _, id := range []string{first, second} {
		go func(id string) {
			_, err := db.Settle(context.Background(), Result{MatchID: id, CharacterID: character, Place: 1, HumanPlace: 1,
				Class: "warrior", Gold: 10}, game.Combat, time.Now())
			done <- err
		}(id)
	}
	for range 2 {
		if err := <-done; err != nil {
			t.Fatal(err)
		}
	}
	if after := row(t, db, account, character); after.Gold != 20 {
		t.Fatalf("gold %d, want 20: one result was lost", after.Gold)
	}
}

// The prize levels the account by the game's own curve, and the row it wrote is what the
// next entry reads.
func TestASettleLevelsWithTheGamesCurve(t *testing.T) {
	db, game := openTestDB(t)
	account, character := aCharacter(t, db)
	id := aMatch(t, db)
	c := game.Combat
	// he comes into the result hurt, to see whether the levels heal him
	hurt := row(t, db, account, character)
	hurt.HP = 5
	if wrote, err := db.SaveCharacter(context.Background(), hurt, time.Now()); err != nil || !wrote {
		t.Fatalf("could not hurt him: %v %v", wrote, err)
	}
	// enough experience to leave two levels and keep ten
	xp := c.NextXP(1) + c.NextXP(2) + 10
	if _, err := db.Settle(context.Background(), Result{MatchID: id, CharacterID: character, Place: 2, HumanPlace: 1,
		Class: "warrior", XP: xp}, c, time.Now()); err != nil {
		t.Fatal(err)
	}
	after := row(t, db, account, character)
	if after.Level != 3 || after.XP != 10 || after.Points != 2*c.PointsPerLevel {
		t.Fatalf("level %d, xp %d, points %d; want 3, 10, %d", after.Level, after.XP, after.Points, 2*c.PointsPerLevel)
	}
	if after.HP != -1 || after.MP != -1 {
		t.Fatalf("hp %d, mp %d: a level did not heal him", after.HP, after.MP)
	}
	// the game agrees: the same experience through the player's own path lands in the same place
	level, left, points := c.Advance(1, 0, xp)
	if level != after.Level || left != after.XP || points != after.Points {
		t.Fatalf("the two paths disagree: player %d/%d/%d, database %d/%d/%d", level, left, points, after.Level, after.XP, after.Points)
	}
}

// A snapshot taken before the match must not overwrite the prize when it lands late.
func TestASnapshotFromBeforeTheMatchIsRefused(t *testing.T) {
	db, game := openTestDB(t)
	account, character := aCharacter(t, db)
	id := aMatch(t, db)
	ctx := context.Background()
	// what the drop wrote, an hour ago
	at := time.Now().Add(-time.Hour)
	old := row(t, db, account, character)
	old.Level, old.Gold = 1, 0
	if wrote, err := db.SaveCharacter(ctx, old, at); err != nil || !wrote {
		t.Fatalf("the drop's save: %v %v", wrote, err)
	}
	if _, err := db.Settle(ctx, Result{MatchID: id, CharacterID: character, Place: 1, HumanPlace: 1,
		Class: "warrior", Gold: 99}, game.Combat, time.Now()); err != nil {
		t.Fatal(err)
	}
	// the same snapshot, arriving after the result
	wrote, err := db.SaveCharacter(ctx, old, at)
	if err != nil {
		t.Fatal(err)
	}
	if wrote {
		t.Fatal("a snapshot from before the match was written over the prize")
	}
	if after := row(t, db, account, character); after.Gold != old.Gold+99 {
		t.Fatalf("gold %d, want %d", after.Gold, old.Gold+99)
	}
	// and a save made after the match is not refused because the clocks disagree: the
	// result stamps the server's clock, the same one every other save stamps
	later := old
	later.Gold = 7
	if wrote, err := db.SaveCharacter(ctx, later, time.Now().Add(time.Second)); err != nil || !wrote {
		t.Fatalf("a save from after the match was refused: wrote %v err %v", wrote, err)
	}
}

// A result for a character that no longer exists is refused before anything is written.
func TestASettleForAGoneCharacterWritesNothing(t *testing.T) {
	db, game := openTestDB(t)
	id := aMatch(t, db)
	_, err := db.Settle(context.Background(), Result{MatchID: id, CharacterID: -1, Place: 1, HumanPlace: 1, Class: "warrior"}, game.Combat, time.Now())
	if !errors.Is(err, ErrNotFound) {
		t.Fatalf("got %v, want ErrNotFound", err)
	}
}
