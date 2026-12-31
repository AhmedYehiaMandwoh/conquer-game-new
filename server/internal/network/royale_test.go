package network

import (
	"context"
	"reflect"
	"testing"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/database"
	"twinrealms/server/internal/protocol"
)

// The five cases the design asks for, driven over real sockets and a real PostgreSQL: a
// whole match, a disconnect and a return, a disconnect with no return, a restart in the
// middle, and the same result sent twice. In every one of them the account before and
// after is the same except for the prize.

// stored reads the character as the database holds it.
func stored(t *testing.T, st *stack, h *hero) database.Character {
	t.Helper()
	ctx := context.Background()
	acc, err := st.db.AccountByName(ctx, h.user)
	if err != nil {
		t.Fatal(err)
	}
	c, err := st.db.Character(ctx, acc.ID, h.id)
	if err != nil {
		t.Fatal(err)
	}
	return c
}

// online reports whether the server still holds a session for the character.
func online(st *stack, id int64) bool {
	st.srv.mu.Lock()
	defer st.srv.mu.Unlock()
	return st.srv.playing[id] != nil
}

// dropped starts a match, drops one hero into it, and waits for the arena to reach him.
func dropped(t *testing.T, st *stack, h *hero) string {
	t.Helper()
	id, err := st.matches.Start("solo", 1, 0)
	if err != nil {
		t.Fatal(err)
	}
	if !st.srv.Drop(id, h.id) {
		t.Fatal("the drop was refused")
	}
	h.enter = protocol.WorldEnter{}
	h.want("world_enter", &h.enter)
	if got := mapID(h.enter); got != st.arena {
		t.Fatalf("dropped into %s, want %s", got, st.arena)
	}
	return id
}

// prize is the result a finished match hands to one hero.
func prize(t *testing.T, h *hero, gold, xp int) database.Result {
	t.Helper()
	return database.Result{CharacterID: h.id, Place: 1, HumanPlace: 1, Class: h.self().Class, Gold: gold, XP: xp, SurvivedS: 120}
}

func withMatch(id string, r database.Result) database.Result {
	r.MatchID = id
	return r
}

// untouched fails the test when the row differs from what the drop left, apart from the
// prize: the gold is added, and so is the experience unless the levels took it.
func untouched(t *testing.T, before, after database.Character, gold, xp int) {
	t.Helper()
	if after.Gold != before.Gold+gold {
		t.Errorf("gold %d, want %d", after.Gold, before.Gold+gold)
	}
	if after.Level == before.Level && after.XP != before.XP+xp {
		t.Errorf("xp %d, want %d", after.XP, before.XP+xp)
	}
	after.Gold, after.XP, after.Level, after.Points = before.Gold, before.XP, before.Level, before.Points
	if !reflect.DeepEqual(after, before) {
		t.Errorf("the match changed the account:\n got %+v\nwant %+v", after, before)
	}
}

// A whole match: the drop writes the account, nothing writes it while the match runs, the
// result pays once, and the player comes back from the row.
func TestAWholeMatchLeavesOnlyThePrize(t *testing.T) {
	st := startServer(t, func(c *config.Game) { c.AutosaveSeconds = 1 })
	a := join(t, st.url, "warrior")
	id := dropped(t, st, a)
	before := stored(t, st, a)
	// long enough for the arena's autosave to fire more than once: it writes nothing
	time.Sleep(1500 * time.Millisecond)
	if saves := st.saves.Load(); saves != 1 {
		t.Fatalf("the character was written %d times: only the drop may write it", saves)
	}
	if now := stored(t, st, a); !reflect.DeepEqual(now, before) {
		t.Fatalf("the match wrote the account:\n got %+v\nwant %+v", now, before)
	}
	if err := st.matches.Finish(id, []database.Result{withMatch(id, prize(t, a, 50, 30))}); err != nil {
		t.Fatal(err)
	}
	a.want("auth_ok", nil) // the character list: the way out of a finished match
	untouched(t, before, stored(t, st, a), 50, 30)
	// and the way back in is a normal entry: the row, in the city
	a.enter = protocol.WorldEnter{}
	a.send("enter", protocol.Enter{CharacterID: a.id})
	a.want("world_enter", &a.enter)
	if got := mapID(a.enter); got != "twin_city" {
		t.Fatalf("came back to %s instead of the city", got)
	}
}

// A disconnect inside a match: the body stays where it is, nothing is saved, and the
// reconnecting client is given the same body back instead of a row from the database.
func TestADisconnectInAMatchReturnsToTheSameBody(t *testing.T) {
	st := startServer(t, nil)
	a := join(t, st.url, "archer")
	id := dropped(t, st, a)
	before := stored(t, st, a)
	at := a.self()
	a.send("move", protocol.MoveRequest{X: at.X + 2, Y: at.Y})
	for { // the zone walks him: wait for the route it chose
		var mv protocol.Move
		a.want("move", &mv)
		if mv.ID == a.id {
			break
		}
	}
	time.Sleep(700 * time.Millisecond) // he arrives
	a.c.CloseNow()
	time.Sleep(300 * time.Millisecond) // the session saves nothing and goes away
	if !st.matches.InMatch(a.id) {
		t.Fatal("the body left the match with the connection")
	}
	if online(st, a.id) {
		t.Fatal("the server still answers with the dead session")
	}
	if now := stored(t, st, a); !reflect.DeepEqual(now, before) {
		t.Fatalf("the disconnect wrote the account:\n got %+v\nwant %+v", now, before)
	}
	b := &hero{client: dial(t, st.url)}
	b.send("resume", protocol.Resume{Token: a.token})
	b.want("auth_ok", nil)
	b.send("enter", protocol.Enter{CharacterID: a.id})
	b.want("world_enter", &b.enter)
	if got := mapID(b.enter); got != st.arena {
		t.Fatalf("came back to %s instead of the match", got)
	}
	if me := b.self(); me.ID != a.id || me.X < at.X+1 || me.X > at.X+3 {
		t.Fatalf("came back as %+v, not the body that was left at %.2f", me, at.X+2)
	}
	if err := st.matches.Finish(id, []database.Result{withMatch(id, prize(t, a, 20, 0))}); err != nil {
		t.Fatal(err)
	}
	b.want("auth_ok", nil)
	untouched(t, before, stored(t, st, a), 20, 0)
}

