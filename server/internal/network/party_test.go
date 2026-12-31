package network

import (
	"strings"
	"testing"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
)

// party reads the next party message, skipping anything else.
func (k *client) party() protocol.Party {
	k.t.Helper()
	var p protocol.Party
	k.want("party", &p)
	return p
}

// until reads party messages until one satisfies want, so a test can wait for
// a view that a slower message overtook.
func (k *client) until(want func(protocol.Party) bool) protocol.Party {
	k.t.Helper()
	for {
		if p := k.party(); want(p) {
			return p
		}
	}
}

func (k *client) partyAction(action, name string) {
	k.t.Helper()
	k.send("party", protocol.PartyRequest{Action: action, Name: name})
}

// invited reads the next invitation.
func (k *client) invited() protocol.PartyInvite {
	k.t.Helper()
	var i protocol.PartyInvite
	k.want("party_invite", &i)
	return i
}

func members(p protocol.Party) []string {
	var names []string
	for _, m := range p.Members {
		names = append(names, m.Name)
	}
	return names
}

func TestPartyInviteAcceptAndChat(t *testing.T) {
	url, _ := start(t, nil)
	a, b, c := join(t, url, "warrior"), join(t, url, "mage"), join(t, url, "archer")

	b.partyAction("info", "")
	if p := b.party(); p.ID != "" || len(p.Members) != 0 || p.Max != 5 {
		t.Fatalf("a player in no party: %+v", p)
	}
	a.partyAction("create", "")
	p := a.party()
	if p.ID == "" || !p.Leader || len(p.Members) != 1 || p.Members[0].Name != a.self().Name || p.Max != 5 {
		t.Fatalf("creating: %+v", p)
	}
	a.partyAction("invite", b.self().Name)
	a.heard("Invitation sent")
	if inv := b.invited(); inv.Party != p.ID || inv.From != a.self().Name {
		t.Fatalf("invitation: %+v", inv)
	}
	b.partyAction("accept", "")
	joined := b.party()
	if joined.ID != p.ID || joined.Leader || len(joined.Members) != 2 {
		t.Fatalf("joining: %+v", joined)
	}
	if got := members(joined); got[0] != a.self().Name || got[1] != b.self().Name {
		t.Fatalf("order: %v", got)
	}
	a.heard(b.self().Name + " joined the party.")
	if seen := a.until(func(x protocol.Party) bool { return len(x.Members) == 2 }); !seen.Leader || seen.Members[1].Leader {
		t.Fatalf("the leader's view: %+v", seen)
	}

	// party talk reaches the members and nobody else
	a.send("chat", protocol.ChatRequest{Channel: "party", Text: "behind the wall"})
	if line := b.heard("behind the wall"); line.Channel != "party" || line.From != a.self().Name {
		t.Fatalf("party chat: %+v", line)
	}
	c.send("chat", protocol.ChatRequest{Channel: "world", Text: "marker"})
	if line := c.heard("marker"); strings.Contains(line.Text, "behind the wall") {
		t.Fatal("party chat leaked to the world")
	}
	c.send("chat", protocol.ChatRequest{Channel: "party", Text: "hello?"})
	c.heard("not in a party")

	// a member may ask for the party at any time
	b.partyAction("info", "")
	if again := b.party(); len(again.Members) != 2 {
		t.Fatalf("info: %+v", again)
	}
}

