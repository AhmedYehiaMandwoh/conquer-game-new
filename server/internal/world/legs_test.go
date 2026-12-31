package world

import (
	"math"
	"math/rand"
	"testing"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
)

func TestWalkRunAndBreath(t *testing.T) {
	t.Parallel()
	z := testZone(t, func(c *config.Game) {
		c.Movement.Stamina = config.Stamina{Enabled: true, Max: 10, Drain: 20, Recover: 40, Restart: 4}
	})
	run := z.game.Classes["warrior"].MoveSpeed
	walk := run * z.game.Movement.WalkFactor
	p, out := hero(z, 1, "warrior", z.Map.Spawn)
	_, other := hero(z, 2, "mage", z.Map.Spawn)
	z.Move(1, Vec{z.Map.Spawn.X, z.Map.Spawn.Y + 30})
	seen := func(gait string, speed float64) func() bool {
		return func() bool {
			m, ok := other.latest("move").(protocol.Move)
			return ok && m.ID == 1 && m.Gait == gait && math.Abs(m.Speed-speed) < .001
		}
	}
	until(t, "a walk", seen("walk", walk))
	z.Hurry(1, true)
	until(t, "a run", seen("run", run))
	until(t, "losing breath", func() (ok bool) { z.do(func() { ok = p.spent }); return })
	z.do(func() {
		if math.Abs(p.Speed-walk) > .001 {
			t.Errorf("an exhausted runner moves at %.2f", p.Speed)
		}
	})
	until(t, "running again", func() (ok bool) { z.do(func() { ok = !p.spent && p.Speed == run }); return })
	if s, ok := out.latest("stamina").(protocol.Stamina); !ok || s.Max != 10 || other.count("stamina") != 1 {
		t.Errorf("stamina belongs to its owner: %+v, others got %d", s, other.count("stamina"))
	}
	z.Hurry(1, false)
	z.do(func() {
		if s := p.stats(&z.game.Combat); s.Speed != run || math.Abs(p.Speed-walk) > .001 {
			t.Errorf("sheet says %.2f, walks at %.2f", s.Speed, p.Speed)
		}
	})
}

func TestStaminaCanBeSwitchedOff(t *testing.T) {
	t.Parallel()
	z := testZone(t, func(c *config.Game) { c.Movement.Stamina = config.Stamina{Drain: 1e9} })
	p, out := hero(z, 1, "warrior", z.Map.Spawn)
	z.Hurry(1, true)
	z.Move(1, Vec{z.Map.Spawn.X, z.Map.Spawn.Y + 20})
	time.Sleep(200 * time.Millisecond)
	z.do(func() {
		if p.gait() != "run" || out.count("stamina") != 0 {
			t.Error("running should be free")
		}
	})
}

// Whatever is clicked, a leap ends with room to stand, is never cut off and never crosses a wall or roof.
func TestLeapsAreSafeEverywhere(t *testing.T) {
	t.Parallel()
	m := shipped(t)
	r := rand.New(rand.NewSource(7))
	spot := func() Vec { return Vec{r.Float64() * float64(m.Width), r.Float64() * float64(m.Height)} }
	done, short := 0, 0
	for done < 20000 {
		a, b := spot(), spot()
		if !m.Landable(a) {
			continue
		}
		done++
		b = Vec{a.X + (b.X-a.X)*.3, a.Y + (b.Y-a.Y)*.3}
		land, ok := m.Leap(a, b, 11)
		if !ok {
			short++
			continue
		}
		if !m.roomy(land) || land.dist(a) > 11.001 {
			t.Fatalf("%v to %v landed badly at %v", a, b, land)
		}
		n := int(a.dist(land)*20) + 1
		for i := 1; i <= n; i++ {
			k := float64(i) / float64(n)
			if p := (Vec{a.X + (land.X-a.X)*k, a.Y + (land.Y-a.Y)*k}); m.lofty(p) && !nearly(m, p) {
				t.Fatalf("%v to %v passes through something tall at %v", a, land, p)
			}
		}
	}
	if short > done/5 {
		t.Errorf("%d of %d leaps were refused", short, done)
	}
}

// nearly forgives grazing the corner of a tile.
func nearly(m *Map, p Vec) bool {
	for _, o := range steps {
		if !m.lofty(Vec{p.X + float64(o[0])*.12, p.Y + float64(o[1])*.12}) {
			return true
		}
	}
	return false
}