// A disconnect with no return: the body stands in the arena, the match still ends, and the
// result is paid to the account the drop wrote.
func TestAPlayerWhoNeverComesBackIsStillPaid(t *testing.T) {
	st := startServer(t, nil)
	a := join(t, st.url, "mage")
	id := dropped(t, st, a)
	before := stored(t, st, a)
	a.c.CloseNow()
	time.Sleep(300 * time.Millisecond)
	if err := st.matches.Finish(id, []database.Result{withMatch(id, prize(t, a, 15, 0))}); err != nil {
		t.Fatal(err)
	}
	untouched(t, before, stored(t, st, a), 15, 0)
}

// A restart in the middle: the sessions die and the zones stop with nothing settled, and
// the account is exactly what the drop wrote.
func TestARestartInTheMiddleLeavesTheAccountAtTheDrop(t *testing.T) {
	st := startServer(t, nil)
	a := join(t, st.url, "assassin")
	dropped(t, st, a)
	before := stored(t, st, a)
	st.halt() // the process goes away: no result, no save, no goodbye
	if now := stored(t, st, a); !reflect.DeepEqual(now, before) {
		t.Fatalf("the restart changed the account:\n got %+v\nwant %+v", now, before)
	}
}

// The same result twice: the second one is refused by the row that is already stored, so
// the prize is paid once.
func TestAResultIsPaidOnce(t *testing.T) {
	st := startServer(t, nil)
	a := join(t, st.url, "warrior")
	id := dropped(t, st, a)
	before := stored(t, st, a)
	r := withMatch(id, prize(t, a, 40, 200)) // enough to gain a level
	if err := st.matches.Finish(id, []database.Result{r}); err != nil {
		t.Fatal(err)
	}
	paid := stored(t, st, a)
	if paid.Gold != before.Gold+40 || paid.Level <= before.Level {
		t.Fatalf("the prize did not arrive: %+v, was %+v", paid, before)
	}
	again, err := st.db.Settle(context.Background(), r, st.cfg.Combat, time.Now())
	if err != nil {
		t.Fatal(err)
	}
	if again {
		t.Fatal("the same result paid twice")
	}
	if now := stored(t, st, a); !reflect.DeepEqual(now, paid) {
		t.Fatalf("the repeated result changed the account:\n got %+v\nwant %+v", now, paid)
	}
	// and a match that is finished cannot be finished again
	if err := st.matches.Finish(id, []database.Result{r}); err == nil {
		t.Fatal("a finished match finished twice")
	}
	if now := stored(t, st, a); !reflect.DeepEqual(now, paid) {
		t.Fatalf("the second finish changed the account:\n got %+v\nwant %+v", now, paid)
	}
}

// A body in a match belongs to its account: entering it from another account is refused,
// the same way entering any other character that is not yours is.
func TestAMatchBodyCannotBeEnteredFromAnotherAccount(t *testing.T) {
	st := startServer(t, nil)
	a := join(t, st.url, "warrior")
	dropped(t, st, a)
	k := dial(t, st.url)
	k.send("register", protocol.Credentials{Username: unique("u"), Password: "password-1"})
	k.want("auth_ok", nil)
	k.send("enter", protocol.Enter{CharacterID: a.id})
	k.wantError("not_found")
}

// A drop whose save does not land leaves the player in the city: the character in memory
// may never be newer than the row it would be restored from.
func TestADropIsRefusedWhenTheSaveDoesNotLand(t *testing.T) {
	st := startServer(t, nil)
	a := join(t, st.url, "monkey_king")
	ctx := context.Background()
	acc, err := st.db.AccountByName(ctx, a.user)
	if err != nil {
		t.Fatal(err)
	}
	c, err := st.db.Character(ctx, acc.ID, a.id)
	if err != nil {
		t.Fatal(err)
	}
	// a save stamped in the future: every save of this character is refused until it passes
	if wrote, err := st.db.SaveCharacter(ctx, c, time.Now().Add(time.Hour)); err != nil || !wrote {
		t.Fatalf("could not set the guard up: %v %v", wrote, err)
	}
	id, err := st.matches.Start("solo", 1, 0)
	if err != nil {
		t.Fatal(err)
	}
	if st.srv.Drop(id, a.id) {
		t.Fatal("the drop went through without a save")
	}
	var said protocol.Chat
	a.want("chat", &said)
	if said.Text == "" {
		t.Fatal("the player was not told why")
	}
	if st.matches.InMatch(a.id) || !online(st, a.id) {
		t.Fatal("the player was moved anyway")
	}
}
