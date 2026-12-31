package world

import (
	"math"
	"math/rand/v2"
	"time"

	"twinrealms/server/internal/protocol"
)

const (
	repath    = 350 * time.Millisecond // how often a chaser looks for a new route
	swingLead = 0.25                   // extra reach that keeps fights with moving targets fluid
)

func (z *Zone) populate() {
	for _, s := range z.Map.spawns {
		k := z.game.Monsters[s.Monster]
		for range s.Count {
			z.lastID--
			m := &monster{kind: k, area: s, unit: unit{Monster: s.Monster,
				Info: protocol.Character{ID: z.lastID, Name: k.Name, Level: k.Level}, Speed: k.MoveSpeed,
				MaxHP: k.HP, attack: k.Attack, defense: k.Defense, reach: k.Range, interval: time.Duration(k.AttackMS) * time.Millisecond}}
			z.place(m)
			z.monsters[m.Info.ID] = m
		}
	}
}

// place puts a fresh monster somewhere open in its area.
func (z *Zone) place(m *monster) {
	m.home = Vec{m.area.X, m.area.Y}
	for range 40 {
		if p := around(Vec{m.area.X, m.area.Y}, m.area.Radius); z.Map.Walkable(p.X, p.Y) {
			m.home = p
			break
		}
	}
	m.Pos, m.HP, m.path, m.target, m.going = m.home, m.MaxHP, nil, 0, false
	m.hurtBy = map[int64]int{}
	m.wander = time.Now().Add(time.Duration(rand.Float64()*8) * time.Second)
}

func around(c Vec, r float64) Vec {
	a, d := rand.Float64()*2*math.Pi, r*math.Sqrt(rand.Float64())
	return Vec{c.X + math.Cos(a)*d, c.Y + math.Sin(a)*d}
}

func (z *Zone) find(id int64) *unit {
	if p := z.players[id]; p != nil {
		return &p.unit
	}
	if m := z.monsters[id]; m != nil {
		return &m.unit
	}
	return nil
}

func (z *Zone) walk(u *unit, to Vec) {
	route := z.Map.FindPath(u.Pos, to)
	if route == nil && len(u.path) == 0 {
		return
	}
	u.path = route
	z.stride(u)
}

func (z *Zone) halt(u *unit) {
	if len(u.path) > 0 {
		u.path = nil
		z.stride(u)
	}
}

// fight chases the target and swings when it is in reach.
func (z *Zone) fight(u *unit, now time.Time) {
	if u.target == 0 || !u.alive() {
		return
	}
	v := z.find(u.target)
	if v == nil || !v.alive() {
		u.target = 0
		z.halt(u)
		return
	}
	reach, p := u.reach, z.players[u.Info.ID]
	if p != nil && p.queued != "" {
		reach = max(reach, z.game.Content.Skills[p.queued].Range)
	}
	if d := u.Pos.dist(v.Pos); d <= reach || (d <= reach+swingLead && len(u.path) == 0) {
		z.halt(u)
		if now.Before(u.swingAt) {
			return
		}
		if p != nil && p.queued != "" {
			z.release(p, v, now)
		} else {
			z.swing(u, v, now)
		}
		return
	}
	if now.Before(u.repathAt) {
		return
	}
	u.repathAt = now.Add(repath)
	// attackers spread around the target instead of standing on one spot
	a := float64(u.Info.ID) * 2.4
	to := v.Pos
	if side := (Vec{v.Pos.X + math.Cos(a)*.9, v.Pos.Y + math.Sin(a)*.9}); z.Map.Walkable(side.X, side.Y) {
		to = side
	}
	z.walk(u, to)
}

func (z *Zone) swing(u, v *unit, now time.Time) {
	h := z.harm(u, v, 1, now)
	u.swingAt = now.Add(u.interval)
	z.broadcast(0, "attack", protocol.Attack{ID: u.Info.ID, Target: h.ID, Damage: h.Damage, Crit: h.Crit, HP: h.HP, MS: int(u.interval / time.Millisecond)})
	if p := z.players[u.Info.ID]; p != nil {
		z.queueCopies(p, v, h, now)
	}
	z.settle(u, v, now)
}

