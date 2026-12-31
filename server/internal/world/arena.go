package world

import (
	"math"
	"slices"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
)

// Arena is a private copy of a map whose course is directed from outside this package.
// Except for Zone, its methods may only be called by the director, which runs on the zone's goroutine.
type Arena struct{ z *Zone }

// Fighter is a player as the director sees one.
type Fighter struct {
	ID          int64
	Name, Class string
	Level       int
	Pos         Vec
	Alive       bool
	Flying      bool
}

// Foe is a monster as the director sees one.
type Foe struct {
	Pos    Vec
	Target int64
	HP     int
	MaxHP  int
}

// Prize is handed out all at once.
type Prize struct {
	Gold, XP int
	Items    []config.Count
}

// Home is where a visitor of an arena belongs. Whatever happens, that is the place that gets saved.
type Home struct {
	Map string
	Pos Vec
}

// NewArena builds a zone without residents. direct is called after every step.
func NewArena(m *Map, game *config.Game, onSave func([]Snapshot), direct func(a *Arena, now time.Time)) *Arena {
	a := &Arena{newZone(m, game, onSave)}
	a.z.direct = func(now time.Time) { direct(a, now) }
	return a
}

func (a *Arena) Zone() *Zone { return a.z }

func (a *Arena) Fighters() (out []Fighter) {
	for id, p := range a.z.players {
		out = append(out, Fighter{id, p.Info.Name, p.Info.Class, p.Info.Level, p.Pos, p.alive(), p.air > 0})
	}
	slices.SortFunc(out, func(a, b Fighter) int { return int(a.ID - b.ID) })
	return
}

// Foe reports a living monster.
func (a *Arena) Foe(id int64) (f Foe, ok bool) {
	m := a.z.monsters[id]
	if m == nil || !m.alive() {
		return f, false
	}
	return Foe{m.Pos, m.target, m.HP, m.MaxHP}, true
}

// Summon adds a monster that dies for good and leaves nothing behind. look names its pictures.
func (a *Arena) Summon(look string, k config.Monster, at Vec) int64 {
	z := a.z
	z.lastID--
	m := &monster{kind: k, brief: true, area: Spawn{X: at.X, Y: at.Y}, unit: unit{Monster: look,
		Info: protocol.Character{ID: z.lastID, Name: k.Name, Level: k.Level}, Speed: k.MoveSpeed,
		MaxHP: k.HP, attack: k.Attack, defense: k.Defense, reach: k.Range, interval: time.Duration(k.AttackMS) * time.Millisecond}}
	z.place(m)
	z.monsters[z.lastID] = m
	z.broadcast(0, "spawn", m.entity())
	return z.lastID
}

// Hold keeps a monster from walking and striking for a while.
func (a *Arena) Hold(id int64, until time.Time) {
	if m := a.z.monsters[id]; m != nil && m.alive() {
		a.z.halt(&m.unit)
		m.still = until
	}
}

// Rush sends a monster straight to a point. It does nothing else on the way.
func (a *Arena) Rush(id int64, to Vec, speed float64, now time.Time) {
	if m := a.z.monsters[id]; m != nil && m.alive() {
		m.Speed, m.path = speed, []Vec{to}
		m.still = now.Add(time.Duration((m.Pos.dist(to)/speed + .3) * float64(time.Second)))
		a.z.stride(&m.unit)
	}
}

// Reach shortens a straight line from one point towards another to the part a body can walk.
func (a *Arena) Reach(from, to Vec) Vec {
	d := from.dist(to)
	for s := .2; s <= d; s += .2 {
		p := Vec{from.X + (to.X-from.X)*s/d, from.Y + (to.Y-from.Y)*s/d}
		if !a.z.Map.clear(from, p) {
			s = max(0, s-.2)
			return Vec{from.X + (to.X-from.X)*s/d, from.Y + (to.Y-from.Y)*s/d}
		}
	}
	return to
}

// Open reports whether a body fits at a point.
func (a *Arena) Open(p Vec) bool { return a.z.Map.roomy(p) }

