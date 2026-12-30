package world

import (
	"context"
	"log/slog"
	"math"
	"time"

	"twinrealms/server/internal/protocol"
)

// Sender delivers frames to one client. It must never block.
type Sender interface {
	Send(kind string, payload any)
}

type Player struct {
	Info   protocol.Character
	Pos    Vec
	Speed  float64 // tiles per second, always set by the server
	HP, MP int
	Out    Sender

	path []Vec
}

func (p *Player) entity() protocol.Entity {
	e := protocol.Entity{Character: p.Info, X: p.Pos.X, Y: p.Pos.Y, Speed: p.Speed}
	if len(p.path) > 0 {
		e.Path = p.wire()
	}
	return e
}

func (p *Player) wire() []protocol.Point {
	out := []protocol.Point{{p.Pos.X, p.Pos.Y}}
	for _, v := range p.path {
		out = append(out, protocol.Point{v.X, v.Y})
	}
	return out
}

func (p *Player) advance(dt float64) {
	left := p.Speed * dt
	for left > 0 && len(p.path) > 0 {
		next := p.path[0]
		d := p.Pos.dist(next)
		if d <= left {
			p.Pos, p.path, left = next, p.path[1:], left-d
			continue
		}
		p.Pos.X += (next.X - p.Pos.X) / d * left
		p.Pos.Y += (next.Y - p.Pos.Y) / d * left
		left = 0
	}
}

// Position is a snapshot for persistence.
type Position struct {
	CharacterID int64
	MapID       string
	Pos         Vec
	At          time.Time
}

// Zone runs one map. Only its goroutine touches players.
type Zone struct {
	Map     *Map
	tick    time.Duration
	save    time.Duration
	onSave  func([]Position)
	inbox   chan func()
	stopped chan struct{}
	players map[int64]*Player
}

func NewZone(m *Map, tick, save time.Duration, onSave func([]Position)) *Zone {
	return &Zone{Map: m, tick: tick, save: save, onSave: onSave,
		inbox: make(chan func(), 256), stopped: make(chan struct{}), players: map[int64]*Player{}}
}

func (z *Zone) Run(ctx context.Context) {
	defer close(z.stopped)
	tick, save := time.NewTicker(z.tick), time.NewTicker(z.save)
	defer tick.Stop()
	defer save.Stop()
	last := time.Now()
	for {
		select {
		case <-ctx.Done():
			return
		case f := <-z.inbox:
			z.step(&last)
			f()
		case <-tick.C:
			z.step(&last)
		case <-save.C:
			if len(z.players) == 0 {
				continue
			}
			var all []Position
			for id, p := range z.players {
				all = append(all, Position{id, z.Map.ID, p.Pos, time.Now()})
			}
			go z.onSave(all)
		}
	}
}

// step advances by real elapsed time, so a late tick never slows players down.
func (z *Zone) step(last *time.Time) {
	now := time.Now()
	dt := now.Sub(*last).Seconds()
	*last = now
	if dt > 1 {
		slog.Warn("zone fell behind", "map", z.Map.ID, "seconds", dt)
	}
	for _, p := range z.players {
		p.advance(dt)
	}
}

// do runs f on the zone goroutine and waits. It reports false once the zone stopped.
func (z *Zone) do(f func()) bool {
	done := make(chan struct{})
	select {
	case z.inbox <- func() { f(); close(done) }:
	case <-z.stopped:
		return false
	}
	select {
	case <-done:
		return true
	case <-z.stopped:
		return false
	}
}

func (z *Zone) broadcast(except int64, kind string, payload any) {
	for id, p := range z.players {
		if id != except {
			p.Out.Send(kind, payload)
		}
	}
}

// Join places a player, falling back to the spawn point if the saved spot is unusable.
func (z *Zone) Join(p *Player) bool {
	return z.do(func() {
		if !z.Map.Walkable(p.Pos.X, p.Pos.Y) {
			p.Pos = z.Map.Spawn
		}
		id := p.Info.ID
		z.players[id] = p
		msg := protocol.WorldEnter{SelfID: id, HP: p.HP, MP: p.MP, Map: z.Map}
		for _, o := range z.players {
			msg.Entities = append(msg.Entities, o.entity())
		}
		p.Out.Send("world_enter", msg)
		z.broadcast(id, "spawn", p.entity())
	})
}

// Leave removes a player and returns the final position.
func (z *Zone) Leave(id int64) (pos Position, ok bool) {
	z.do(func() {
		p := z.players[id]
		if p == nil {
			return
		}
		delete(z.players, id)
		pos, ok = Position{id, z.Map.ID, p.Pos, time.Now()}, true
		z.broadcast(id, "despawn", protocol.Despawn{ID: id})
	})
	return
}

// Move handles a click. The client only names a destination; the route, speed
// and every intermediate position are computed here.
func (z *Zone) Move(id int64, to Vec) {
	if math.IsNaN(to.X) || math.IsNaN(to.Y) {
		return
	}
	to.X = min(max(to.X, 0), float64(z.Map.Width)-.01)
	to.Y = min(max(to.Y, 0), float64(z.Map.Height)-.01)
	z.do(func() {
		p := z.players[id]
		if p == nil {
			return
		}
		route := z.Map.FindPath(p.Pos, to)
		if route == nil && len(p.path) == 0 {
			return
		}
		p.path = route
		z.broadcast(0, "move", protocol.Move{ID: id, Speed: p.Speed, Path: p.wire()})
	})
}

func (z *Zone) Count() (n int) {
	z.do(func() { n = len(z.players) })
	return
}
