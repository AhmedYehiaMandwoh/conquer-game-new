package world

import (
	"math"
	"math/rand/v2"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
)

// unit is anything that walks and fights.
type unit struct {
	Info    protocol.Character
	Monster string
	Pos     Vec
	Speed   float64 // tiles per second on the ground right now, always set by the server
	HP, MP  int
	MaxHP   int
	MaxMP   int

	attack, defense, crit, reach float64
	roll                         *rand.Rand // this unit's dice, when the zone pins them; nil means the global source
	air                          float64    // seconds left in the air, else 0
	leap                         float64    // tiles a second while airborne
	airHigh                      float64    // the top of the arc, in px
	interval                     time.Duration

	path      []Vec
	target    int64 // unit being fought, 0 for none
	repathAt  time.Time
	swingAt   time.Time // earliest next swing
	foughtAt  time.Time
	regenAt   time.Time
	nourishAt time.Time // the next tick of what food and drink give a second
	diedAt    time.Time
}

func (u *unit) alive() bool { return u.HP > 0 }

func (u *unit) entity() protocol.Entity {
	e := protocol.Entity{Character: u.Info, Monster: u.Monster, HP: u.HP, MaxHP: u.MaxHP, X: u.Pos.X, Y: u.Pos.Y, Speed: u.Speed}
	if len(u.path) > 0 {
		e.Path = u.wire()
	}
	return e
}

func (u *unit) wire() []protocol.Point {
	out := []protocol.Point{{u.Pos.X, u.Pos.Y}}
	for _, v := range u.path {
		out = append(out, protocol.Point{v.X, v.Y})
	}
	return out
}

func (u *unit) advance(dt float64) {
	speed := u.Speed
	if u.air > 0 {
		speed = u.leap
	}
	left := speed * dt
	for left > 0 && len(u.path) > 0 {
		next := u.path[0]
		d := u.Pos.dist(next)
		if d <= left {
			u.Pos, u.path, left = next, u.path[1:], left-d
			continue
		}
		u.Pos.X += (next.X - u.Pos.X) / d * left
		u.Pos.Y += (next.Y - u.Pos.Y) / d * left
		left = 0
	}
}

func (u *unit) health() protocol.Health {
	return protocol.Health{ID: u.Info.ID, HP: u.HP, MaxHP: u.MaxHP, Level: u.Info.Level}
}

// hit rolls the damage u deals to v. It is always at least 1.
func (u *unit) hit(v *unit, power float64, c *config.Combat) (damage int, crit bool) {
	d := power * u.attack * u.attack / (u.attack + v.defense)
	roll := rand.Float64
	if u.roll != nil { // a pinned source: the same fight gives the same numbers every time
		roll = u.roll.Float64
	}
	d *= 1 + c.Spread*(2*roll()-1)
	if crit = roll() < u.crit; crit {
		d *= c.CritMultiplier
	}
	return max(1, int(math.Round(d))), crit
}

func (p *Player) entity() protocol.Entity {
	e := p.unit.entity()
	e.Helm, e.Guild, e.Reach = p.Own.Gear["helmet"] != "", p.Guild.Name, p.reach
	e.Gait = p.gait()
	if p.air > 0 {
		e.Speed, e.Height = p.leap, p.airHigh
		if len(p.path) > 0 {
			e.AirMS = int(p.Pos.dist(p.path[0]) / p.leap * 1000)
		}
	}
	return e
}

func (m *monster) entity() protocol.Entity {
	e := m.unit.entity()
	e.Boss = m.kind.Boss
	return e
}

// Player is one connected character. Fill the exported fields, then Join a zone.
type Player struct {
	unit
	Class  config.Class
	Spent  config.Attributes // points the player distributed
	Points int
	XP     int
	Out    Sender
	Own    Belongings
	Guild  Guild

	legs
	errand   errand
	queued   string // skill used as soon as the target is in reach
	ready    map[string]time.Time
	castAt   time.Time
	potionAt time.Time
	jumpAt   time.Time
	then     *Vec // where to walk after landing
	want     *Vec // a jump asked for while the legs were busy: the newest one, carried out as soon as allowed
	buffs    []buff
	slam     *slam // a blow winding up, if any
	home     *Home // set while visiting an arena
}

// NewPlayer restores a character. hp or mp below zero means full.
func NewPlayer(info protocol.Character, pos Vec, class config.Class, out Sender, hp, mp int) *Player {
	return &Player{unit: unit{Info: info, Pos: pos, Speed: class.MoveSpeed, HP: hp, MP: mp}, Class: class, Out: out, ready: map[string]time.Time{}}
}

