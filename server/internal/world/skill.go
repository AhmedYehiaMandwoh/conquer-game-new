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

// drop clears everything a fall interrupts.
func (p *Player) drop(g *config.Game) {
	p.queued, p.errand, p.then, p.air = "", errand{}, nil, 0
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
	}
}

// Cast uses a skill now, or walks into range of the target first.
func (z *Zone) Cast(id int64, skill string, target int64) {
	z.act(id, func(p *Player) {
		s, ok := z.game.Content.Skills[skill]
		now := time.Now()
		if !ok || s.Class != p.Info.Class || p.air > 0 {
			return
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
			hits = append(hits, z.harm(&p.unit, &m.unit, s.Power, now))
			hurt = append(hurt, &m.unit)
		}
	}
	p.swingAt = now.Add(p.interval)
	z.announce(p, name, target, at, leap, hits)
	for _, v := range hurt {
		z.settle(&p.unit, v, now)
	}
}