// harm takes health from v. Announce the blow, then call settle.
func (z *Zone) harm(u, v *unit, power float64, now time.Time) protocol.Hit {
	damage, crit := u.hit(v, power, &z.game.Combat)
	dealt := min(damage, v.HP)
	v.HP -= dealt
	u.foughtAt, v.foughtAt = now, now
	if p := z.players[v.Info.ID]; p != nil {
		z.cancelSlam(p) // a blow lands on him and the wind-up is gone
	}
	if m := z.monsters[v.Info.ID]; m != nil {
		m.hurtBy[u.Info.ID] += dealt
		if m.target == 0 && !m.kind.Passive {
			m.target, m.going = u.Info.ID, false
		}
	}
	return protocol.Hit{ID: v.Info.ID, Damage: damage, Crit: crit, HP: v.HP}
}

func (z *Zone) settle(u, v *unit, now time.Time) {
	if v.alive() {
		return
	}
	z.die(v, now)
	if u.target == v.Info.ID {
		u.target = 0
	}
}

func (z *Zone) die(v *unit, now time.Time) {
	v.path, v.target, v.diedAt = nil, 0, now
	z.broadcast(0, "die", protocol.Despawn{ID: v.Info.ID})
	m := z.monsters[v.Info.ID]
	if m == nil {
		p := z.players[v.Info.ID]
		z.cancelSlam(p)
		p.drop(z.game)
		z.stance(p) // a fall takes the buffs that held the reach
		z.sendClones(p, now)
		return
	}
	if m.brief { // an arena pays at the end
		return
	}
	z.loot(m, now)
	// experience follows the share of damage each player dealt
	for id, dealt := range m.hurtBy {
		p := z.players[id]
		if p == nil || !p.alive() {
			continue
		}
		scale := 1.0
		if over := p.Info.Level - m.kind.Level - 5; over > 0 {
			scale = max(.1, 1-.15*float64(over)) // little to learn from weak foes
		}
		xp := int(math.Ceil(float64(m.kind.XP) * float64(dealt) / float64(m.MaxHP) * scale))
		up := p.gain(xp, z.game)
		p.Out.Send("xp", map[string]int{"amount": xp})
		p.Out.Send("stats", p.stats(&z.game.Combat))
		if up {
			z.broadcast(0, "level_up", p.health())
		}
		z.count(p, m.Monster)
	}
}

func (z *Zone) think(m *monster, now time.Time) {
	if !m.alive() {
		since := now.Sub(m.diedAt).Seconds()
		if m.hurtBy != nil && since > z.game.Combat.Corpse {
			m.hurtBy = nil // corpse removed
			z.broadcast(0, "despawn", protocol.Despawn{ID: m.Info.ID})
			if m.brief {
				delete(z.monsters, m.Info.ID)
				return
			}
		}
		if since > max(m.kind.Respawn, z.game.Combat.Corpse) {
			z.place(m)
			z.broadcast(0, "spawn", m.entity())
		}
		return
	}
	if now.Before(m.still) {
		return
	}
	if m.brief && m.Speed != m.kind.MoveSpeed { // a rush is over
		m.Speed = m.kind.MoveSpeed
	}
	if m.kind.Passive {
		if len(m.hurtBy) > 0 && now.Sub(m.foughtAt).Seconds() > z.game.Combat.RegenDelay { // mended for the next student
			m.HP, m.hurtBy = m.MaxHP, map[int64]int{}
			z.broadcast(0, "health", m.health())
		}
		return
	}
	if m.going {
		if len(m.path) == 0 {
			m.going = false
		}
		return
	}
	if m.target == 0 && m.kind.Sight > 0 {
		best := m.kind.Sight
		for id, p := range z.players {
			if d := m.Pos.dist(p.Pos); p.alive() && d < best {
				m.target, best = id, d
			}
		}
	}
	if m.target != 0 {
		if m.Pos.dist(m.home) > m.kind.Leash {
			m.target, m.going, m.HP, m.hurtBy = 0, true, m.MaxHP, map[int64]int{}
			z.broadcast(0, "health", m.health())
			z.walk(&m.unit, m.home)
			return
		}
		z.fight(&m.unit, now)
		if m.target == 0 && !m.brief {
			m.going = true
			z.walk(&m.unit, m.home)
		}
		return
	}
	if now.After(m.wander) {
		m.wander = now.Add(time.Duration((4 + rand.Float64()*9) * float64(time.Second)))
		if p := around(m.home, 2.5); z.Map.Walkable(p.X, p.Y) {
			z.walk(&m.unit, p)
		}
	}
}

