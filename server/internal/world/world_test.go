package world

import (
	"context"
	"math"
	"math/rand"
	"sync"
	"testing"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
)

func shipped(t *testing.T) *Map {
	t.Helper()
	maps, err := LoadMaps("../../../shared")
	if err != nil {
		t.Fatal(err)
	}
	return maps["twin_city"]
}

func TestPathsStayOnWalkableGround(t *testing.T) {
	t.Parallel()
	m := shipped(t)
	r := rand.New(rand.NewSource(1))
	for range 400 {
		to := Vec{r.Float64() * float64(m.Width), r.Float64() * float64(m.Height)}
		at := m.Spawn
		for _, p := range m.FindPath(at, to) {
			n := int(at.dist(p)*20) + 1
			for i := 0; i <= n; i++ {
				k := float64(i) / float64(n)
				x, y := at.X+(p.X-at.X)*k, at.Y+(p.Y-at.Y)*k
				if !m.Walkable(x, y) {
					t.Fatalf("path to %v crosses blocked ground at %.2f,%.2f", to, x, y)
				}
			}
			at = p
		}
		if m.Walkable(to.X, to.Y) && at != to && at.dist(to) > 12 {
			t.Fatalf("stopped far from %v at %v", to, at)
		}
	}
}

func TestPathGoesAroundPond(t *testing.T) {
	t.Parallel()
	m := shipped(t)
	path := m.FindPath(Vec{25.5, 32.5}, Vec{37.5, 32.5})
	if len(path) < 2 || path[len(path)-1] != (Vec{37.5, 32.5}) {
		t.Fatalf("expected a detour ending at the goal, got %v", path)
	}
	// clicking the pond itself walks to its edge
	if p := m.FindPath(Vec{25.5, 32.5}, Vec{31, 32}); len(p) == 0 || !m.Walkable(p[len(p)-1].X, p[len(p)-1].Y) {
		t.Fatalf("blocked goal should lead to the nearest open tile, got %v", p)
	}
}

type recorder struct {
	mu   sync.Mutex
	seen []string
	last map[string]any
	all  map[string][]any
}

func (r *recorder) Send(kind string, v any) {
	r.mu.Lock()
	if r.last == nil {
		r.last, r.all = map[string]any{}, map[string][]any{}
	}
	r.seen, r.last[kind] = append(r.seen, kind), v
	r.all[kind] = append(r.all[kind], v)
	r.mu.Unlock()
}

// testZone runs the shipped map with real balance values, optionally changed.
func testZone(t *testing.T, tune func(*config.Game)) *Zone {
	t.Helper()
	cfg, err := config.Load("../../config/game.json")
	if err != nil {
		t.Fatal(err)
	}
	cfg.TickMS, cfg.AutosaveSeconds = 20, 3600
	if tune != nil {
		tune(cfg)
	}
	z, err := NewZone(shipped(t), cfg, func([]Snapshot) {})
	if err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithCancel(context.Background())
	go z.Run(ctx)
	t.Cleanup(func() { cancel(); <-z.stopped })
	return z
}

func hero(z *Zone, id int64, class string, at Vec) (*Player, *recorder) {
	out := &recorder{}
	p := NewPlayer(protocol.Character{ID: id, Level: 1, Class: class}, at, z.game.Classes[class], out, -1, -1)
	p.Own, _ = Restore(z.game, class, 0, nil)
	z.Join(p)
	return p, out
}

func (r *recorder) count(kind string) (n int) {
	r.mu.Lock()
	defer r.mu.Unlock()
	for _, k := range r.seen {
		if k == kind {
			n++
		}
	}
	return
}

// frames is every frame of one kind, in order.
func (r *recorder) frames(kind string) (out []any) {
	r.mu.Lock()
	defer r.mu.Unlock()
	return append(out, r.all[kind]...)
}

func (r *recorder) latest(kind string) any {
	r.mu.Lock()
	defer r.mu.Unlock()
	return r.last[kind]
}

func until(t *testing.T, what string, ok func() bool) {
	t.Helper()
	for end := time.Now().Add(8 * time.Second); time.Now().Before(end); time.Sleep(10 * time.Millisecond) {
		if ok() {
			return
		}
	}
	t.Fatalf("timed out waiting: %s", what)
}

// nearest returns a monster of a kind and an open tile a few steps from it.
func nearest(z *Zone, kind string) (id int64, at Vec) {
	z.do(func() {
		for _, m := range z.monsters {
			if m.Monster != kind || !m.alive() {
				continue
			}
			for range 200 {
				if p := around(m.Pos, 3); z.Map.Walkable(p.X, p.Y) {
					id, at = m.Info.ID, p
					return
				}
			}
		}
	})
	return
}

func TestKillingGivesExperienceAndMonsterReturns(t *testing.T) {
	t.Parallel()
	z := testZone(t, func(c *config.Game) {
		m := c.Monsters["thorn_boar"]
		m.HP, m.XP, m.Respawn = 40, 100, .5
		c.Monsters["thorn_boar"] = m
		c.Combat.Corpse = .2
	})
	id, at := nearest(z, "thorn_boar")
	p, out := hero(z, 1, "warrior", at)
	z.Attack(1, id)
	until(t, "a level", func() bool { return out.count("level_up") > 0 })
	z.do(func() {
		if p.Info.Level != 2 || p.XP != 30 || p.Points != z.game.Combat.PointsPerLevel || p.HP != p.MaxHP {
			t.Errorf("wrong reward: level %d xp %d points %d", p.Info.Level, p.XP, p.Points)
		}
	})
	until(t, "corpse removal and respawn", func() bool { return out.count("despawn") > 0 && out.count("spawn") > 0 })
	attack := p.attack
	z.Spend(1, "strength")
	z.Spend(1, "luck") // unknown attributes cost nothing
	z.do(func() {
		if p.attack <= attack || p.Points != z.game.Combat.PointsPerLevel-1 {
			t.Errorf("spending a point had no effect: attack %.1f, points %d", p.attack, p.Points)
		}
	})
}