// Blow strikes every player on the ground that the shape covers. Those in the air are out of its reach.
func (a *Arena) Blow(by int64, power float64, covers func(Vec) bool, now time.Time, tell func([]protocol.Hit)) {
	z, m := a.z, a.z.monsters[by]
	if m == nil || !m.alive() {
		return
	}
	hits, hurt := []protocol.Hit{}, []*unit{}
	for _, p := range z.players {
		if p.alive() && p.air == 0 && covers(p.Pos) {
			hits, hurt = append(hits, z.harm(&m.unit, &p.unit, power, now)), append(hurt, &p.unit)
		}
	}
	tell(hits)
	for _, v := range hurt {
		z.settle(&m.unit, v, now)
	}
}

// Raise puts a fallen player back on their feet where they lie, with a part of their health.
func (a *Arena) Raise(id int64, part float64) {
	z, p := a.z, a.z.players[id]
	if p == nil || p.alive() {
		return
	}
	p.HP, p.MP = max(1, int(math.Ceil(float64(p.MaxHP)*part))), max(p.MP, int(float64(p.MaxMP)*part))
	z.broadcast(0, "spawn", p.entity())
	p.Out.Send("stats", p.stats(&z.game.Combat))
}

// Mend gives a standing player a part of their health back.
func (a *Arena) Mend(id int64, part float64) {
	z, p := a.z, a.z.players[id]
	if p == nil || !p.alive() || part <= 0 {
		return
	}
	p.HP = min(p.MaxHP, p.HP+int(float64(p.MaxHP)*part))
	z.broadcast(0, "health", p.health())
	p.Out.Send("stats", p.stats(&z.game.Combat))
}

func (a *Arena) Tell(kind string, payload any) { a.z.broadcast(0, kind, payload) }

func (a *Arena) TellOne(id int64, kind string, payload any) {
	if p := a.z.players[id]; p != nil {
		p.Out.Send(kind, payload)
	}
}

// Award pays a prize and stores the character at once. What does not fit the bag is kept for later.
func (a *Arena) Award(id int64, prize Prize) {
	z, p := a.z, a.z.players[id]
	if p == nil {
		return
	}
	p.Own.Gold += prize.Gold
	for _, i := range prize.Items {
		if !p.Own.add(&z.game.Content, i.Item, i.N) {
			p.Own.owe(i.Item, i.N)
			p.notice("Your bag is full. Your reward is kept for you until there is room.")
		}
	}
	up := p.gain(prize.XP, z.game)
	p.sendBag()
	p.Out.Send("stats", p.stats(&z.game.Combat))
	if up {
		z.broadcast(0, "level_up", p.health())
	}
	go z.onSave([]Snapshot{z.snapshot(p)})
}

// Take lifts a player out of a zone without ending their visit to the world. Join them to another one.
func (z *Zone) Take(id int64) (p *Player) {
	z.do(func() {
		if p = z.players[id]; p == nil {
			return
		}
		delete(z.players, id)
		z.broadcast(id, "despawn", protocol.Despawn{ID: id})
		p.path, p.target, p.queued, p.errand, p.then, p.air, p.hurried = nil, 0, "", errand{}, nil, 0, false
	})
	return
}

// Visit prepares a taken player for their next zone, rested and at a given spot.
// home is nil in the open world.
func (p *Player) Visit(at Vec, home *Home) {
	p.Pos, p.home, p.HP, p.MP = at, home, -1, -1
}

// resume tells a client that just arrived what is still running.
func (p *Player) resume(now time.Time) {
	for skill, at := range p.ready {
		if left := at.Sub(now); left > 0 {
			p.Out.Send("cooldown", protocol.Cooldown{Skill: skill, MS: int(left / time.Millisecond)})
		}
	}
	if len(p.buffs) > 0 {
		p.sendBuffs(now)
	}
}

// Near reports whether a player stands close to a townsperson with that role.
func (z *Zone) Near(id int64, role string) (ok bool) {
	z.do(func() {
		if p := z.players[id]; p != nil && p.alive() {
			for _, n := range z.npcs {
				ok = ok || (n.def.Role == role && n.Pos.dist(p.Pos) <= tradeReach)
			}
		}
	})
	return
}

// Peek returns the present state of a player without touching it.
func (z *Zone) Peek(id int64) (s Snapshot) {
	z.do(func() {
		if p := z.players[id]; p != nil {
			s = z.snapshot(p)
		}
	})
	return
}
