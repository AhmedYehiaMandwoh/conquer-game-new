package trial

import (
	"context"
	"fmt"
	"log/slog"
	"maps"
	"math/rand/v2"
	"slices"
	"sync"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
	"twinrealms/server/internal/world"
)

// Guest is a connected player as the hall sees one.
type Guest interface {
	Character() int64
	Name() string
	Send(kind string, payload any)
	// Travel moves the player to another zone. ready is called in between, when no zone holds the player.
	Travel(to *world.Zone, ready func(*world.Player)) bool
	// Level is 0 when the player is not in the world.
	Level() int
}

// PartyView is the party a guest belongs to, as the hall sees it: the members
// that are online, the leader first.
type PartyView struct {
	ID      string
	Leader  int64
	Members []Guest
}

// Roster is a guest that belongs to a party. The hall asks it rather than
// keeping a second list of its own, so a party is one group everywhere.
type Roster interface {
	Party() (PartyView, bool)
}

// group waits in the city for a leader to start. The first member leads.
type group struct {
	id     string
	from   string // the run these players want to repeat
	guests []Guest
}

// Hall keeps every open group and every running instance.
type Hall struct {
	// pinDice, when a test sets it, gives every run and every arena a source of their own.
	pinDice func() *rand.Rand
	cfg     *Config
	game    *config.Game
	court   *world.Map
	city    *world.Zone
	onSave  func([]world.Snapshot)
	ctx     context.Context

	mu     sync.Mutex
	last   int
	groups map[string]*group
	runs   map[string]*Run
	inside map[int64]*Run   // by character
	guests map[int64]Guest  // of the running instances
	recent map[int64]string // the last run of a character

	observe func(*Run, []world.Fighter) // tests watch the arena through this
}

// New opens the hall. ctx must outlive the sessions, like the zones do.
func New(ctx context.Context, cfg *Config, game *config.Game, court *world.Map, city *world.Zone, onSave func([]world.Snapshot)) (*Hall, error) {
	if court == nil || city == nil {
		return nil, fmt.Errorf("the trial needs the maps %s and %s", cfg.Map, cfg.City)
	}
	return &Hall{cfg: cfg, game: game, court: court, city: city, onSave: onSave, ctx: ctx, groups: map[string]*group{},
		runs: map[string]*Run{}, inside: map[int64]*Run{}, guests: map[int64]Guest{}, recent: map[int64]string{}}, nil
}

// Zones lists the running instances, so chat and guild news reach them too.
func (h *Hall) Zones() (out []*world.Zone) {
	h.mu.Lock()
	defer h.mu.Unlock()
	for _, r := range h.runs {
		out = append(out, r.arena.Zone())
	}
	return
}

func say(g Guest, text string) { g.Send("chat", protocol.Chat{Channel: "system", Text: text}) }

// roster reads the party of a guest. It is called before the hall takes its
// own lock, because the guest answers from the session registry.
func (h *Hall) roster(g Guest) (PartyView, bool) {
	if r, ok := g.(Roster); ok {
		return r.Party()
	}
	return PartyView{}, false
}

