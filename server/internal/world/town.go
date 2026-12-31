package world

import (
	"fmt"
	"math"
	"math/rand/v2"
	"slices"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
)

const (
	talkReach   = 2.6
	shopReach   = 4.6 // over the counter
	strollSpeed = 1.6
)

// npc is a peaceful inhabitant.
type npc struct {
	unit
	def  config.NPC
	next time.Time
}

// errand is something a player walks to before it happens.
type errand struct {
	kind string // npc or drop
	id   int64
	at   time.Time
}

func (z *Zone) settleTown() error {
	for _, d := range z.game.Content.NPCs[z.Map.ID] {
		if !z.Map.Landable(Vec{d.X, d.Y}) {
			return fmt.Errorf("map %s: %s stands on blocked ground", z.Map.ID, d.ID)
		}
		z.lastID--
		z.npcs[z.lastID] = &npc{def: d, unit: unit{Info: protocol.Character{ID: z.lastID, Name: d.Name}, Pos: Vec{d.X, d.Y}, Speed: strollSpeed, HP: 1, MaxHP: 1}}
	}
	return nil
}

func (n *npc) entity() protocol.Entity {
	e := n.unit.entity()
	e.NPC = &protocol.NPC{Key: n.def.ID, Title: n.def.Title, Role: n.def.Role, Model: n.def.Model, Face: n.def.Face}
	return e
}

func (z *Zone) stroll(n *npc, now time.Time) {
	if n.def.Wander <= 0 || now.Before(n.next) {
		return
	}
	n.next = now.Add(time.Duration((5 + rand.Float64()*12) * float64(time.Second)))
	if p := around(Vec{n.def.X, n.def.Y}, n.def.Wander); z.Map.Landable(p) && z.Map.clear(n.Pos, p) {
		z.walk(&n.unit, p)
	}
}

// Talk walks to a townsperson and starts a conversation.
func (z *Zone) Talk(id, npcID int64) {
	z.act(id, func(p *Player) {
		if z.npcs[npcID] != nil && p.air == 0 {
			p.target, p.queued, p.errand = 0, "", errand{kind: "npc", id: npcID}
		}
	})
}

// run moves an errand forward and finishes it on arrival.
func (z *Zone) run(p *Player, now time.Time) {
	e := &p.errand
	if e.id == 0 || !p.alive() || p.air > 0 {
		return
	}
	var at Vec
	reach, talk := pickupReach, e.kind == "npc"
	n, d := z.npcs[e.id], z.drops[e.id]
	switch {
	case e.kind == "npc" && n != nil:
		at, reach = n.Pos, talkReach
		if n.def.Role == "shop" {
			reach = shopReach
		}
	case e.kind == "drop" && d != nil:
		at = Vec{d.X, d.Y}
	default: // someone else was faster
		*e = errand{}
		z.halt(&p.unit)
		return
	}
	if p.Pos.dist(at) <= reach {
		*e = errand{}
		z.halt(&p.unit)
		if talk {
			z.greet(p, n, now)
		} else {
			z.collect(p, d, now)
		}
		return
	}
	if now.Before(e.at) {
		return
	}
	e.at = now.Add(repath)
	z.walk(&p.unit, at)
	if len(p.path) == 0 { // no way there
		*e = errand{}
	}
}

func (z *Zone) greet(p *Player, n *npc, now time.Time) {
	z.halt(&n.unit)
	n.next = now.Add(12 * time.Second) // stays to listen
	p.Out.Send("dialog", protocol.Dialog{ID: n.Info.ID, Lines: n.def.Lines, Shop: n.def.Shop})
}

func (z *Zone) quest(id string) (int, *config.Quest) {
	for i := range z.game.Content.Quests {
		if q := &z.game.Content.Quests[i]; q.ID == id {
			return i, q
		}
	}
	return -1, nil
}

// giver reports whether a quest giver is close enough to talk to.
func (z *Zone) giver(p *Player) bool {
	for _, n := range z.npcs {
		if n.def.Role == "quest" && n.Pos.dist(p.Pos) <= tradeReach {
			return true
		}
	}
	p.notice("Speak to the quest giver first.")
	return false
}