func TestPartyRefusals(t *testing.T) {
	url, _ := start(t, nil)
	a, b := join(t, url, "warrior"), join(t, url, "mage")
	away := join(t, url, "archer") // a character that then leaves the world
	away.send("leave_world", nil)
	away.want("auth_ok", nil)

	a.partyAction("invite", b.self().Name)
	a.heard("You are not in a party")
	a.partyAction("create", "")
	a.party()
	a.partyAction("invite", "NobodyAtAll")
	a.heard("There is no such player")
	a.partyAction("invite", a.self().Name)
	a.heard("There is no such player")
	a.partyAction("invite", away.self().Name)
	a.heard("is not online")

	b.partyAction("accept", "") // nobody asked
	b.heard("expired")

	a.partyAction("invite", b.self().Name)
	b.invited()
	b.partyAction("decline", "")
	a.heard("declined your invitation")
	b.partyAction("accept", "") // the invitation is spent
	b.heard("expired")

	a.partyAction("invite", b.self().Name)
	b.invited()
	b.partyAction("accept", "")
	b.party()

	a.partyAction("invite", b.self().Name) // now a member
	a.heard("already in a party")
	b.partyAction("create", "")
	b.heard("You are already in a party")
	b.partyAction("invite", away.self().Name)
	b.heard("Only the party leader can invite")
	b.partyAction("kick", a.self().Name)
	b.heard("Only the party leader can do that")
	b.partyAction("promote", a.self().Name)
	b.heard("Only the party leader can do that")
	a.partyAction("kick", away.self().Name)
	a.heard("is not in your party")
	a.partyAction("promote", away.self().Name)
	a.heard("is not in your party")

	// the party fills up at the configured size
	for range 3 {
		other := join(t, url, "assassin")
		a.partyAction("invite", other.self().Name)
		other.invited()
		other.partyAction("accept", "")
		other.party()
	}
	if p := a.until(func(x protocol.Party) bool { return len(x.Members) == 5 }); len(p.Members) != 5 {
		t.Fatalf("party of five: %+v", p)
	}
	sixth := join(t, url, "mage")
	a.partyAction("invite", sixth.self().Name)
	a.heard("Your party is full")

	b.partyAction("leave", "")
	a.heard(b.self().Name + " left the party")
	b.partyAction("leave", "")
	b.heard("You are not in a party")
}

func TestPartyInviteExpires(t *testing.T) {
	url, _ := start(t, func(c *config.Game) { c.Party.InviteWait = config.Duration(150 * time.Millisecond) })
	a, b := join(t, url, "warrior"), join(t, url, "mage")
	a.partyAction("create", "")
	a.party()
	a.partyAction("invite", b.self().Name)
	b.invited()
	time.Sleep(400 * time.Millisecond) // the invitation is gone before the answer comes
	b.partyAction("accept", "")
	b.heard("expired")
}

func TestPartyLeaderHandsOver(t *testing.T) {
	url, _ := start(t, nil)
	a, b, c := join(t, url, "warrior"), join(t, url, "mage"), join(t, url, "archer")
	a.partyAction("create", "")
	a.party()
	for _, k := range []*hero{b, c} {
		a.partyAction("invite", k.self().Name)
		k.invited()
		k.partyAction("accept", "")
		k.party()
	}
	if p := a.until(func(x protocol.Party) bool { return len(x.Members) == 3 }); len(p.Members) != 3 {
		t.Fatalf("party of three: %+v", p)
	}
	// the leader hands the lead on when he goes
	a.partyAction("leave", "")
	if p := a.party(); p.ID != "" || len(p.Members) != 0 {
		t.Fatalf("a player who left: %+v", p)
	}
	b.heard(a.self().Name + " left the party")
	b.heard("is now the leader")
	if p := b.until(func(x protocol.Party) bool { return x.Leader }); p.Members[0].Name != b.self().Name || !p.Members[0].Leader {
		t.Fatalf("the new leader: %+v", p)
	}
	if p := c.until(func(x protocol.Party) bool { return len(x.Members) == 2 }); p.Leader {
		t.Fatalf("a member's view: %+v", p)
	}
	// the lead can also be handed over on purpose
	b.partyAction("promote", c.self().Name)
	c.heard(c.self().Name + " is now the leader")
	if p := c.until(func(x protocol.Party) bool { return x.Leader }); !p.Members[0].Leader || p.Members[0].Name != c.self().Name {
		t.Fatalf("promotion: %+v", p)
	}
	// the kick takes the member out of the party the leader sees, not only out of
	// the kicked player's own view
	c.partyAction("kick", b.self().Name)
	b.heard("You were removed from the party")
	if p := c.until(func(x protocol.Party) bool { return len(x.Members) == 1 }); len(p.Members) != 1 || p.Members[0].Name != c.self().Name {
		t.Fatalf("the kicked member is still listed: %+v", p)
	}
	c.partyAction("leave", "")
	c.heard("disbanded")
	// views of the party were in flight all through this, so wait for the one that
	// says b is in none rather than counting messages
	b.partyAction("info", "")
	if p := b.until(func(x protocol.Party) bool { return x.ID == "" }); len(p.Members) != 0 {
		t.Fatalf("a removed member is still in a party: %+v", p)
	}
}