func (p *Player) total() config.Attributes {
	a, s := p.Class.Attributes, p.Spent
	return config.Attributes{Strength: a.Strength + s.Strength, Agility: a.Agility + s.Agility, Vitality: a.Vitality + s.Vitality, Spirit: a.Spirit + s.Spirit}
}

// derive recomputes everything that follows from class, level and attributes.
func (p *Player) derive(g *config.Game) {
	c := &g.Combat
	a, k := p.total(), p.Class
	up := float64(p.Info.Level - 1)
	p.MaxHP = k.HP + int(float64(a.Vitality)*c.HPPerVitality+up*float64(k.LevelHP))
	p.MaxMP = k.MP + int(float64(a.Spirit)*c.MPPerSpirit+up*float64(k.LevelMP))
	p.attack = k.Attack + float64(*a.Ref(k.Power))*c.AttackPerPower + up*c.LevelAttack
	p.defense = k.Defense + float64(a.Vitality)*c.DefensePerVitality + float64(a.Agility)*c.DefensePerAgility
	p.crit = min(c.CritMax, float64(a.Agility)*c.CritPerAgility)
	p.Speed = k.MoveSpeed
	quick, reach := 1.0, k.Range // a long weapon carries its own reach, a buff can add more
	for _, name := range p.Own.Gear {
		it := g.Content.Items[name]
		p.MaxHP, p.MaxMP = p.MaxHP+it.HP, p.MaxMP+it.MP
		p.attack, p.defense, p.crit, quick = p.attack+it.Attack, p.defense+it.Defense, p.crit+it.Crit, quick+it.Speed
		reach += it.Reach
	}
	p.attack *= 1 + g.Content.Forge.Attack*float64(p.Own.Forge)
	haste := 0.0
	for _, b := range p.buffs {
		if b.item != "" { // a food or a gourd: shares of attack and defence, and plain points of the rest
			it := g.Content.Items[b.item]
			p.attack, p.defense = p.attack*(1+it.Attack), p.defense*(1+it.Defense)
			p.crit, quick, haste = p.crit+it.Crit, quick+it.Speed, haste+it.Haste
			continue
		}
		s := g.Content.Skills[b.skill]
		p.attack, p.defense, p.crit, quick = p.attack*(1+s.Attack), p.defense*(1+s.Defense), p.crit+s.Crit, quick+s.Speed
		reach += s.Reach
	}
	p.full = p.Speed * quick
	p.pace(&g.Movement)
	p.reach, p.interval = reach, time.Duration(float64(k.AttackMS)/(1+haste))*time.Millisecond
	if p.HP < 0 || p.HP > p.MaxHP {
		p.HP = p.MaxHP
	}
	if p.MP < 0 || p.MP > p.MaxMP {
		p.MP = p.MaxMP
	}
}

// haste is how much faster the food and the gourd in hand make him strike and cast.
func (p *Player) haste(g *config.Game) (h float64) {
	for _, b := range p.buffs {
		if b.item != "" {
			h += g.Content.Items[b.item].Haste
		}
	}
	return h
}

// NextXP is the experience needed to leave a level; 0 at the maximum level.
func NextXP(c *config.Combat, level int) int {
	if level >= c.MaxLevel {
		return 0
	}
	return int(c.XPBase * math.Pow(float64(level), c.XPPower))
}

func (p *Player) stats(c *config.Combat) protocol.Stats {
	return protocol.Stats{Level: p.Info.Level, XP: p.XP, NextXP: NextXP(c, p.Info.Level), HP: p.HP, MaxHP: p.MaxHP, MP: p.MP, MaxMP: p.MaxMP,
		Attack: int(p.attack), Defense: int(p.defense), Crit: p.crit, Points: p.Points, Speed: p.full, Attributes: p.total()}
}

// gain adds experience and reports whether the player levelled up.
func (p *Player) gain(xp int, g *config.Game) (up bool) {
	c := &g.Combat
	if NextXP(c, p.Info.Level) == 0 {
		return false
	}
	p.XP += xp
	for {
		need := NextXP(c, p.Info.Level)
		if need == 0 {
			p.XP = 0
			break
		}
		if p.XP < need {
			break
		}
		p.XP -= need
		p.Info.Level++
		p.Points += c.PointsPerLevel
		up = true
	}
	if up {
		p.derive(g)
		p.HP, p.MP = p.MaxHP, p.MaxMP
	}
	return up
}

type monster struct {
	unit
	kind   config.Monster
	area   Spawn
	home   Vec
	hurtBy map[int64]int // damage taken from each player
	wander time.Time
	going  bool      // walking back home, ignores everyone
	brief  bool      // an arena's: does not come back, leaves nothing behind
	still  time.Time // neither walks nor strikes until then
}
