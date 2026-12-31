// Package royale runs Last Banner matches: a player leaves the city for a private copy
// of the map, and the account behind him is not touched from the drop to the result.
//
// The rule the package exists to keep: the character in the database is the original.
// The drop writes it once and refuses to drop if that write does not land; nothing
// writes it again while the match runs, not the zone's autosave, not a disconnect, not
// a restart; the result adds the prize in one transaction, and the player comes back
// from the row, not from the body he played.
package royale

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"fmt"
	"log/slog"
	"sync"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/database"
	"twinrealms/server/internal/protocol"
	"twinrealms/server/internal/world"
)

// Guest is a connected player as a match sees one.
type Guest interface {
	Character() int64
	Send(kind string, payload any)
	// Travel moves the player to another zone. ready is called in between, when no zone holds the player.
	Travel(to *world.Zone, ready func(*world.Player)) bool
	// Home takes the player out of the world when the match is over. Nothing is saved:
	// the character is read from the database again, like any other entry.
	Home()
}

// Store is the database work a match does: its row, and the prize each human is owed.
type Store interface {
	OpenMatch(ctx context.Context, m database.Match) error
	CloseMatch(ctx context.Context, id string, ended time.Time) error
	Settle(ctx context.Context, r database.Result, curve config.Combat, at time.Time) (paid bool, err error)
}

// Save writes a character and reports whether the row was written. A match refuses a
// drop whose save did not land, so it needs the answer, not only the error.
type Save func(ctx context.Context, s world.Snapshot) (bool, error)

// Match is one running match: a private copy of the map and everyone in it.
type Match struct {
	ID   string
	Mode string

	arena   *world.Arena
	stop    context.CancelFunc
	members map[int64]Guest // by character
	done    bool            // finished: nobody drops in and nobody rejoins
}

// Hall keeps the running matches and knows which character is in one.
type Hall struct {
	ctx   context.Context
	game  *config.Game
	arena *world.Map
	city  *world.Zone
	store Store
	save  Save

	mu      sync.Mutex
	matches map[string]*Match
	inside  map[int64]*Match // by character
}

// New opens the hall. ctx must outlive the sessions, like the zones do.
func New(ctx context.Context, game *config.Game, arena *world.Map, city *world.Zone, store Store, save Save) (*Hall, error) {
	if arena == nil || city == nil {
		return nil, fmt.Errorf("a match needs a map and a city")
	}
	return &Hall{ctx: ctx, game: game, arena: arena, city: city, store: store, save: save,
		matches: map[string]*Match{}, inside: map[int64]*Match{}}, nil
}

// newID names a match, so two servers, or two halls in one process, never make the same
// one: the id is the key of the match row and of every result under it.
func newID() string {
	var b [8]byte
	if _, err := rand.Read(b[:]); err != nil { // never on a healthy system
		return fmt.Sprintf("m%d", time.Now().UnixNano())
	}
	return "m" + hex.EncodeToString(b[:])
}

func say(g Guest, text string) { g.Send("chat", protocol.Chat{Channel: "system", Text: text}) }

// Zones lists the running arenas, so chat and guild news reach them too.
func (h *Hall) Zones() (out []*world.Zone) {
	h.mu.Lock()
	defer h.mu.Unlock()
	for _, m := range h.matches {
		out = append(out, m.arena.Zone())
	}
	return
}

// InMatch reports whether a character is in a match. A session that leaves the world
// asks this: inside a match the body stays where it is and nothing may be saved.
func (h *Hall) InMatch(character int64) bool {
	h.mu.Lock()
	defer h.mu.Unlock()
	_, ok := h.inside[character]
	return ok
}

// Start opens a match: its row, its arena and the goroutine that runs it. Nobody is in
// it yet; Drop brings the players in.
func (h *Hall) Start(mode string, humans, bots int) (id string, err error) {
	id = newID()
	if err := h.store.OpenMatch(h.ctx, database.Match{ID: id, Mode: mode, StartedAt: time.Now(), Humans: humans, Bots: bots}); err != nil {
		return "", err
	}
	m := &Match{ID: id, Mode: mode, members: map[int64]Guest{}}
	// The arena's own save is empty on purpose: this is one of the three paths that used
	// to write the account during a match. The prize is paid once, by the result.
	// Nothing directs the arena yet: the circle, the queue and the bots come later.
	m.arena = world.NewArena(h.arena, h.game, func([]world.Snapshot) {}, func(*world.Arena, time.Time) {})
	var ctx context.Context
	ctx, m.stop = context.WithCancel(h.ctx)
	h.mu.Lock()
	h.matches[id] = m
	h.mu.Unlock()
	go m.arena.Zone().Run(ctx)
	slog.Info("match started", "match", id, "mode", mode, "humans", humans, "bots", bots)
	return id, nil
}