func (z *Zone) regenerate(p *Player, now time.Time) {
	c := &z.game.Combat
	if !p.alive() || (p.HP == p.MaxHP && p.MP == p.MaxMP) || now.Before(p.regenAt) || now.Sub(p.foughtAt).Seconds() < c.RegenDelay {
		return
	}
	p.regenAt = now.Add(time.Second)
	part := func(m int) int { return int(math.Ceil(float64(m) * c.RegenPercent / 100)) }
	hurt := p.HP < p.MaxHP
	p.HP, p.MP = min(p.MaxHP, p.HP+part(p.MaxHP)), min(p.MaxMP, p.MP+part(p.MaxMP))
	if hurt {
		z.broadcast(0, "health", p.health())
	}
	p.Out.Send("stats", p.stats(c))
}

// nourish gives what the food and the gourd restore a second, in a fight as well as out of one.
// It is separate from the rest that comes with peace, which a fight takes away.
func (z *Zone) nourish(p *Player, now time.Time) {
	hp, mp := 0.0, 0.0
	for _, b := range p.buffs {
		if b.item != "" {
			it := z.game.Content.Items[b.item]
			hp, mp = hp+it.RegenHP, mp+it.RegenMP
		}
	}
	if (hp <= 0 && mp <= 0) || !p.alive() || now.Before(p.nourishAt) {
		return
	}
	p.nourishAt = now.Add(time.Second)
	hurt := p.HP < p.MaxHP
	p.HP, p.MP = min(p.MaxHP, p.HP+int(math.Ceil(hp))), min(p.MaxMP, p.MP+int(math.Ceil(mp)))
	if hurt {
		z.broadcast(0, "health", p.health())
	}
	p.Out.Send("stats", p.stats(&z.game.Combat))
}

// Attack makes a player fight a monster until told otherwise.
func (z *Zone) Attack(id, target int64) {
	z.do(func() {
		p, m := z.players[id], z.monsters[target] // players cannot be attacked yet
		if p == nil || m == nil || !p.alive() || !m.alive() || p.target == target || p.air > 0 {
			return
		}
		z.cancelSlam(p)
		p.target, p.repathAt, p.queued, p.errand, p.want = target, time.Time{}, "", errand{}, nil
	})
}

// Revive returns a fallen player to the spawn point once the delay has passed.
func (z *Zone) Revive(id int64) {
	z.do(func() {
		p := z.players[id]
		if p == nil || p.alive() || z.direct != nil || time.Since(p.diedAt).Seconds() < z.game.Combat.ReviveDelay {
			return
		}
		p.Pos, p.HP, p.MP = z.Map.Spawn, p.MaxHP, p.MaxMP
		z.broadcast(0, "spawn", p.entity()) // replaces the fallen body on every client
		p.Out.Send("stats", p.stats(&z.game.Combat))
	})
}

// Spend puts one free point into an attribute.
func (z *Zone) Spend(id int64, attribute string) {
	z.do(func() {
		p := z.players[id]
		if p == nil || p.Points <= 0 {
			return
		}
		ref := p.Spent.Ref(attribute)
		if ref == nil {
			return
		}
		*ref++
		p.Points--
		hp, mp := p.MaxHP, p.MaxMP
		alive := p.alive()
		p.derive(z.game)
		if alive {
			p.HP, p.MP = p.HP+p.MaxHP-hp, p.MP+p.MaxMP-mp
		}
		z.broadcast(0, "health", p.health())
		p.Out.Send("stats", p.stats(&z.game.Combat))
	})
}