// TestPartyAcrossMapsAndTrial follows a party into the trial and back.
func TestPartyAcrossMapsAndTrial(t *testing.T) {
	url, db := start(t, nil)
	a := beside(t, url, db, join(t, url, "warrior"))
	b := beside(t, url, db, join(t, url, "mage"))
	a.partyAction("create", "")
	a.party()
	a.partyAction("invite", b.self().Name)
	b.invited()
	b.partyAction("accept", "")
	b.party()

	b.send("trial", protocol.TrialRequest{Action: "create"})
	b.heard("Your party is your group")
	b.send("trial", protocol.TrialRequest{Action: "start"})
	b.heard("Only the party leader can start the trial")
	b.send("trial", protocol.TrialRequest{Action: "solo"})
	b.heard("Leave your party to fight alone")

	// the party is one group on the board the keeper shows
	a.send("trial", protocol.TrialRequest{Action: "board"})
	var board protocol.TrialBoard
	a.want("trial_board", &board)
	if board.Mine == "" || len(board.Groups) == 0 || board.Groups[0].ID != board.Mine || len(board.Groups[0].Members) != 2 {
		t.Fatalf("board in a party: %+v", board)
	}
	a.send("trial", protocol.TrialRequest{Action: "start"})
	for _, h := range []*hero{a, b} {
		h.enter = protocol.WorldEnter{}
		h.want("world_enter", &h.enter)
		if mapID(h.enter) != "trial_court" {
			t.Fatalf("sent to %s", mapID(h.enter))
		}
	}
	b.partyAction("info", "")
	if p := b.party(); len(p.Members) != 2 {
		t.Fatalf("party lost in the arena: %+v", p)
	}
	// party talk crosses from the arena to the city
	a.send("chat", protocol.ChatRequest{Channel: "party", Text: "with you"})
	if line := b.heard("with you"); line.Channel != "party" {
		t.Fatalf("party chat in the arena: %+v", line)
	}
	// leaving the trial keeps the party
	b.send("trial", protocol.TrialRequest{Action: "home"})
	b.enter = protocol.WorldEnter{}
	b.want("world_enter", &b.enter)
	if mapID(b.enter) != "twin_city" {
		t.Fatalf("home is %s", mapID(b.enter))
	}
	b.partyAction("info", "")
	if p := b.party(); len(p.Members) != 2 {
		t.Fatalf("party lost leaving the trial: %+v", p)
	}
}

// TestPartyMemberLeavesMidTrial covers the member who disappears from an
// instance: the party closes up and the others keep playing.
func TestPartyMemberLeavesMidTrial(t *testing.T) {
	url, db := start(t, nil)
	a := beside(t, url, db, join(t, url, "warrior"))
	b := beside(t, url, db, join(t, url, "mage"))
	c := beside(t, url, db, join(t, url, "archer"))
	a.partyAction("create", "")
	a.party()
	for _, k := range []*hero{b, c} {
		a.partyAction("invite", k.self().Name)
		k.invited()
		k.partyAction("accept", "")
		k.party()
	}
	a.until(func(x protocol.Party) bool { return len(x.Members) == 3 })
	a.send("trial", protocol.TrialRequest{Action: "start"})
	for _, h := range []*hero{a, b, c} {
		h.enter = protocol.WorldEnter{}
		h.want("world_enter", &h.enter)
	}
	// the middle one loses the connection
	b.c.CloseNow()
	a.heard(b.self().Name + " left the party")
	if p := a.until(func(x protocol.Party) bool { return len(x.Members) == 2 }); len(p.Members) != 2 {
		t.Fatalf("after a member dropped: %+v", p)
	}
	if p := c.until(func(x protocol.Party) bool { return len(x.Members) == 2 }); len(p.Members) != 2 {
		t.Fatalf("the other member's view: %+v", p)
	}
	// the instance carries on for the two who stayed
	a.send("chat", protocol.ChatRequest{Channel: "party", Text: "still here"})
	if line := c.heard("still here"); line.Text != "still here" {
		t.Fatalf("party chat after a drop: %+v", line)
	}
	var run protocol.Trial
	for run.Run == "" {
		a.want("trial", &run)
	}
	a.send("trial", protocol.TrialRequest{Action: "home"})
	a.enter = protocol.WorldEnter{}
	a.want("world_enter", &a.enter)
	if mapID(a.enter) != "twin_city" {
		t.Fatalf("the trial did not let the survivors go home: %s", mapID(a.enter))
	}
}
