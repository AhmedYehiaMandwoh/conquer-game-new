package world

import (
	"context"
	"fmt"
	"log/slog"
	"math"
	"math/rand/v2"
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
	Own         Belongings
	At          time.Time
}

func (z *Zone) snapshot(p *Player) Snapshot {
	s := Snapshot{p.Info.ID, z.Map.ID, p.Pos, p.Info.Level, p.XP, p.Points, p.Spent, p.HP, p.MP, p.Own.clone(), time.Now()}
	if p.air > 0 && len(p.path) > 0 {
		s.Pos = p.path[0] // never store a spot above a roof
	}
	if p.home != nil { // visiting an arena
		s.MapID, s.Pos = p.home.Map, p.home.Pos
		if !p.alive() {
			s.HP, s.MP = p.MaxHP, p.MaxMP
		}
		return s
	}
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
	dice     *rand.Rand // pinned by a test, nil in a real zone
	npcs     map[int64]*npc
	drops    map[int64]*drop
	lastID   int64 // monsters and townsfolk use negative ids
	lastDrop int64
	lastMark int64               // warnings of blows that have not landed yet
	copies   []copyBlow          // the copies' blows that have not landed yet
	strikes  []strikeRound       // the rest of every run of blows
	direct   func(now time.Time) // steers an arena, nil in the open world
}

func NewZone(m *Map, game *config.Game, onSave func([]Snapshot)) (*Zone, error) {
	for _, s := range m.spawns {
		if _, ok := game.Monsters[s.Monster]; !ok || s.Count <= 0 || !m.Walkable(s.X, s.Y) {
			return nil, fmt.Errorf("map %s: bad monster spawn %+v", m.ID, s)
		}
	}
	z := newZone(m, game, onSave)
	z.populate()
	return z, z.settleTown()
}

func newZone(m *Map, game *config.Game, onSave func([]Snapshot)) *Zone {
	return &Zone{Map: m, game: game, onSave: onSave, inbox: make(chan func(), 256), stopped: make(chan struct{}),
		players: map[int64]*Player{}, monsters: map[int64]*monster{}, npcs: map[int64]*npc{}, drops: map[int64]*drop{}}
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
	for _, n := range z.npcs {
		n.advance(dt)
		z.stroll(n, now)
	}
	z.sweepDrops(now)
	z.landCopies(now)
	z.landStrikes(now)
	for _, p := range z.players {
		moving := len(p.path) > 0
		p.advance(dt)
		z.land(p, now)
		z.leapWaiting(p, now)
		z.tire(p, moving, dt, now)
		z.expire(p, now)
		z.fight(&p.unit, now)
		z.slamLanding(p, now)
		z.run(p, now)
		z.regenerate(p, now)
		z.nourish(p, now)
	}
	if z.direct != nil {
		z.direct(now)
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
// PinDice gives every unit in this zone a source of its own, so a fight can be replayed exactly.
// Nothing in the game calls it: a real zone rolls on the global source, which is unpredictable.
// Call it before the zone runs; units that join afterwards take the same source.
func (z *Zone) PinDice(r *rand.Rand) {
	z.dice = r
	for _, p := range z.players {
		p.roll = r
	}
	for _, m := range z.monsters {
		m.roll = r
	}
	for _, n := range z.npcs {
		n.roll = r
	}
}

func (z *Zone) Join(p *Player) bool {
	return z.do(func() {
		p.roll = z.dice
		if !z.Map.Walkable(p.Pos.X, p.Pos.Y) {
			p.Pos = z.Map.Spawn
		}
		p.breath = z.game.Movement.Stamina.Max
		p.derive(z.game)
		p.Own.collectOwed(&z.game.Content)
		z.players[p.Info.ID] = p
		z.welcome(p)
		p.resume(time.Now())
		z.broadcast(p.Info.ID, "spawn", p.entity())
	})
}

// welcome tells one client where it is: the map, everyone in it, and the player's state.
// Only the zone goroutine may call it.
func (z *Zone) welcome(p *Player) {
	msg := protocol.WorldEnter{SelfID: p.Info.ID, Stats: p.stats(&z.game.Combat), Map: z.Map,
		Bag: p.Own.view(), Quests: p.Own.quests(), Catalog: z.game.Content.Catalog(&z.game.Combat)}
	for _, n := range z.npcs {
		msg.Entities = append(msg.Entities, n.entity())
	}
	for _, d := range z.drops {
		msg.Drops = append(msg.Drops, d.wire())
	}
	for _, m := range z.monsters {
		if m.alive() {
			msg.Entities = append(msg.Entities, m.entity())
		}
	}
	for _, o := range z.players {
		msg.Entities = append(msg.Entities, o.entity())
	}
	p.Out.Send("world_enter", msg)
	if z.game.Movement.Stamina.Enabled {
		z.showBreath(p, time.Now())
	}
}

// Attach gives a player who is still in this zone a new connection, and tells that
// client where it is. Nothing else about the player changes: no state is loaded, no
// spawn is announced to anyone else, because the body never left. This is how a match
// hands a body back to the session that reconnected to it.
// It reports the player, or false when the zone no longer holds them.
func (z *Zone) Attach(id int64, out Sender) (info protocol.Character, ok bool) {
	z.do(func() {
		p := z.players[id]
		if p == nil {
			return
		}
		p.Out = out // read by this goroutine on every broadcast: it may only change here
		info, ok = p.Info, true
		z.welcome(p)
		p.resume(time.Now())
	})
	return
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
		if p.air > 0 {
			p.then = &to
			return
		}
		z.cancelSlam(p)                                             // walking away from a wind-up takes it back
		p.target, p.queued, p.errand, p.want = 0, "", errand{}, nil // another order forgets the jump
		z.walk(&p.unit, to)
	})
}

func (z *Zone) Count() (n int) {
	z.do(func() { n = len(z.players) })
	return
}