func TestDeathAndRevive(t *testing.T) {
	t.Parallel()
	z := testZone(t, func(c *config.Game) {
		m := c.Monsters["ember_tiger"]
		m.Attack = 5000
		c.Monsters["ember_tiger"] = m
		c.Combat.ReviveDelay = .3
	})
	_, at := nearest(z, "ember_tiger")
	p, out := hero(z, 1, "mage", at) // standing in sight is enough to be attacked
	until(t, "death", func() bool { return out.count("die") > 0 })
	var spot Vec
	z.do(func() { spot = p.Pos })
	z.Move(1, z.Map.Spawn)
	z.Revive(1) // too early
	z.do(func() {
		if p.alive() || len(p.path) > 0 || p.Pos != spot {
			t.Error("a fallen player acted")
		}
		if s := z.snapshot(p); s.HP != p.MaxHP || s.Pos != z.Map.Spawn {
			t.Error("a fallen player must be stored as revived")
		}
	})
	time.Sleep(350 * time.Millisecond)
	z.Revive(1)
	z.do(func() {
		if p.HP != p.MaxHP || p.Pos != z.Map.Spawn {
			t.Errorf("not revived: %d hp at %v", p.HP, p.Pos)
		}
	})
}

func TestCombatRules(t *testing.T) {
	t.Parallel()
	z := testZone(t, func(c *config.Game) {
		m := c.Monsters["thorn_boar"]
		m.HP, m.MoveSpeed = 100000, .001
		c.Monsters["thorn_boar"] = m
	})
	id, at := nearest(z, "thorn_boar")
	p, out := hero(z, 1, "warrior", at)
	hero(z, 2, "warrior", at)
	z.Attack(1, 2) // other players are not targets
	z.do(func() {
		if p.target != 0 {
			t.Error("a player could target another player")
		}
	})
	z.Attack(1, id)
	until(t, "the first swing", func() bool { return out.count("attack") > 0 })
	before, start := out.count("attack"), time.Now()
	for time.Since(start) < 2*time.Second { // spamming must not raise the attack rate
		z.Attack(1, id)
		time.Sleep(5 * time.Millisecond)
	}
	var mine int
	z.do(func() { mine = z.monsters[id].hurtBy[1] })
	swings := out.count("attack") - before // the boar strikes back too, at its own pace
	// the window is measured, not assumed: a busy runner runs the loop for longer
	// than the two seconds it asks for, and the server is right to use all of it
	elapsed := time.Since(start)
	limit := int(elapsed/(900*time.Millisecond)) + 1 + int(elapsed/(1400*time.Millisecond)) + 1 + 1
	if swings > limit || mine == 0 {
		t.Fatalf("%d swings in two seconds, limit %d, damage %d", swings, limit, mine)
	}
	z.Move(1, z.Map.Spawn) // walking away ends the fight
	z.do(func() {
		if p.target != 0 || len(p.path) == 0 {
			t.Error("moving should cancel the attack")
		}
	})
}

func TestMonsterGivesUpFarFromHome(t *testing.T) {
	t.Parallel()
	z := testZone(t, func(c *config.Game) {
		m := c.Monsters["thorn_boar"]
		m.HP, m.Leash, m.MoveSpeed = 100000, 2, 8
		c.Monsters["thorn_boar"] = m
	})
	id, at := nearest(z, "thorn_boar")
	_, out := hero(z, 1, "warrior", at)
	z.Attack(1, id)
	until(t, "a hit", func() bool { return out.count("attack") > 0 })
	z.Move(1, z.Map.Spawn)
	until(t, "the monster to go home healed", func() (ok bool) {
		z.do(func() { m := z.monsters[id]; ok = m.HP == m.MaxHP && m.target == 0 && m.Pos.dist(m.home) < .1 })
		return
	})
}

func TestZoneMovementIsAuthoritative(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	m, speed := z.Map, z.game.Classes["warrior"].MoveSpeed
	// a saved position inside a building falls back to the spawn point
	hero(z, 1, "warrior", Vec{14, 14})
	start := time.Now()
	for range 200 { // spamming requests must not make anyone faster
		z.Hurry(1, true)
		z.Move(1, Vec{m.Spawn.X - 8, m.Spawn.Y - 1})
	}
	z.Move(1, Vec{math.NaN(), 0})
	time.Sleep(300 * time.Millisecond)
	pos, ok := z.Leave(1)
	d, limit := pos.Pos.dist(m.Spawn), speed*time.Since(start).Seconds()+.01
	if !ok || d < .6 || d > limit {
		t.Fatalf("moved %.2f tiles, want between 0.6 and %.2f", d, limit)
	}
}

func TestStoppedZoneRefusesPlayers(t *testing.T) {
	t.Parallel()
	cfg, _ := config.Load("../../config/game.json")
	z, err := NewZone(shipped(t), cfg, func([]Snapshot) {})
	if err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithCancel(context.Background())
	go z.Run(ctx)
	cancel()
	<-z.stopped
	if z.Join(NewPlayer(protocol.Character{ID: 2}, Vec{}, cfg.Classes["mage"], &recorder{}, -1, -1)) {
		t.Fatal("a stopped zone accepted a player")
	}
}
