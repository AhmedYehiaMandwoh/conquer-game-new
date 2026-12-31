package world

import (
	"math"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
)

const castPause = 450 * time.Millisecond // between two skills

type buff struct {
	skill string
	until time.Time
}

// slam is a blow that lands after a wind-up. The staff is planted, the player stands on it and cannot
// move, and any hit that reaches him takes the blow back.
type slam struct {
	skill  string
	at     Vec
	target int64
	land   time.Time
	id     int64 // the warning everyone is watching
}

// drop clears everything a fall interrupts.
func (p *Player) drop(g *config.Game) {
	p.queued, p.errand, p.then, p.air, p.slam = "", errand{}, nil, 0, nil
	if len(p.buffs) > 0 {
		p.buffs = nil
		p.derive(g)
	}
	p.sendBuffs(time.Now())
}

func (p *Player) sendBuffs(now time.Time) {
	list := []protocol.Buff{}
	for _, b := range p.buffs {
		list = append(list, protocol.Buff{Skill: b.skill, MS: int(b.until.Sub(now) / time.Millisecond)})
	}
	p.Out.Send("buffs", list)
}

func (z *Zone) expire(p *Player, now time.Time) {
	var left []buff
	for _, b := range p.buffs {
		if now.Before(b.until) {
			left = append(left, b)
		}
	}
	if len(left) != len(p.buffs) {
		p.buffs = left
		p.sendBuffs(now)
		z.refit(p)
		z.sendClones(p, now)
	}
}

// clones is how many copies are striking with him, and what share of his blow each one adds.
// The strongest copy on the field wins, so the ultimate does not stack with the skill it grew from.
func (p *Player) clones(g *config.Game, now time.Time) (n int, share float64) {
	for _, b := range p.buffs {
		if now.Before(b.until) {
			if s := g.Content.Skills[b.skill]; s.Count > n {
				n, share = s.Count, s.Share
			}
		}
	}
	return n, share
}

// cloneID is an id no player and no monster uses, so a copy's blow can be told apart on the wire.
func cloneID(owner int64, i int) int64 { return -1_000_000 - owner*10 - int64(i) }

// Cast uses a skill now, or walks into range of the target first.
func (z *Zone) Cast(id int64, skill string, target int64) {
	z.act(id, func(p *Player) {
		s, ok := z.game.Content.Skills[skill]
		now := time.Now()
		if !ok || s.Class != p.Info.Class || p.air > 0 {
			return
		}
		if s.Warmup == 0 {
			z.cancelSlam(p) // casting something else gives up the wind-up
		}
		if p.Info.Level < s.Level {
			p.notice(s.Name + " needs a higher level.")
			return
		}
		if now.Before(p.ready[skill]) || (now.Before(p.castAt) && p.queued == "") {
			return
		}
		if p.MP < s.MP {
			p.notice("Not enough mana.")
			return
		}
		if s.Warmup > 0 {
			z.plant(p, skill, s, target, now)
			return
		}
		switch s.Kind {
		case "buff":
			z.spend(p, skill, s, now)
			kept := []buff{}
			for _, b := range p.buffs {
				if b.skill != skill {
					kept = append(kept, b)
				}
			}
			p.buffs = append(kept, buff{skill, now.Add(time.Duration(s.Duration * float64(time.Second)))})
			p.sendBuffs(now)
			z.refit(p)
			if s.Count > 0 {
				z.sendClones(p, now)
			}
			z.announce(p, skill, 0, p.Pos, nil, nil)
			return
		case "heal":
			z.spend(p, skill, s, now)
			p.HP = min(p.MaxHP, p.HP+int(math.Ceil(float64(p.MaxHP)*s.Heal)))
			z.refit(p)
			z.announce(p, skill, 0, p.Pos, nil, nil)
			return
		case "sweep":
			z.halt(&p.unit)
			p.errand = errand{}
			z.spend(p, skill, s, now)
			z.burst(p, skill, s, 0, p.Pos, nil, now)
			return
		}
		if m := z.monsters[target]; m == nil || !m.alive() {
			target = p.target
		}
		if m := z.monsters[target]; m == nil || !m.alive() { // nothing chosen: the closest one
			best := 10.0
			for mid, m := range z.monsters {
				if d := m.Pos.dist(p.Pos); m.alive() && d < best {
					target, best = mid, d
				}
			}
		}
		if m := z.monsters[target]; m == nil || !m.alive() {
			p.notice("There is no enemy nearby.")
			return
		}
		p.target, p.queued, p.errand, p.repathAt = target, skill, errand{}, time.Time{}
	})
}

// spend pays for a skill and starts its cooldown.
func (z *Zone) spend(p *Player, name string, s config.Skill, now time.Time) {
	wait := time.Duration(s.Cooldown * float64(time.Second))
	p.MP -= s.MP
	p.ready[name], p.castAt = now.Add(wait), now.Add(castPause)
	p.Out.Send("cooldown", protocol.Cooldown{Skill: name, MS: int(wait / time.Millisecond)})
	p.Out.Send("stats", p.stats(&z.game.Combat))
}

