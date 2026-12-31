package world

import (
	"math"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
)

// legs is how a player gets about: walking by default, running while asked to.
type legs struct {
	full    float64 // running speed after gear and buffs
	hurried bool    // the player holds the running key
	spent   bool    // out of breath
	breath  float64
	shown   int // last stamina sent
	showAt  time.Time
}

func (p *Player) gait() string {
	switch {
	case p.air > 0:
		return "jump"
	case p.hurried && !p.spent:
		return "run"
	}
	return "walk"
}

// pace sets the speed on the ground.
func (p *Player) pace(m *config.Movement) {
	p.Speed = p.full
	if !p.hurried || p.spent {
		p.Speed *= m.WalkFactor
	}
}

// stride tells everyone where a unit is going and how fast.
func (z *Zone) stride(u *unit) {
	m := protocol.Move{ID: u.Info.ID, Speed: u.Speed, Path: u.wire()}
	if p := z.players[u.Info.ID]; p != nil {
		m.Gait = p.gait()
	}
	z.broadcast(0, "move", m)
}

// repace changes between walking and running without leaving the route.
func (z *Zone) repace(p *Player) {
	before := p.Speed
	p.pace(&z.game.Movement)
	if p.Speed != before && len(p.path) > 0 && p.air == 0 {
		z.stride(&p.unit)
	}
}

// Hurry starts or stops running.
func (z *Zone) Hurry(id int64, on bool) {
	z.act(id, func(p *Player) {
		p.hurried = on
		z.repace(p)
	})
}

// tire spends stamina on running and gives it back otherwise.
func (z *Zone) tire(p *Player, moving bool, dt float64, now time.Time) {
	s := &z.game.Movement.Stamina
	if !s.Enabled || !p.alive() {
		return
	}
	if moving && p.gait() == "run" {
		if p.breath = max(0, p.breath-s.Drain*dt); p.breath == 0 {
			p.spent = true
			z.repace(p)
		}
	} else if p.breath = min(s.Max, p.breath+s.Recover*dt); p.spent && p.breath >= s.Restart {
		p.spent = false
		z.repace(p)
	}
	if int(p.breath) != p.shown && !now.Before(p.showAt) {
		z.showBreath(p, now)
	}
}

func (z *Zone) showBreath(p *Player, now time.Time) {
	p.shown, p.showAt = int(p.breath), now.Add(200*time.Millisecond)
	p.Out.Send("stamina", protocol.Stamina{Value: p.shown, Max: int(z.game.Movement.Stamina.Max), Spent: p.spent})
}

// Leap finds where a jump from a towards b ends: at most reach away, short of anything
// too tall to jump over, with room for the whole body and never on cut-off ground.
func (m *Map) Leap(a, b Vec, reach float64) (Vec, bool) {
	const step, least = .1, .3
	d := a.dist(b)
	if d < least {
		return a, false
	}
	at := func(s float64) Vec { return Vec{a.X + (b.X-a.X)*s/d, a.Y + (b.Y-a.Y)*s/d} }
	far := min(d, reach)
	for s := step; s < far; s += step {
		if m.lofty(at(s)) {
			far = s - step
			break
		}
	}
	for s := far; s >= least; s -= step {
		if p := at(s); m.roomy(p) {
			return p, true
		}
	}
	return a, false
}

func (m *Map) lofty(p Vec) bool {
	x, y := int(math.Floor(p.X)), int(math.Floor(p.Y))
	return m.inside(x, y) && m.tall[y*m.Width+x]
}

// roomy reports whether a body fits at a point without touching anything.
func (m *Map) roomy(p Vec) bool {
	for _, o := range [5][2]float64{{0, 0}, {-1, -1}, {1, -1}, {-1, 1}, {1, 1}} {
		if !m.Landable(Vec{p.X + o[0]*bodyRadius, p.Y + o[1]*bodyRadius}) {
			return false
		}
	}
	return true
}
