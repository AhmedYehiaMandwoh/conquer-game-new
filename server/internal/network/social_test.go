package network

import (
	"strings"
	"testing"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
)

func (k *client) heard(text string) protocol.Chat {
	k.t.Helper()
	for {
		var c protocol.Chat
		k.want("chat", &c)
		if strings.Contains(c.Text, text) {
			return c
		}
	}
}

func TestChat(t *testing.T) {
	url, _ := start(t, nil)
	a, b := join(t, url, "warrior"), join(t, url, "mage")
	a.send("chat", protocol.ChatRequest{Channel: "world", Text: "  hello\n\x00 there "})
	if c := b.heard("hello"); c.Text != "hello there" || c.From != a.self().Name || c.Channel != "world" {
		t.Fatalf("got %+v", c)
	}
	a.send("chat", protocol.ChatRequest{Channel: "guild", Text: "secret"})
	a.heard("not in a guild")
	a.send("chat", protocol.ChatRequest{Channel: "world", Text: strings.Repeat("ü", 900)})
	if c := b.heard("ü"); len([]rune(c.Text)) != chatLength {
		t.Fatalf("%d characters", len([]rune(c.Text)))
	}
	for range chatBurst {
		a.send("chat", protocol.ChatRequest{Channel: "world", Text: "spam"})
	}
	a.heard("too fast")
}

func TestGuild(t *testing.T) {
	url, _ := start(t, func(c *config.Game) { c.Combat.GuildCost, c.Combat.GuildLevel = 60, 1 })
	a, b, c := join(t, url, "warrior"), join(t, url, "mage"), join(t, url, "archer")
	name := unique("Order")
	var g protocol.Guild
	a.send("guild", protocol.GuildRequest{Action: "create", Name: "x!"})
	a.heard("3 to 20")
	a.send("guild", protocol.GuildRequest{Action: "create", Name: name})
	a.want("guild_info", &g)
	if g.Name != name || !g.Leader || len(g.Members) != 1 {
		t.Fatalf("founding: %+v", g)
	}
	c.send("guild", protocol.GuildRequest{Action: "create", Name: strings.ToUpper(name)})
	c.heard("taken")
	c.send("guild", protocol.GuildRequest{Action: "create", Name: unique("Paid")}) // the fee came back
	c.want("guild_info", &g)
	c.send("guild", protocol.GuildRequest{Action: "leave"})
	c.want("guild_info", &g)
	if g.Name != "" {
		t.Fatalf("still a member: %+v", g)
	}
	c.send("guild", protocol.GuildRequest{Action: "create", Name: unique("Poor")})
	c.heard("enough gold")

	b.send("guild", protocol.GuildRequest{Action: "accept"}) // nobody asked
	b.heard("expired")
	a.send("guild", protocol.GuildRequest{Action: "invite", Name: b.self().Name})
	b.want("guild_invite", nil)
	b.send("guild", protocol.GuildRequest{Action: "accept"})
	b.want("guild_info", &g)
	if g.Name != name || g.Leader || len(g.Members) != 2 || !g.Members[1].Online {
		t.Fatalf("joining: %+v", g)
	}
	b.send("guild", protocol.GuildRequest{Action: "kick", Name: a.self().Name})
	b.heard("Only the guild leader")
	b.send("chat", protocol.ChatRequest{Channel: "guild", Text: "for the order"})
	a.heard("for the order")
	c.send("chat", protocol.ChatRequest{Channel: "world", Text: "marker"})
	if l := c.heard("r"); strings.Contains(l.Text, "for the order") {
		t.Fatal("guild chat leaked")
	}
	// membership survives a new login, and a leaving leader hands over
	a.send("leave_world", nil)
	a.want("auth_ok", nil)
	a.send("enter", protocol.Enter{CharacterID: a.id})
	a.want("world_enter", &a.enter)
	if a.self().Guild != name {
		t.Fatal("guild lost after re-entering")
	}
	a.send("guild", protocol.GuildRequest{Action: "leave"})
	for g.Name != name || !g.Leader {
		b.want("guild_info", &g)
	}
	if len(g.Members) != 1 {
		t.Fatalf("after the leader left: %+v", g)
	}
}

func TestBelongingsSurviveRelogin(t *testing.T) {
	url, _ := start(t, nil)
	a := join(t, url, "warrior")
	type bag struct {
		Gold  int
		Slots []struct {
			Item string
			N    int
		}
		Gear map[string]string
	}
	a.send("unequip", protocol.UnequipRequest{Gear: "weapon"})
	var b bag
	a.want("bag", &b)
	a.send("leave_world", nil)
	a.want("auth_ok", nil)
	a.send("enter", protocol.Enter{CharacterID: a.id})
	var e struct{ Bag bag }
	a.want("world_enter", &e)
	if e.Bag.Gold != 100 || e.Bag.Slots[0].N != 5 || e.Bag.Slots[2].Item != "glaive_1" || len(e.Bag.Gear) != 0 {
		t.Fatalf("belongings changed: %+v", e.Bag)
	}
}
