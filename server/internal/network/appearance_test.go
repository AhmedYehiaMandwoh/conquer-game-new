package network

import (
	"context"
	"testing"
	"time"

	"twinrealms/server/internal/protocol"
)

// The male assassin left the game: a save that still points at it comes back as the
// woman, with the same class, level and gear, and the row is fixed on the way in.
func TestAMaleAssassinComesBackAsTheWoman(t *testing.T) {
	url, db := start(t, nil)
	h := join(t, url, "assassin")
	var ok protocol.AuthOK
	h.send("leave_world", nil)
	h.want("auth_ok", &ok)
	ctx := context.Background()
	acc, err := db.AccountByName(ctx, h.user)
	if err != nil {
		t.Fatal(err)
	}
	c, err := db.Character(ctx, acc.ID, h.id)
	if err != nil {
		t.Fatal(err)
	}
	c.Level = 7
	if _, err := db.SaveCharacter(ctx, c, time.Now()); err != nil {
		t.Fatal(err)
	}
	if err := db.SetAppearance(ctx, h.id, 0); err != nil { // an old save: the man
		t.Fatal(err)
	}
	h.enter = protocol.WorldEnter{}
	h.send("enter", protocol.Enter{CharacterID: h.id})
	h.want("world_enter", &h.enter)
	if me := h.self(); me.Appearance != 1 || me.Level != 7 || me.Class != "assassin" {
		t.Fatalf("came back as %+v", me)
	}
	if h.enter.Stats.Level != 7 || len(h.enter.Stats.Attributes.(map[string]any)) == 0 {
		t.Errorf("stats %+v", h.enter.Stats)
	}
	stored, err := db.Character(ctx, acc.ID, h.id)
	if err != nil || stored.Appearance != 1 {
		t.Fatalf("stored appearance %d (%v)", stored.Appearance, err)
	}
}
