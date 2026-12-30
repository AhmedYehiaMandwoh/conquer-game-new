package world

import (
	"context"
	"fmt"
	"log/slog"
	"math"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
)

// Sender delivers frames to one client. It must never block.
type Sender interface {
	Send(kind string, payload any)
}

// Snapshot is what gets persisted about a character.
type Snapshot struct {
	CharacterID int64
	MapID       string
	Pos         Vec
	Level, XP   int
	Points      int
	Spent       config.Attributes
	HP, MP      int
	At          time.Time
}

func (z *Zone) snapshot(p *Player) Snapshot {
	s := Snapshot{p.Info.ID, z.Map.ID, p.Pos, p.Info.Level, p.XP, p.Points, p.Spent, p.HP, p.MP, time.Now()}
	if !p.alive() { // leaving while fallen counts as reviving
		s.Pos, s.HP, s.MP = z.Map.Spawn, p.MaxHP, p.MaxMP
	}
	return s
}

// Zone runs one map. Only its goroutine touches players and monsters.
type Zone struct {
	Map      *Map
	game     *config.Game
	onSave   func([]Snapshot)
	inbox    chan func()
	stopped  chan struct{}
	players  map[int64]*Player
	monsters map[int64]*monster
	lastID   int64 // monsters use negative ids
}

func NewZone(m *Map, game *config.Game, onSave func([]Snapshot)) (*Zone, error) {
	for _, s := range m.spawns {
		if _, ok := game.Monsters[s.Monster]; !ok || s.Count <= 0 || !m.Walkable(s.X, s.Y) {
			return nil, fmt.Errorf("map %s: bad monster spawn %+v", m.ID, s)
		}
	}
	z := &Zone{Map: m, game: game, onSave: onSave, inbox: make(chan func(), 256), stopped: make(chan struct{}),
		players: map[int64]*Player{}, monsters: map[int64]*monster{}}
	z.populate()
	return z, nil
}

func (z *Zone) Run(ctx context.Context) {
	defer close(z.stopped)
	tick, save := time.NewTicker(time.Duration(z.game.TickMS)*time.Millisecond), time.NewTicker(time.Duration(z.game.AutosaveSeconds)*time.Second)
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
			var all []Snapshot
			for _, p := range z.players {
				all = append(all, z.snapshot(p))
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
	for _, m := range z.monsters {
		m.advance(dt)
		z.think(m, now)
	}
	for _, p := range z.players {
		p.advance(dt)
		z.fight(&p.unit, now)
		z.regenerate(p, now)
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
		p.derive(&z.game.Combat)
		z.players[id] = p
		msg := protocol.WorldEnter{SelfID: id, Stats: p.stats(&z.game.Combat), Map: z.Map}
		for _, m := range z.monsters {
			if m.alive() {
				msg.Entities = append(msg.Entities, m.entity())
			}
		}
		for _, o := range z.players {
			msg.Entities = append(msg.Entities, o.entity())
		}
		p.Out.Send("world_enter", msg)
		z.broadcast(id, "spawn", p.entity())
	})
}

// Leave removes a player and returns the final state.
func (z *Zone) Leave(id int64) (s Snapshot, ok bool) {
	z.do(func() {
		p := z.players[id]
		if p == nil {
			return
		}
		delete(z.players, id)
		s, ok = z.snapshot(p), true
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
		if p == nil || !p.alive() {
			return
		}
		p.target = 0
		z.walk(&p.unit, to)
	})
}

func (z *Zone) Count() (n int) {
	z.do(func() { n = len(z.players) })
	return
}