// plant starts a wind-up: the staff goes into the ground, everyone is warned, and the blow lands later.
// The player is rooted until it lands, and any hit takes it back.
func (z *Zone) plant(p *Player, name string, s config.Skill, target int64, now time.Time) {
	at := p.Pos
	if m := z.monsters[target]; m != nil && m.alive() {
		at = m.Pos
	}
	z.halt(&p.unit)
	p.target, p.queued, p.errand = 0, "", errand{}
	z.spend(p, name, s, now)
	z.lastMark++
	p.slam = &slam{skill: name, at: at, target: target, id: z.lastMark,
		land: now.Add(time.Duration(s.Warmup * float64(time.Second)))}
	z.broadcast(0, "mark", protocol.Mark{ID: p.slam.id, By: p.Info.ID, Kind: "circle",
		At: protocol.Point{at.X, at.Y}, Radius: s.Radius, MS: int(s.Warmup * 1000)})
}

// slamLanding brings a wind-up down once its time has come.
func (z *Zone) slamLanding(p *Player, now time.Time) {
	s := p.slam
	if s == nil || now.Before(s.land) {
		return
	}
	p.slam = nil
	if sk, ok := z.game.Content.Skills[s.skill]; ok {
		z.burst(p, s.skill, sk, s.target, s.at, nil, now)
	}
}

// cancelSlam takes a wind-up back. Half the mana returns, the cooldown stays spent, and the warning
// goes away from every screen.
func (z *Zone) cancelSlam(p *Player) bool {
	s := p.slam
	if s == nil {
		return false
	}
	p.slam = nil
	if sk, ok := z.game.Content.Skills[s.skill]; ok {
		p.MP = min(p.MaxMP, p.MP+sk.MP/2)
		p.Out.Send("stats", p.stats(&z.game.Combat))
	}
	z.broadcast(0, "mark", protocol.Mark{ID: s.id, By: p.Info.ID, Kind: "circle", MS: 0})
	return true
}

// sendClones tells every screen how many copies stand around this player, and for how much longer.
func (z *Zone) sendClones(p *Player, now time.Time) {
	n, _ := p.clones(z.game, now)
	ms := 0
	for _, b := range p.buffs {
		if s := z.game.Content.Skills[b.skill]; s.Count > 0 && now.Before(b.until) {
			ms = max(ms, int(b.until.Sub(now)/time.Millisecond))
		}
	}
	z.broadcast(0, "clones", protocol.Clones{ID: p.Info.ID, N: n, MS: ms})
}

// cloneStrikes lets every live copy add its share of a blow, each as its own hit so a player can see
// them land. What the copies take counts towards his share of the kill.
func (z *Zone) cloneStrikes(p *Player, v *unit, h protocol.Hit, now time.Time, hits []protocol.Hit) []protocol.Hit {
	n, share := p.clones(z.game, now)
	if n == 0 || h.Damage <= 0 || !v.alive() {
		return hits
	}
	for i := 0; i < n; i++ {
		damage := max(1, int(math.Round(float64(h.Damage)*share)))
		dealt := min(damage, v.HP)
		v.HP -= dealt
		if m := z.monsters[v.Info.ID]; m != nil {
			m.hurtBy[p.Info.ID] += dealt
		}
		hits = append(hits, protocol.Hit{ID: v.Info.ID, By: cloneID(p.Info.ID, i), Damage: damage, HP: v.HP})
		if !v.alive() {
			break
		}
	}
	return hits
}

func (z *Zone) announce(p *Player, skill string, target int64, at Vec, leap *protocol.Point, hits []protocol.Hit) {
	if hits == nil {
		hits = []protocol.Hit{}
	}
	z.broadcast(0, "skill", protocol.Skill{ID: p.Info.ID, Skill: skill, Target: target, At: protocol.Point{at.X, at.Y}, Leap: leap, Hits: hits, MS: int(p.interval / time.Millisecond)})
}

// release fires the queued skill at a target in range.
func (z *Zone) release(p *Player, v *unit, now time.Time) {
	name := p.queued
	s := z.game.Content.Skills[name]
	p.queued = ""
	if p.MP < s.MP || now.Before(p.ready[name]) {
		return
	}
	z.spend(p, name, s, now)
	var leap *protocol.Point
	if s.Kind == "leap" {
		if d := p.Pos.dist(v.Pos); d > 1.2 {
			for back := 1.1; back < d; back += .3 { // land just short of the target
				k := (d - back) / d
				at := Vec{p.Pos.X + (v.Pos.X-p.Pos.X)*k, p.Pos.Y + (v.Pos.Y-p.Pos.Y)*k}
				if z.Map.Landable(at) {
					p.Pos = at
					break
				}
			}
		}
		leap = &protocol.Point{p.Pos.X, p.Pos.Y}
	}
	z.burst(p, name, s, v.Info.ID, v.Pos, leap, now)
}

// burst strikes the target and, if the skill has a radius, everything around it.
func (z *Zone) burst(p *Player, name string, s config.Skill, target int64, at Vec, leap *protocol.Point, now time.Time) {
	var hits []protocol.Hit
	var hurt []*unit
	for id, m := range z.monsters {
		if m.alive() && (id == target || (s.Radius > 0 && m.Pos.dist(at) <= s.Radius)) {
			h := z.harm(&p.unit, &m.unit, s.Power, now)
			hits = append(hits, h)
			hits = z.cloneStrikes(p, &m.unit, h, now, hits)
			hurt = append(hurt, &m.unit)
		}
	}
	p.swingAt = now.Add(p.interval)
	z.announce(p, name, target, at, leap, hits)
	for _, v := range hurt {
		z.settle(&p.unit, v, now)
	}
}