func (z *Zone) AcceptQuest(id int64, quest string) {
	z.act(id, func(p *Player) {
		i, q := z.quest(quest)
		if q == nil || !z.giver(p) || slices.Contains(p.Own.Done, q.ID) {
			return
		}
		if _, has := p.Own.Active[q.ID]; has {
			return
		}
		if p.Info.Level < q.Level || (i > 0 && !slices.Contains(p.Own.Done, z.game.Content.Quests[i-1].ID)) {
			p.notice("You are not ready for that yet.")
			return
		}
		p.Own.Active[q.ID] = 0
		p.Out.Send("quests", p.Own.quests())
	})
}

// count credits a kill to every quest that asks for it.
func (z *Zone) count(p *Player, monster string) {
	changed := false
	for id, n := range p.Own.Active {
		if _, q := z.quest(id); q != nil && q.Monster == monster && n < q.Count {
			p.Own.Active[id], changed = n+1, true
		}
	}
	if changed {
		p.Out.Send("quests", p.Own.quests())
	}
}

func (z *Zone) FinishQuest(id int64, quest string) {
	z.act(id, func(p *Player) {
		_, q := z.quest(quest)
		if q == nil || !z.giver(p) {
			return
		}
		if n, has := p.Own.Active[q.ID]; !has || n < q.Count {
			return
		}
		before := p.Own.Bag
		for _, item := range q.Items {
			if !p.Own.add(&z.game.Content, item, 1) {
				p.Own.Bag = before
				p.notice("Make room in your bag for the reward.")
				return
			}
		}
		delete(p.Own.Active, q.ID)
		p.Own.Done = append(p.Own.Done, q.ID)
		p.Own.Gold += q.Gold
		up := p.gain(q.XP, z.game)
		p.Out.Send("quests", p.Own.quests())
		p.Out.Send("quest_done", protocol.QuestRequest{ID: q.ID})
		p.sendBag()
		p.Out.Send("xp", map[string]int{"amount": q.XP})
		p.Out.Send("stats", p.stats(&z.game.Combat))
		if up {
			z.broadcast(0, "level_up", p.health())
		}
	})
}

// Jump leaps towards a point: at most the configured distance, never onto
// blocked or cut-off ground. A new jump has to wait for the landing.
func (z *Zone) Jump(id int64, to Vec) {
	if math.IsNaN(to.X) || math.IsNaN(to.Y) || math.IsInf(to.X, 0) || math.IsInf(to.Y, 0) {
		return
	}
	z.act(id, func(p *Player) {
		c, now := &z.game.Combat, time.Now()
		if p.air > 0 || now.Before(p.jumpAt) {
			return
		}
		d := p.Pos.dist(to)
		if d < .3 {
			return
		}
		k := min(1, c.JumpRange/d)
		land := Vec{}
		for ok := false; !ok; k -= .3 / d { // the farthest good spot on the line
			if k*d < .3 {
				return
			}
			land = Vec{p.Pos.X + (to.X-p.Pos.X)*k, p.Pos.Y + (to.Y-p.Pos.Y)*k}
			ok = z.Map.Landable(land)
		}
		p.target, p.queued, p.errand, p.then = 0, "", errand{}, nil
		p.air, p.path = c.JumpSpeed, []Vec{land}
		z.broadcast(0, "jump", protocol.Jump{ID: id, From: protocol.Point{p.Pos.X, p.Pos.Y}, To: protocol.Point{land.X, land.Y}, MS: int(p.Pos.dist(land) / c.JumpSpeed * 1000)})
	})
}

func (z *Zone) land(p *Player, now time.Time) {
	if p.air == 0 || len(p.path) > 0 {
		return
	}
	p.air, p.jumpAt = 0, now.Add(time.Duration(z.game.Combat.JumpCooldown*float64(time.Second)))
	if p.then != nil {
		to := *p.then
		p.then = nil
		z.walk(&p.unit, to)
	}
}

// Guild is the membership shown above a player's head.
type Guild struct {
	ID   int64
	Name string
}

func (z *Zone) SetGuild(id int64, g Guild) {
	z.do(func() {
		if p := z.players[id]; p != nil {
			p.Guild = g
			z.look(p)
		}
	})
}

// Say delivers a line to the whole zone, or to one guild if it is not 0.
func (z *Zone) Say(guild int64, line protocol.Chat) {
	z.do(func() {
		for _, p := range z.players {
			if guild == 0 || p.Guild.ID == guild {
				p.Out.Send("chat", line)
			}
		}
	})
}

// Member reports the guild and level of a connected player.
func (z *Zone) Member(id int64) (g Guild, level int) {
	z.do(func() {
		if p := z.players[id]; p != nil {
			g, level = p.Guild, p.Info.Level
		}
	})
	return
}