// Handle answers one request. It runs on the guest's own goroutine.
func (h *Hall) Handle(g Guest, q protocol.TrialRequest) {
	id := g.Character()
	party, inParty := h.roster(g)
	h.mu.Lock()
	run := h.inside[id]
	h.mu.Unlock()
	if q.Action == "home" {
		if run != nil {
			h.home(run, id)
		}
		return
	}
	if run != nil {
		return
	}
	if q.Action == "leave" {
		h.quit(id)
		h.board(g)
		return
	}
	if !h.city.Near(id, "trial") {
		if q.Action != "board" {
			say(g, "Speak to the Warden beside the portal first.")
		}
		return
	}
	if inParty && (q.Action == "create" || q.Action == "join" || q.Action == "retry" || q.Action == "solo") {
		say(g, map[string]string{
			"create": "Your party is your group. Its leader starts the trial.",
			"join":   "Your party is your group. Its leader starts the trial.",
			"retry":  "Your party is your group. Its leader starts the trial.",
			"solo":   "Leave your party to fight alone.",
		}[q.Action])
		h.board(g)
		return
	}
	switch q.Action {
	case "board": // open windows ask again and again: answer only the one who asked
		h.board(g)
		return
	case "solo":
		h.quit(id)
		h.start([]Guest{g}, true)
		return
	case "create":
		h.quit(id)
		h.mu.Lock()
		h.open(g, "")
		h.mu.Unlock()
	case "retry":
		h.quit(id)
		h.mu.Lock()
		from := h.recent[id]
		joined := false
		for _, o := range h.groups { // companions meet in the same group again
			if from != "" && o.from == from && len(o.guests) < h.cfg.Party {
				o.guests, joined = append(o.guests, g), true
				break
			}
		}
		if !joined {
			h.open(g, from)
		}
		h.mu.Unlock()
	case "join":
		h.quit(id)
		h.mu.Lock()
		o := h.groups[q.ID]
		full := false
		if o != nil {
			if len(o.guests) < h.cfg.Party {
				o.guests = append(o.guests, g)
			} else {
				full = true
			}
		}
		h.mu.Unlock()
		switch {
		case o == nil:
			say(g, "That group has already left.")
		case full:
			say(g, "That group is full.")
		}
	case "start":
		if inParty {
			h.startParty(g, party)
			return
		}
		h.mu.Lock()
		o := h.groupOf(id)
		if o == nil || o.guests[0].Character() != id {
			h.mu.Unlock()
			return
		}
		if len(o.guests) < 2 {
			h.mu.Unlock()
			say(g, "Wait for a companion, or choose Solo.")
			return
		}
		delete(h.groups, o.id)
		h.mu.Unlock()
		h.start(o.guests, false)
		h.refresh()
		return
	}
	h.refresh(g)
}

// open starts a new group. The caller holds the lock.
func (h *Hall) open(g Guest, from string) {
	h.last++
	o := &group{id: fmt.Sprintf("g%d", h.last), from: from, guests: []Guest{g}}
	h.groups[o.id] = o
}

func (h *Hall) groupOf(id int64) *group {
	for _, o := range h.groups {
		if slices.ContainsFunc(o.guests, func(g Guest) bool { return g.Character() == id }) {
			return o
		}
	}
	return nil
}

// quit takes a player out of a waiting group.
func (h *Hall) quit(id int64) {
	h.mu.Lock()
	o := h.groupOf(id)
	if o != nil {
		o.guests = slices.DeleteFunc(slices.Clone(o.guests), func(g Guest) bool { return g.Character() == id })
		if len(o.guests) == 0 {
			delete(h.groups, o.id)
		}
	}
	h.mu.Unlock()
	if o != nil {
		h.refresh()
	}
}

// Drop forgets a player who left the world.
func (h *Hall) Drop(id int64) {
	h.quit(id)
	h.mu.Lock()
	delete(h.inside, id)
	delete(h.guests, id)
	delete(h.recent, id)
	h.mu.Unlock()
}

// refresh sends the board to everyone in a group and to those who asked.
func (h *Hall) refresh(also ...Guest) {
	h.mu.Lock()
	seen := map[int64]Guest{}
	for _, o := range h.groups {
		for _, g := range o.guests {
			seen[g.Character()] = g
		}
	}
	h.mu.Unlock()
	for _, g := range also {
		seen[g.Character()] = g
	}
	for _, g := range seen {
		h.board(g)
	}
}

func (h *Hall) board(g Guest) {
	id, level := g.Character(), g.Level()
	party, inParty := h.roster(g)
	main, _ := h.cfg.prize(max(1, level), true, level)
	b := protocol.TrialBoard{Minutes: h.cfg.Minutes, Party: h.cfg.Party, Level: level, Gold: main.Gold, XP: main.XP, Items: wire(main.Items),
		MentorGap: h.cfg.Mentor.Gap, MentorNovice: h.cfg.Mentor.Novice, Groups: []protocol.TrialGroup{}}
	h.mu.Lock()
	groups := map[string][]Guest{}
	for name, o := range h.groups {
		groups[name] = slices.Clone(o.guests)
	}
	h.mu.Unlock()
	for _, name := range slices.Sorted(maps.Keys(groups)) {
		o := protocol.TrialGroup{ID: name}
		for _, m := range groups[name] {
			o.Members = append(o.Members, protocol.TrialMember{ID: m.Character(), Name: m.Name(), Level: m.Level()})
			if m.Character() == id {
				b.Mine = name
			}
		}
		b.Groups = append(b.Groups, o)
	}
	if inParty {
		// a party is already a group: it heads the board and cannot be joined
		o := protocol.TrialGroup{ID: party.ID}
		for _, m := range party.Members {
			o.Members = append(o.Members, protocol.TrialMember{ID: m.Character(), Name: m.Name(), Level: m.Level()})
		}
		b.Mine = party.ID
		b.Groups = append([]protocol.TrialGroup{o}, b.Groups...)
	}
	g.Send("trial_board", b)
}

