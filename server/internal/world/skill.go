package world

import (
	"math"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
)

const castPause = 450 * time.Millisecond // between two skills
const strikeGap = 90 * time.Millisecond  // between two blows of one run

// cooldownHaste is the share of haste a skill's cooldown feels. A blow takes all of it, a cooldown
// half, so a gourd is worth drinking for any class without doubling what a cooldown-bound one gets.
const cooldownHaste = 0.5

type buff struct {
	skill string // a buff skill, empty for an item's help
	item  string // a food or a gourd, empty for a skill's help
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
	p.queued, p.errand, p.then, p.air, p.slam, p.want = "", errand{}, nil, 0, nil, nil
	if len(p.buffs) > 0 {
		p.buffs = nil
		p.derive(g)
	}
	p.sendBuffs(time.Now())
}

func (p *Player) sendBuffs(now time.Time) {
	list := []protocol.Buff{}
	for _, b := range p.buffs {
		list = append(list, protocol.Buff{Skill: b.skill, Item: b.item, MS: int(b.until.Sub(now) / time.Millisecond)})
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
func (p *Player) clones(g *config.Game, now time.Time) (n int, share, gap float64) {
	for _, b := range p.buffs {
		if b.item == "" && now.Before(b.until) {
			if s := g.Content.Skills[b.skill]; s.Count > n {
				n, share, gap = s.Count, s.Share, s.Stagger
			}
		}
	}
	if gap <= 0 {
		gap = .09 // a chain that reads as a chain, even from a skill that forgot to say
	}
	return n, share, gap
}

// strikeRound is one more blow of a skill that lands as a run of them: the same target, or the same area,
// with the skill's power split evenly over the run.
type strikeRound struct {
	owner  int64
	skill  string
	power  float64 // this round's share
	kind   string
	target int64
	at     Vec // centre of an area
	aim    Vec // the direction a cleave points
	radius float64
	angle  float64
	round  int
	of     int
	land   time.Time
}

// copyBlow is one copy's blow, waiting its turn in the chain that follows the player's own strike.
type copyBlow struct {
	owner  int64
	by     int64
	target int64
	damage int
	at     time.Time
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
			p.buffs = append(kept, buff{skill: skill, until: now.Add(time.Duration(s.Duration * float64(time.Second)))})
			p.sendBuffs(now)
			z.refit(p)
			if s.Count > 0 {
				z.sendClones(p, now)
				z.volley(p, s, now)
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
		case "cleave":
			at, found := z.aim(p)
			if !found {
				p.notice("There is no enemy within reach.")
				return
			}
			z.halt(&p.unit)
			p.errand = errand{}
			z.spend(p, skill, s, now)
			z.arc(p, skill, s, at, now)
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

// aimMonster is the monster a sweeping blow points at: the one he is fighting, or the closest he can reach.
func (z *Zone) aimMonster(p *Player) (*monster, bool) {
	if m := z.monsters[p.target]; m != nil && m.alive() {
		return m, true
	}
	best := p.reach + swingLead
	var found *monster
	for _, m := range z.monsters {
		if d := m.Pos.dist(p.Pos); m.alive() && d <= best {
			best, found = d, m
		}
	}
	return found, found != nil
}

// aim is where a sweeping blow points, as a point.
func (z *Zone) aim(p *Player) (Vec, bool) {
	if m, ok := z.aimMonster(p); ok {
		return m.Pos, true
	}
	return Vec{}, false
}

// arc sweeps everything in front of the player, as far as his weapon reaches. Anything outside the arc
// or beyond the reach takes nothing. The copies follow the same blows, each after its own stagger.
func (z *Zone) arc(p *Player, name string, s config.Skill, aim Vec, now time.Time) {
	hits, hurt := z.harmArc(p, aim, s.Angle, p.reach+swingLead, each(s), now)
	for _, v := range hurt {
		z.queueCopies(p, v, protocol.Hit{Damage: hitOf(hits, v.Info.ID)}, now)
	}
	p.swingAt = now.Add(p.interval)
	z.announce(p, name, 0, p.Pos, nil, hits)
	for _, v := range hurt {
		z.settle(&p.unit, v, now)
	}
	z.queueStrikes(p, name, s, 0, p.Pos, aim, now)
}

// harmArc hurts everything in front of the player, inside an arc of `angle` degrees, out to `reach`.
func (z *Zone) harmArc(p *Player, aim Vec, angle, reach, power float64, now time.Time) (hits []protocol.Hit, hurt []*unit) {
	half := angle / 2 * math.Pi / 180
	dx, dy := aim.X-p.Pos.X, aim.Y-p.Pos.Y
	for _, m := range z.monsters {
		if !m.alive() {
			continue
		}
		d := m.Pos.dist(p.Pos)
		if d > reach {
			continue // beyond the staff
		}
		if d > .2 && !within(dx, dy, m.Pos.X-p.Pos.X, m.Pos.Y-p.Pos.Y, half) {
			continue // behind him, or outside the arc
		}
		hits = append(hits, z.harm(&p.unit, &m.unit, power, now))
		hurt = append(hurt, &m.unit)
	}
	return hits, hurt
}

// within reports whether the direction (bx, by) lies inside an arc of `half` radians around (ax, ay).
func within(ax, ay, bx, by, half float64) bool {
	la, lb := math.Hypot(ax, ay), math.Hypot(bx, by)
	if la == 0 || lb == 0 {
		return true
	}
	c := (ax*bx + ay*by) / (la * lb)
	return math.Acos(math.Max(-1, math.Min(1, c))) <= half
}

// spend pays for a skill and starts its cooldown. Haste shortens it at half the rate it shortens a
// blow, so the same gourd is not worth far more to a class that lives on its cooldowns.
func (z *Zone) spend(p *Player, name string, s config.Skill, now time.Time) {
	wait := time.Duration(s.Cooldown / (1 + p.haste(z.game)*cooldownHaste) * float64(time.Second))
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
	n, _, _ := p.clones(z.game, now)
	ms := 0
	for _, b := range p.buffs {
		if s := z.game.Content.Skills[b.skill]; s.Count > 0 && now.Before(b.until) {
			ms = max(ms, int(b.until.Sub(now)/time.Millisecond))
		}
	}
	at := p.Pos // they stand around the fight, or around him when there is none
	if m, ok := z.aimMonster(p); ok {
		at = m.Pos
	}
	z.broadcast(0, "clones", protocol.Clones{ID: p.Info.ID, N: n, MS: ms, X: at.X, Y: at.Y})
}

// queueCopies arms one blow per copy, each a stagger after the last, every one of them bound to the
// target he just struck. A copy never chooses a target of its own, and never reaches past his own blow.
func (z *Zone) queueCopies(p *Player, v *unit, h protocol.Hit, now time.Time) {
	n, share, gap := p.clones(z.game, now)
	if n == 0 || h.Damage <= 0 || !v.alive() {
		return
	}
	damage := max(1, int(math.Round(float64(h.Damage)*share)))
	for i := 0; i < n; i++ {
		z.copies = append(z.copies, copyBlow{owner: p.Info.ID, by: cloneID(p.Info.ID, i), target: v.Info.ID,
			damage: damage, at: now.Add(time.Duration(float64(i+1) * gap * float64(time.Second)))})
	}
}

// volley sends every copy at the target once, the moment they appear, one after another.
func (z *Zone) volley(p *Player, s config.Skill, now time.Time) {
	m, ok := z.aimMonster(p)
	if !ok || s.Volley <= 0 {
		return
	}
	gap := s.Stagger
	if gap <= 0 {
		gap = .09
	}
	for i := 0; i < s.Count; i++ {
		damage, _ := p.unit.hit(&m.unit, s.Volley, &z.game.Combat)
		z.copies = append(z.copies, copyBlow{owner: p.Info.ID, by: cloneID(p.Info.ID, i), target: m.Info.ID,
			damage: max(1, damage), at: now.Add(time.Duration(float64(i+1) * gap * float64(time.Second)))})
	}
}

// landCopies lets the queued copies strike, one after another. A copy whose target has fallen or gone
// does nothing: the chain only ever lands on what the player himself struck.
func (z *Zone) landCopies(now time.Time) {
	kept := z.copies[:0]
	for _, c := range z.copies {
		if now.Before(c.at) {
			kept = append(kept, c)
			continue
		}
		p, m := z.players[c.owner], z.monsters[c.target]
		if p == nil || !p.alive() || m == nil || !m.alive() {
			continue
		}
		dealt := min(c.damage, m.HP)
		m.HP -= dealt
		m.hurtBy[p.Info.ID] += dealt // what the copies take feeds his share of the kill
		m.foughtAt = now
		z.broadcast(0, "copy", protocol.Copy{ID: p.Info.ID, By: c.by, Target: m.Info.ID, Damage: c.damage, HP: m.HP})
		if !m.alive() {
			z.settle(&p.unit, &m.unit, now)
		}
	}
	z.copies = kept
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
	if s.Kind == "strike" {
		h := z.harm(&p.unit, v, each(s), now)
		z.queueCopies(p, v, h, now)
		p.swingAt = now.Add(p.interval)
		z.announce(p, name, v.Info.ID, v.Pos, leap, []protocol.Hit{h})
		z.settle(&p.unit, v, now)
		z.queueStrikes(p, name, s, v.Info.ID, v.Pos, Vec{}, now)
		return
	}
	z.burst(p, name, s, v.Info.ID, v.Pos, leap, now)
}

// each is what one blow of a run is worth: the skill's power, split evenly over its strikes.
func each(s config.Skill) float64 {
	return s.Power / float64(max(1, s.Strikes))
}

// harmArea hurts the target and everything inside the radius around a point.
func (z *Zone) harmArea(p *Player, target int64, at Vec, radius, power float64, now time.Time) (hits []protocol.Hit, hurt []*unit) {
	for id, m := range z.monsters {
		if m.alive() && (id == target || (radius > 0 && m.Pos.dist(at) <= radius)) {
			hits = append(hits, z.harm(&p.unit, &m.unit, power, now))
			hurt = append(hurt, &m.unit)
		}
	}
	return hits, hurt
}

// burst strikes the target and, if the skill has a radius, everything around it.
func (z *Zone) burst(p *Player, name string, s config.Skill, target int64, at Vec, leap *protocol.Point, now time.Time) {
	hits, hurt := z.harmArea(p, target, at, s.Radius, each(s), now)
	for _, v := range hurt { // the copies follow his own blow, not the whole run
		z.queueCopies(p, v, protocol.Hit{Damage: hitOf(hits, v.Info.ID)}, now)
	}
	p.swingAt = now.Add(p.interval)
	z.announce(p, name, target, at, leap, hits)
	for _, v := range hurt {
		z.settle(&p.unit, v, now)
	}
	z.queueStrikes(p, name, s, target, at, Vec{}, now)
}

// hitOf is the damage a hit list gave one monster, so a copy's share follows the same roll.
func hitOf(hits []protocol.Hit, id int64) int {
	for _, h := range hits {
		if h.ID == id {
			return h.Damage
		}
	}
	return 0
}

// queueStrikes arms the rest of a run of blows, 90 ms apart, each the same target or the same area.
func (z *Zone) queueStrikes(p *Player, name string, s config.Skill, target int64, at, aim Vec, now time.Time) {
	if s.Strikes < 2 {
		return
	}
	for i := 1; i < s.Strikes; i++ {
		z.strikes = append(z.strikes, strikeRound{owner: p.Info.ID, skill: name, power: each(s), kind: s.Kind,
			target: target, at: at, aim: aim, radius: s.Radius, angle: s.Angle, round: i + 1, of: s.Strikes,
			land: now.Add(time.Duration(i) * strikeGap)})
	}
}

// landStrikes brings the queued rounds of every run down as their turns come.
func (z *Zone) landStrikes(now time.Time) {
	kept := z.strikes[:0]
	for _, r := range z.strikes {
		if now.Before(r.land) {
			kept = append(kept, r)
			continue
		}
		p := z.players[r.owner]
		if p == nil || !p.alive() {
			continue
		}
		var hits []protocol.Hit
		var hurt []*unit
		switch r.kind {
		case "sweep", "blast", "slam":
			hits, hurt = z.harmArea(p, r.target, r.at, r.radius, r.power, now)
		case "cleave":
			hits, hurt = z.harmArc(p, r.aim, r.angle, p.reach+swingLead, r.power, now)
		default:
			if m := z.monsters[r.target]; m != nil && m.alive() {
				hits, hurt = []protocol.Hit{z.harm(&p.unit, &m.unit, r.power, now)}, []*unit{&m.unit}
			}
		}
		z.broadcast(0, "strike", protocol.Strike{ID: p.Info.ID, Skill: r.skill, Round: r.round, Of: r.of, Hits: hits})
		for _, v := range hurt {
			z.settle(&p.unit, v, now)
		}
	}
	z.strikes = kept
}
