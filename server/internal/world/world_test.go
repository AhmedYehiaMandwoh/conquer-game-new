package world

import (
	"context"
	"math"
	"math/rand"
	"sync"
	"testing"
	"time"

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
	m := shipped(t)
	path := m.FindPath(Vec{17.5, 21.5}, Vec{24.5, 21.5})
	if len(path) < 2 || path[len(path)-1] != (Vec{24.5, 21.5}) {
		t.Fatalf("expected a detour ending at the goal, got %v", path)
	}
	// clicking the pond itself walks to its edge
	if p := m.FindPath(Vec{17.5, 21.5}, Vec{21, 21}); len(p) == 0 || !m.Walkable(p[len(p)-1].X, p[len(p)-1].Y) {
		t.Fatalf("blocked goal should lead to the nearest open tile, got %v", p)
	}
}

type recorder struct {
	mu   sync.Mutex
	seen []string
}

func (r *recorder) Send(kind string, _ any) {
	r.mu.Lock()
	r.seen = append(r.seen, kind)
	r.mu.Unlock()
}

func TestZoneMovementIsAuthoritative(t *testing.T) {
	m := shipped(t)
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	z := NewZone(m, 20*time.Millisecond, time.Hour, func([]Position) {})
	go z.Run(ctx)
	out := &recorder{}
	// a saved position inside a building falls back to the spawn point
	z.Join(&Player{Info: protocol.Character{ID: 1}, Pos: Vec{21, 21}, Speed: 4, Out: out})
	start := time.Now()
	for range 200 { // spamming requests must not make anyone faster
		z.Move(1, Vec{m.Spawn.X + 8, m.Spawn.Y})
	}
	z.Move(1, Vec{math.NaN(), 0})
	time.Sleep(300 * time.Millisecond)
	pos, ok := z.Leave(1)
	d, limit := pos.Pos.dist(m.Spawn), 4*time.Since(start).Seconds()+.01
	if !ok || d < .6 || d > limit {
		t.Fatalf("moved %.2f tiles, want between 0.6 and %.2f", d, limit)
	}
	cancel()
	<-z.stopped
	if z.Join(&Player{Info: protocol.Character{ID: 2}, Out: out}) {
		t.Fatal("a stopped zone accepted a player")
	}
}