// start opens an instance and brings the players in.
func (h *Hall) start(guests []Guest, solo bool) {
	ctx, cancel := context.WithCancel(h.ctx)
	h.mu.Lock()
	h.last++
	r := &Run{ID: fmt.Sprintf("t%d-%d", time.Now().Unix(), h.last), Solo: solo, cfg: h.cfg, hall: h, stop: cancel, expect: len(guests), state: Lobby,
		party: map[int64]*member{}, foes: map[int64]*foe{}, leaving: map[int64]bool{},
		dice: rand.New(rand.NewPCG(uint64(time.Now().UnixNano()), uint64(h.last)))}
	if h.pinDice != nil { // a test holds the dice, so the same fight gives the same numbers
		r.dice = h.pinDice()
	}
	r.arena = world.NewArena(h.court, h.game, h.onSave, r.step)
	if h.pinDice != nil {
		r.arena.Zone().PinDice(h.pinDice())
	}
	h.runs[r.ID] = r
	h.mu.Unlock()
	go r.arena.Zone().Run(ctx)
	came := 0
	for i, g := range guests {
		id, at := g.Character(), h.court.Spawn
		at.X += float64(i) * 1.5
		h.mu.Lock()
		h.inside[id], h.guests[id], h.recent[id] = r, g, r.ID
		h.mu.Unlock()
		if g.Travel(r.arena.Zone(), func(p *world.Player) { p.Visit(at, &world.Home{Map: h.cfg.City, Pos: h.beside(i)}) }) {
			came++
			continue
		}
		h.mu.Lock()
		if h.inside[id] == r {
			delete(h.inside, id)
			delete(h.guests, id)
		}
		h.mu.Unlock()
	}
	slog.Info("trial started", "instance", r.ID, "players", came)
}

// startParty opens an instance for a whole party. Only its leader may start
// one, and only the members standing in the city come along; the rest are
// named so nobody wonders where they went.
func (h *Hall) startParty(g Guest, v PartyView) {
	if v.Leader != g.Character() {
		say(g, "Only the party leader can start the trial.")
		return
	}
	var guests []Guest
	var away []string
	for _, m := range v.Members {
		if _, level := h.city.Member(m.Character()); level > 0 {
			guests = append(guests, m)
			continue
		}
		away = append(away, m.Name())
	}
	for _, name := range away {
		say(g, name+" is away and stays behind.")
	}
	switch {
	case len(guests) > h.cfg.Party:
		say(g, fmt.Sprintf("The trial takes at most %d players; your party has %d.", h.cfg.Party, len(guests)))
		return
	case len(guests) < 2:
		say(g, "Wait for a companion, or choose Solo.")
		return
	}
	h.start(guests, false)
	h.refresh()
}

// beside is a free spot in front of the keeper.
func (h *Hall) beside(i int) world.Vec {
	k := h.cfg.keeperAt
	for _, d := range [][2]float64{{-1.7, 1.5}, {-2.9, 0.4}, {-1, 2.7}, {-1.6, 0}, {-1.6, -1.4}, {-3, 0}} {
		if p := (world.Vec{X: k.X + d[0], Y: k.Y + d[1]}); h.city.Map.Landable(p) {
			if i--; i < 0 {
				return p
			}
		}
	}
	return h.city.Map.Spawn
}

// home brings a player back to the city, rested.
func (h *Hall) home(r *Run, id int64) {
	h.mu.Lock()
	g := h.guests[id]
	if h.inside[id] != r || g == nil {
		h.mu.Unlock()
		return
	}
	delete(h.inside, id)
	delete(h.guests, id)
	h.mu.Unlock()
	g.Travel(h.city, func(p *world.Player) { p.Visit(h.beside(int(id%3)), nil) })
}

// closed ends an empty instance.
func (h *Hall) closed(r *Run, at State) {
	h.mu.Lock()
	_, open := h.runs[r.ID]
	delete(h.runs, r.ID)
	h.mu.Unlock()
	if open {
		r.stop()
		slog.Info("trial closed", "instance", r.ID, "state", at)
	}
}