// Drop moves a player from the city into a match. The account is written first, at the
// drop: the save has to land, or the player stays in the city with his character where
// it was. From here until the result, nothing writes the account again.
func (h *Hall) Drop(id string, g Guest) bool {
	h.mu.Lock()
	m, open := h.matches[id]
	open = open && !m.done
	h.mu.Unlock()
	if !open {
		return false
	}
	character := g.Character()
	at := h.city.Peek(character) // read while he is still in the city
	if at.CharacterID == 0 {
		say(g, "You have to be in the city to be dropped into a match.")
		return false
	}
	ok, err := h.save(h.ctx, at)
	switch {
	case err != nil:
		slog.Error("match drop: the character was not saved", "match", id, "character", character, "err", err)
	case !ok:
		slog.Error("match drop: a newer save is already stored", "match", id, "character", character)
	}
	if err != nil || !ok {
		say(g, "Your character could not be saved, so you were not dropped into the match.")
		return false
	}
	h.mu.Lock()
	m.members[character] = g
	h.inside[character] = m
	h.mu.Unlock()
	// Everyone lands at the map's spawn for now: the drop phase, and the choice of where
	// to land, are the mode's own work and come with the queue.
	spot := m.arena.Zone().Map.Spawn
	if !g.Travel(m.arena.Zone(), func(p *world.Player) { p.Visit(spot, &world.Home{Map: at.MapID, Pos: at.Pos}) }) {
		h.mu.Lock()
		delete(m.members, character)
		delete(h.inside, character)
		h.mu.Unlock()
		say(g, "The match did not take you. Try again.")
		return false
	}
	return true
}

// Rejoin hands a reconnecting player back to the body he left in a running match: no
// state is loaded and nothing is saved, the same player just gets a new connection. It
// reports the zone he is in and who he is; false means he is not in a match, and the
// session loads the character from the database as usual.
func (h *Hall) Rejoin(character int64, g Guest) (*world.Zone, protocol.Character, bool) {
	h.mu.Lock()
	m, open := h.inside[character]
	open = open && !m.done // a finished match holds nobody any more
	h.mu.Unlock()
	if !open {
		return nil, protocol.Character{}, false
	}
	info, ok := m.arena.Zone().Attach(character, g)
	if !ok { // the zone is gone and took the body with it
		return nil, protocol.Character{}, false
	}
	h.mu.Lock()
	m.members[character] = g
	h.mu.Unlock()
	slog.Info("returned to a match", "match", m.ID, "character", character)
	return m.arena.Zone(), info, true
}

// Finish ends a match: every result is written and paid once, and then the players leave
// the world. Their characters are read from the database again, so the prize is theirs
// and nothing they carried in the match comes with them.
func (h *Hall) Finish(id string, results []database.Result) error {
	h.mu.Lock()
	m := h.matches[id]
	if m != nil {
		m.done = true // from here nobody drops in and nobody rejoins
		delete(h.matches, id)
	}
	h.mu.Unlock()
	if m == nil {
		return fmt.Errorf("match %s is not running", id)
	}
	m.stop() // the arena stops, and the bodies in it stop with it
	var failed error
	at := time.Now() // the server's clock: the same one every other save stamps
	for _, r := range results {
		paid, err := h.store.Settle(h.ctx, r, h.game.Combat, at)
		switch {
		case err != nil:
			slog.Error("match result", "match", id, "character", r.CharacterID, "err", err)
			if failed == nil {
				failed = err
			}
		case !paid:
			slog.Info("match result was already paid", "match", id, "character", r.CharacterID)
		}
	}
	if err := h.store.CloseMatch(h.ctx, id, time.Now()); err != nil {
		slog.Error("close match", "match", id, "err", err)
		if failed == nil {
			failed = err
		}
	}
	h.mu.Lock()
	guests := make([]Guest, 0, len(m.members))
	for _, g := range m.members {
		guests = append(guests, g)
	}
	h.mu.Unlock()
	for _, g := range guests {
		g.Home() // still in the match, so the way out saves nothing
	}
	h.mu.Lock()
	for character := range m.members {
		delete(h.inside, character)
	}
	h.mu.Unlock()
	slog.Info("match finished", "match", id, "players", len(guests), "results", len(results))
	return failed
}
