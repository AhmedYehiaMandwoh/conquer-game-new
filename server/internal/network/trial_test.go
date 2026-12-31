package network

import (
	"context"
	"testing"
	"time"

	"twinrealms/server/internal/database"
	"twinrealms/server/internal/protocol"
)

// beside moves a stored character next to the keeper and enters the world again.
func beside(t *testing.T, url string, db *database.DB, h *hero) *hero {
	t.Helper()
	h.send("leave_world", nil)
	h.want("auth_ok", nil)
	ctx := context.Background()
	acc, err := db.AccountByName(ctx, h.user)
	if err != nil {
		t.Fatal(err)
	}
	c, err := db.Character(ctx, acc.ID, h.id)
	if err != nil {
		t.Fatal(err)
	}
	c.X, c.Y = 42, 32
	if _, err := db.SaveCharacter(ctx, c, time.Now()); err != nil {
		t.Fatal(err)
	}
	h.send("enter", protocol.Enter{CharacterID: h.id})
	h.enter = protocol.WorldEnter{}
	h.want("world_enter", &h.enter)
	return h
}

func mapID(w protocol.WorldEnter) string { return w.Map.(map[string]any)["id"].(string) }

func TestTrialOverTheWire(t *testing.T) {
	url, db := start(t, nil)
	a, b := beside(t, url, db, join(t, url, "warrior")), beside(t, url, db, join(t, url, "mage"))
	a.send("trial", protocol.TrialRequest{Action: "create"})
	var board protocol.TrialBoard
	a.want("trial_board", &board)
	b.send("trial", protocol.TrialRequest{Action: "join", ID: board.Mine})
	b.want("trial_board", &board)
	if len(board.Groups) != 1 || len(board.Groups[0].Members) != 2 {
		t.Fatalf("board %+v", board)
	}
	a.send("trial", protocol.TrialRequest{Action: "start"})
	var first, second protocol.Trial
	for _, h := range []*hero{a, b} {
		h.enter = protocol.WorldEnter{}
		h.want("world_enter", &h.enter)
		if mapID(h.enter) != "trial_court" {
			t.Fatalf("sent to %s", mapID(h.enter))
		}
	}
	for first.State != "wave1" {
		a.want("trial", &first)
	}
	for second.State != "wave1" {
		b.want("trial", &second)
	}
	if first.Run != second.Run || len(first.Party) != 2 || first.Total != second.Total || first.Total <= 6 {
		t.Fatalf("%+v\n%+v", first, second)
	}
	var foe protocol.Entity
	for foe.Monster == "" {
		a.want("spawn", &foe)
	}
	// words still travel between the instance and the city
	c := join(t, url, "archer")
	c.send("chat", protocol.ChatRequest{Channel: "world", Text: "good luck"})
	var line protocol.Chat
	for line.Text != "good luck" {
		b.want("chat", &line)
	}
	// a lost connection in the middle comes back to the city
	a.c.CloseNow()
	again := &hero{client: dial(t, url)}
	again.send("resume", protocol.Resume{Token: a.token})
	again.want("auth_ok", nil)
	again.send("enter", protocol.Enter{CharacterID: a.id})
	again.want("world_enter", &again.enter)
	if at := again.self(); mapID(again.enter) != "twin_city" || at.X < 38 || at.X > 46 {
		t.Fatalf("came back to %s at %.1f, %.1f", mapID(again.enter), at.X, at.Y)
	}
	b.send("trial", protocol.TrialRequest{Action: "home"})
	b.enter = protocol.WorldEnter{}
	b.want("world_enter", &b.enter)
	if mapID(b.enter) != "twin_city" {
		t.Fatalf("home is %s", mapID(b.enter))
	}
}
