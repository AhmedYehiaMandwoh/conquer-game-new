package trial

import (
	"context"
	"fmt"
	"math"
	"math/rand/v2"
	"slices"
	"sync"
	"testing"
	"testing/synctest"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
	"twinrealms/server/internal/world"
)

// guest plays for a character: it only knows what the server sent and only sends what a client could.
type guest struct {
	id    int64
	name  string
	class string
	level int
	idle  bool       // stands there and takes it
	alert float64    // part of the marks it reacts to
	dice  *rand.Rand // the marks it reacts to: one goroutine's dice, seeded from its number
	moves *rand.Rand // how it dodges and drinks: the other goroutine's, seeded from its number

	mu      sync.Mutex
	zone    *world.Zone
	seen    map[string]int
	marks   map[int64]protocol.TrialMark
	due     map[int64]time.Time
	state   protocol.Trial
	board   protocol.TrialBoard
	over    []protocol.TrialOver
	hp, max int
	hits    int
	drunk   int
}

func (g *guest) Character() int64 { return g.id }
func (g *guest) Name() string     { return g.name }

func (g *guest) at() *world.Zone {
	g.mu.Lock()
	defer g.mu.Unlock()
	return g.zone
}

func (g *guest) Level() int {
	z := g.at()
	if z == nil {
		return 0
	}
	_, l := z.Member(g.id)
	return l
}

func (g *guest) Travel(to *world.Zone, ready func(*world.Player)) bool {
	z := g.at()
	if z == nil || z == to {
		return false
	}
	p := z.Take(g.id)
	if p == nil {
		return false
	}
	ready(p)
	ok := to.Join(p)
	g.mu.Lock()
	g.zone = to
	g.mu.Unlock()
	return ok
}

func (g *guest) Send(kind string, v any) {
	g.mu.Lock()
	defer g.mu.Unlock()
	g.seen[kind]++
	switch m := v.(type) {
	case protocol.TrialMark:
		if g.dice.Float64() < g.alert {
			g.marks[m.ID], g.due[m.ID] = m, time.Now().Add(time.Duration(m.MS)*time.Millisecond)
		}
	case protocol.TrialBlow:
		for _, h := range m.Hits {
			if h.ID == g.id {
				g.hits++
			}
		}
	case protocol.Trial:
		g.state = m
	case protocol.TrialBoard:
		g.board = m
	case protocol.TrialOver:
		g.over = append(g.over, m)
	case protocol.Stats:
		g.hp, g.max = m.HP, m.MaxHP
	case protocol.Health:
		if m.ID == g.id {
			g.hp, g.max = m.HP, m.MaxHP
		}
	case protocol.Attack:
		if m.Target == g.id {
			g.hp = m.HP
		}
	}
}

// place is a running hall inside a bubble of artificial time.
type place struct {
	hall  *Hall
	game  *config.Game
	city  *world.Zone
	stop  func()
	ctx   context.Context
	mu    sync.Mutex
	at    map[int64]world.Fighter
	foes  map[string]map[int64]world.Foe // by instance
	saved []world.Snapshot
}

func open(t *testing.T, tune func(*Config)) *place {
	t.Helper()
	game, err := config.Load("../../config/game.json")
	if err != nil {
		t.Fatal(err)
	}
	cfg, err := Load("../../config/trial.json", game)
	if err != nil {
		t.Fatal(err)
	}
	if tune != nil {
		tune(cfg)
	}
	maps, err := world.LoadMaps("../../../shared")
	if err != nil {
		t.Fatal(err)
	}
	p := &place{game: game, at: map[int64]world.Fighter{}, foes: map[string]map[int64]world.Foe{}}
	save := func(s []world.Snapshot) { p.mu.Lock(); p.saved = append(p.saved, s...); p.mu.Unlock() }
	if p.city, err = world.NewZone(maps[cfg.City], game, save); err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithCancel(context.Background())
	p.stop, p.ctx = func() { cancel(); time.Sleep(time.Second) }, ctx // artificial time for everyone to leave
	go p.city.Run(ctx)
	if p.hall, err = New(ctx, cfg, game, maps[cfg.Map], p.city, save); err != nil {
		t.Fatal(err)
	}
	p.hall.pinDice = func() *rand.Rand { return rand.New(rand.NewPCG(7, 11)) }
	p.hall.observe = func(r *Run, all []world.Fighter) {
		p.mu.Lock()
		defer p.mu.Unlock()
		for _, f := range all {
			p.at[f.ID] = f
		}
		here := map[int64]world.Foe{}
		for id := range r.foes {
			if f, ok := r.arena.Foe(id); ok {
				here[id] = f
			}
		}
		p.foes[r.ID] = here
	}
	return p
}

// arrive puts a character with gear that fits its level next to the keeper.
func (p *place) arrive(t *testing.T, id int64, class string, level int) *guest {
	t.Helper()
	g := &guest{id: id, name: fmt.Sprintf("P%d", id), class: class, level: level, alert: .75, seen: map[string]int{}, marks: map[int64]protocol.TrialMark{}, due: map[int64]time.Time{},
		dice: rand.New(rand.NewPCG(uint64(id), 13)), moves: rand.New(rand.NewPCG(uint64(id), 29))}
	w := world.NewPlayer(protocol.Character{ID: id, Name: g.name, Class: class, Level: level}, p.hall.beside(0), p.game.Classes[class], g, -1, -1)
	own, err := world.Restore(p.game, class, 0, nil)
	if err != nil {
		t.Fatal(err)
	}
	for name, i := range p.game.Content.Items {
		if i.Slot == "potion" || i.Slot == "material" || i.Level > level || (len(i.Classes) > 0 && !slices.Contains(i.Classes, class)) {
			continue
		}
		if old := own.Gear[i.Slot]; level > 1 && (old == "" || p.game.Content.Items[old].Price < i.Price) {
			own.Gear[i.Slot] = name
		}
	}
	if level >= 6 {
		own.Bag[2] = world.Slot{Item: "potion_hp2", N: 5}
	}
	w.Own = own
	// most points into damage, the rest into health
	n := (level - 1) * p.game.Combat.PointsPerLevel
	*w.Spent.Ref(p.game.Classes[class].Power) = n * 2 / 3
	w.Spent.Vitality = n - n*2/3
	if !p.city.Join(w) {
		t.Fatal("could not join")
	}
	g.zone = p.city
	return g
}

func (g *guest) reading() (protocol.Trial, []protocol.TrialOver) {
	g.mu.Lock()
	defer g.mu.Unlock()
	return g.state, slices.Clone(g.over)
}

func inside(m protocol.TrialMark, x, y float64) bool {
	dx, dy := x-m.At[0], y-m.At[1]
	along, off, far := dx*m.Dir[0]+dy*m.Dir[1], math.Abs(dx*m.Dir[1]-dy*m.Dir[0]), math.Hypot(dx, dy)
	switch m.Kind {
	case "circle":
		return far <= m.Radius+.2
	case "cone":
		return far <= m.Radius+.2 && (far < .3 || along/far >= math.Cos((m.Angle/2+5)*math.Pi/180))
	}
	return along > -.5 && along < m.Radius+.5 && off < m.Width/2+.2
}

// play takes decisions four times a second until the run is over.
func (p *place) play(g *guest) {
	var target int64
	for {
		time.Sleep(250 * time.Millisecond)
		state, over := g.reading()
		if len(over) > 0 || p.ctx.Err() != nil {
			return
		}
		z := g.at()
		if z == p.city || g.idle {
			continue
		}
		p.mu.Lock()
		me, foes := p.at[g.id], p.foes[state.Run]
		p.mu.Unlock()
		if !me.Alive || me.Flying {
			continue
		}
		danger := false
		g.mu.Lock()
		hp, top := g.hp, g.max
		for id, m := range g.marks {
			if time.Now().After(g.due[id]) {
				delete(g.marks, id)
			} else if inside(m, me.Pos.X, me.Pos.Y) {
				danger = true
			}
		}
		g.mu.Unlock()
		if danger {
			a := g.moves.Float64() * 2 * math.Pi
			z.Jump(g.id, world.Vec{X: me.Pos.X + math.Cos(a)*5, Y: me.Pos.Y + math.Sin(a)*5})
			continue
		}
		if hp*100 < top*45 {
			g.mu.Lock()
			g.drunk++
			g.mu.Unlock()
			z.Use(g.id, 2)
			z.Use(g.id, 0)
		}
		if _, ok := foes[target]; !ok {
			best := math.Inf(1)
			target = 0
			for id, f := range foes {
				if d := math.Hypot(f.Pos.X-me.Pos.X, f.Pos.Y-me.Pos.Y); d < best {
					best, target = d, id
				}
			}
		}
		if target == 0 {
			continue
		}
		z.Hurry(g.id, true)
		z.Attack(g.id, target)
		if g.moves.Float64() < .35 {
			for name, s := range p.game.Content.Skills {
				if s.Class == g.class && s.Level <= g.level && s.Kind != "heal" {
					z.Cast(g.id, name, target)
					break
				}
			}
		}
	}
}

type tale struct {
	won     bool
	total   float64
	stages  map[State]float64
	hits    int
	falls   int
	drunk   int
	missing bool
}

// tell runs one whole trial with bots and reports how it went.
func story(t *testing.T, levels []int, classes []string) (out tale) {
	t.Helper()
	synctest.Test(t, func(t *testing.T) {
		p := open(t, nil)
		out.stages = map[State]float64{}
		var party []*guest
		for i, l := range levels {
			party = append(party, p.arrive(t, int64(i+1), classes[i], l))
		}
		if len(party) == 1 {
			p.hall.Handle(party[0], protocol.TrialRequest{Action: "solo"})
		} else {
			p.hall.Handle(party[0], protocol.TrialRequest{Action: "create"})
			id := party[0].board.Mine
			for _, g := range party[1:] {
				p.hall.Handle(g, protocol.TrialRequest{Action: "join", ID: id})
			}
			p.hall.Handle(party[0], protocol.TrialRequest{Action: "start"})
		}
		var wg sync.WaitGroup
		for _, g := range party {
			wg.Go(func() { p.play(g) })
		}
		began, was, since := time.Now(), State(""), time.Now()
		for {
			time.Sleep(100 * time.Millisecond)
			s, over := party[0].reading()
			now := State(s.State)
			if s.Resting {
				now = "rest"
			}
			if now != was {
				out.stages[was] += time.Since(since).Seconds()
				was, since = now, time.Now()
			}
			if len(over) > 0 {
				out.won, out.total, out.falls = over[0].Won, float64(over[0].Seconds), over[0].Falls
				break
			}
			if time.Since(began) > 7*time.Minute {
				out.missing = true
				t.Error("the run never ended")
				break
			}
		}
		if !out.missing {
			wg.Wait()
		}
		for _, g := range party {
			out.hits += g.hits
			out.drunk += g.drunk
		}
		p.stop()
	})
	return
}

func middle(v []float64) float64 {
	slices.Sort(v)
	return v[len(v)/2]
}

// TestPacing plays whole trials with average bots: they must be winnable and take about as long as promised.
func TestPacing(t *testing.T) {
	type party struct {
		levels  []int
		classes []string
	}
	list := []party{}
	for _, c := range []string{"warrior", "mage", "archer", "assassin"} {
		for _, l := range []int{1, 4, 10, 20} {
			list = append(list, party{[]int{l}, []string{c}})
		}
	}
	list = append(list, party{[]int{1, 1}, []string{"warrior", "archer"}}, party{[]int{5, 6, 4}, []string{"warrior", "mage", "assassin"}}, party{[]int{12, 2}, []string{"assassin", "mage"}})
	for _, q := range list {
		t.Run(fmt.Sprint(q.classes, q.levels), func(t *testing.T) {
			t.Parallel()
			const n = 9
			won, by := 0, map[State][]float64{}
			var total []float64
			hits, falls, drunk := 0, 0, 0
			for range n {
				s := story(t, q.levels, q.classes)
				hits, falls, drunk = hits+s.hits, falls+s.falls, drunk+s.drunk
				if s.won {
					won++
					total = append(total, s.total)
					for _, k := range []State{Wave1, Wave2, MiniBoss} {
						by[k] = append(by[k], s.stages[k])
					}
				}
			}
			if won == 0 {
				t.Fatalf("nobody won; marks that hit %d, sips %d", hits/n, drunk/n)
			}
			m := map[State]float64{}
			for k, v := range by {
				m[k] = middle(v)
			}
			t.Logf("won %d/%d, total %.0fs, wave1 %.0f, wave2 %.0f, boss %.0f; hits %d, falls %d, sips %d", won, n, middle(total), m[Wave1], m[Wave2], m[MiniBoss], hits/n, falls, drunk/n)
			if won < n*2/3 {
				t.Errorf("too hard: %d of %d won", won, n)
			}
			for k, window := range map[State][2]float64{Wave1: {28, 48}, Wave2: {55, 95}, MiniBoss: {50, 100}} {
				if m[k] < window[0] || m[k] > window[1] {
					t.Errorf("%s takes %.0f s, should be within %v", k, m[k], window)
				}
			}
			if x := middle(total); x < 145 || x > 300 {
				t.Errorf("the whole trial takes %.0f s", x)
			}
		})
	}
}

func ask(p *place, g *guest, action, id string) {
	p.hall.Handle(g, protocol.TrialRequest{Action: action, ID: id})
}

// until waits in artificial time.
func until(t *testing.T, what string, limit time.Duration, ok func() bool) {
	t.Helper()
	for end := time.Now().Add(limit); !ok(); time.Sleep(50 * time.Millisecond) {
		if time.Now().After(end) {
			t.Fatalf("waited in vain: %s", what)
		}
	}
}

func (g *guest) in(s State) func() bool {
	return func() bool { now, _ := g.reading(); return now.State == string(s) }
}

func (p *place) runs() int { p.hall.mu.Lock(); defer p.hall.mu.Unlock(); return len(p.hall.runs) }

func (p *place) last(id int64) (s world.Snapshot) {
	p.mu.Lock()
	defer p.mu.Unlock()
	for _, x := range p.saved {
		if x.CharacterID == id {
			s = x
		}
	}
	return
}

func TestVictoryPaysOnceAndSaves(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		p := open(t, nil)
		defer p.stop()
		g := p.arrive(t, 1, "warrior", 4)
		before := g.at().Peek(1)
		ask(p, g, "solo", "")
		order := []string{}
		done := make(chan struct{})
		go func() { p.play(g); close(done) }()
		until(t, "the end", 6*time.Minute, func() bool {
			s, over := g.reading()
			if len(order) == 0 || order[len(order)-1] != s.State {
				order = append(order, s.State)
			}
			return len(over) > 0 && s.State == string(Rewards)
		})
		<-done
		if fmt.Sprint(order) != "[ lobby wave1 wave2 miniboss rewards]" && fmt.Sprint(order) != "[lobby wave1 wave2 miniboss rewards]" {
			t.Errorf("states %v", order)
		}
		_, over := g.reading()
		time.Sleep(time.Second)
		s := p.last(1)
		if !over[0].Won || s.Own.Gold != before.Own.Gold+over[0].Gold || count(s, "star_iron") != 3 || s.MapID != "twin_city" {
			t.Errorf("paid %+v, stored %d gold (before %d), %d star iron, map %s", over[0], s.Own.Gold, before.Own.Gold, count(s, "star_iron"), s.MapID)
		}
		ask(p, g, "home", "")
		ask(p, g, "home", "") // twice, as an impatient player would
		if g.at() != p.city {
			t.Fatal("did not come home")
		}
		now := p.city.Peek(1)
		if now.Own.Gold != s.Own.Gold || now.HP < 1 || !p.city.Near(1, "trial") {
			t.Errorf("home with %d gold, %d health", now.Own.Gold, now.HP)
		}
		until(t, "the instance to close", 5*time.Second, func() bool { return p.runs() == 0 })
		if _, over := g.reading(); len(over) != 1 {
			t.Errorf("%d results", len(over))
		}
	})
}

func count(s world.Snapshot, item string) (n int) {
	for _, x := range s.Own.Bag {
		if x.Item == item {
			n += x.N
		}
	}
	return
}

func TestDefeatCostsNothingAndCanBeRepeated(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		p := open(t, nil)
		defer p.stop()
		g := p.arrive(t, 1, "mage", 1)
		g.idle = true
		before := p.city.Peek(1)
		ask(p, g, "solo", "")
		until(t, "defeat", 5*time.Minute, g.in(Failed))
		g.at().Revive(1) // the ordinary way back does not exist here
		until(t, "the way home", 10*time.Second, func() bool { return g.at() == p.city })
		now := p.city.Peek(1)
		if now.Own.Gold != before.Own.Gold || now.XP != before.XP || fmt.Sprint(now.Own.Gear, now.Own.Bag) != fmt.Sprint(before.Own.Gear, before.Own.Bag) || now.HP != before.HP {
			t.Errorf("defeat changed %+v into %+v", before, now)
		}
		ask(p, g, "solo", "")
		until(t, "a second try", 10*time.Second, g.in(Lobby))
		if g.at() == p.city || p.runs() < 1 {
			t.Error("no second instance")
		}
	})
}

func TestInstancesDoNotMix(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		p := open(t, nil)
		defer p.stop()
		a, b, c := p.arrive(t, 1, "warrior", 1), p.arrive(t, 2, "archer", 3), p.arrive(t, 3, "mage", 1)
		ask(p, a, "solo", "")
		ask(p, b, "solo", "")
		until(t, "both", time.Minute, func() bool { return a.in(Wave1)() && b.in(Wave1)() })
		sa, _ := a.reading()
		sb, _ := b.reading()
		if sa.Run == sb.Run || a.at() == b.at() || len(sa.Party) != 1 || len(sb.Party) != 1 {
			t.Fatalf("shared an instance: %s %s", sa.Run, sb.Run)
		}
		go p.play(a)
		until(t, "a to finish wave 1", 2*time.Minute, a.in(Wave2))
		if s, _ := b.reading(); s.State == string(Wave2) {
			t.Error("one party's progress moved another's")
		}
		c.mu.Lock()
		if c.seen["trial"]+c.seen["trial_mark"] > 0 {
			t.Error("the city hears about trials")
		}
		c.mu.Unlock()
		if a.at().Count() != 1 || p.city.Count() != 1 {
			t.Errorf("%d in the instance, %d in the city", a.at().Count(), p.city.Count())
		}
	})
}

func TestLeavingAndLosingTheConnection(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		p := open(t, nil)
		defer p.stop()
		a, b := p.arrive(t, 1, "warrior", 2), p.arrive(t, 2, "archer", 2)
		ask(p, a, "create", "")
		ask(p, b, "join", a.board.Mine)
		ask(p, b, "start", "") // only the leader may
		if b.at() != p.city {
			t.Fatal("a follower started the trial")
		}
		ask(p, a, "start", "")
		until(t, "wave 1", time.Minute, func() bool { return a.in(Wave1)() && b.in(Wave1)() })
		court := a.at()
		if b.at() != court {
			t.Fatal("companions are apart")
		}
		ask(p, a, "home", "")
		if a.at() != p.city || !p.city.Near(1, "trial") {
			t.Error("leaving does not lead back to the keeper")
		}
		until(t, "the party to shrink", time.Second, func() bool { s, _ := b.reading(); return len(s.Party) == 1 })
		s, ok := court.Leave(2) // the line drops
		p.hall.Drop(2)
		if !ok || s.MapID != "twin_city" || !p.city.Map.Landable(s.Pos) {
			t.Errorf("a lost player is stored at %s %v", s.MapID, s.Pos)
		}
		until(t, "the instance to close", 5*time.Second, func() bool { return p.runs() == 0 })
	})
}

func TestGroupsAndEntrance(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		p := open(t, nil)
		defer p.stop()
		var g []*guest
		for i := range 4 {
			g = append(g, p.arrive(t, int64(i+1), "warrior", 1))
		}
		ask(p, g[0], "board", "")
		if b := g[0].board; b.Party != 3 || b.Minutes != [2]int{3, 5} || b.Gold <= 0 || b.XP <= 0 || len(b.Items) == 0 {
			t.Errorf("board %+v", b)
		}
		ask(p, g[0], "create", "")
		id := g[0].board.Mine
		ask(p, g[0], "start", "")
		if g[0].at() != p.city {
			t.Error("a co-op trial started with one player")
		}
		for _, x := range g[1:] {
			ask(p, x, "join", id)
		}
		if n := len(g[0].board.Groups[0].Members); n != 3 || g[3].board.Mine != "" {
			t.Errorf("%d members, the fourth is in %q", n, g[3].board.Mine)
		}
		ask(p, g[0], "leave", "") // the next one leads
		if m := g[1].board.Groups[0].Members; len(m) != 2 || m[0].ID != 2 {
			t.Errorf("after the leader left: %+v", m)
		}
		p.hall.Drop(2)
		p.hall.Drop(3)
		ask(p, g[3], "board", "")
		if len(g[3].board.Groups) != 0 {
			t.Error("an empty group stays on the board")
		}
		far := p.city.Take(4)
		far.Visit(p.city.Map.Spawn, nil)
		p.city.Join(far)
		ask(p, g[3], "solo", "")
		if g[3].at() != p.city {
			t.Error("started from across the city")
		}
	})
}

func TestCompanionsSeeTheSame(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		p := open(t, nil)
		defer p.stop()
		novice, mentor := p.arrive(t, 1, "warrior", 2), p.arrive(t, 2, "archer", 12)
		ask(p, novice, "create", "")
		ask(p, mentor, "join", novice.board.Mine)
		ask(p, novice, "start", "")
		m := mentor.at()
		go p.play(novice)
		go p.play(mentor)
		outside := 0
		until(t, "the end", 6*time.Minute, func() bool {
			p.mu.Lock()
			for _, f := range p.at {
				if !m.Map.Walkable(f.Pos.X, f.Pos.Y) && !f.Flying {
					outside++
				}
			}
			p.mu.Unlock()
			_, x := novice.reading()
			_, y := mentor.reading()
			return len(x) > 0 && len(y) > 0
		})
		if outside > 0 {
			t.Errorf("%d times outside the court", outside)
		}
		novice.mu.Lock()
		mentor.mu.Lock()
		defer novice.mu.Unlock()
		defer mentor.mu.Unlock()
		for _, k := range []string{"trial", "trial_mark", "trial_blow", "trial_roar", "attack", "die", "health"} {
			a, b := novice.seen[k], mentor.seen[k]
			if k == "trial" && a == b+1 { // the leader was there a moment earlier
				a = b
			}
			if a != b || a == 0 {
				t.Errorf("%s: one saw %d, the other %d", k, a, b)
			}
		}
		if novice.state.Total != mentor.state.Total || novice.state.State != mentor.state.State {
			t.Errorf("different pictures: %+v %+v", novice.state, mentor.state)
		}
		if o := mentor.over[0]; !o.Won || o.Mentor == nil || o.Mentor.XP <= 0 || len(o.Mentor.Items) == 0 {
			t.Errorf("mentor got %+v", o)
		}
		if o := novice.over[0]; o.Mentor != nil {
			t.Error("the novice got the mentor's extra")
		}
	})
}

// A mark strikes whoever stands in it, but not somebody in the air or beside it.
func TestJumpingAvoidsMarks(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		p := open(t, func(c *Config) { c.Stages[0].Packs = []Pack{{Foes: map[string]int{"scorpion": 1}}} })
		defer p.stop()
		struck, saved := 0, 0
		for i, jump := range []bool{false, true} {
			g := p.arrive(t, int64(i+1), "warrior", 20)
			ask(p, g, "solo", "")
			g.alert = 1
			for round := 0; round < 4; round++ {
				until(t, "a mark", time.Minute, func() bool { g.mu.Lock(); defer g.mu.Unlock(); return len(g.marks) > round })
				g.mu.Lock()
				var due time.Time
				for _, d := range g.due {
					if d.After(due) {
						due = d
					}
				}
				hits := g.hits
				g.mu.Unlock()
				p.mu.Lock()
				at := p.at[g.id].Pos
				p.mu.Unlock()
				if jump { // up in the air at the moment it lands, and down in the same circle
					time.Sleep(time.Until(due) - 50*time.Millisecond)
					g.at().Jump(g.id, world.Vec{X: at.X + 1.6, Y: at.Y})
				}
				time.Sleep(time.Until(due) + 300*time.Millisecond)
				g.mu.Lock()
				if jump && g.hits == hits {
					saved++
				} else if !jump && g.hits > hits {
					struck++
				}
				g.mu.Unlock()
			}
		}
		if struck != 4 || saved != 4 {
			t.Errorf("struck %d of 4 standing, missed %d of 4 jumping", struck, saved)
		}
	})
}

func TestFullBagKeepsTheReward(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		p := open(t, nil)
		defer p.stop()
		g := p.arrive(t, 1, "warrior", 1)
		w := p.city.Take(1)
		for i := range w.Own.Bag {
			w.Own.Bag[i] = world.Slot{Item: "ring_bone", N: 1}
		}
		p.city.Join(w)
		ask(p, g, "solo", "")
		p.hall.mu.Lock()
		r := p.hall.inside[1]
		p.hall.mu.Unlock()
		paid := false
		p.hall.observe = func(x *Run, _ []world.Fighter) {
			if x == r && !paid && x.state == Wave1 {
				paid = true
				x.win(time.Now())
			}
		}
		until(t, "the reward", time.Minute, func() bool { _, o := g.reading(); return len(o) > 0 })
		w = g.at().Take(1)
		if w.Own.Owed["star_iron"] != 3 {
			t.Fatalf("owed %v", w.Own.Owed)
		}
		w.Own.Bag[5] = world.Slot{}
		w.Visit(p.hall.beside(0), nil)
		p.city.Join(w)
		if s := p.city.Peek(1); count(s, "star_iron") != 3 || len(s.Own.Owed) != 0 {
			t.Errorf("after making room: %d in the bag, owed %v", count(s, "star_iron"), s.Own.Owed)
		}
	})
}

func TestScalingAndPrizes(t *testing.T) {
	game, err := config.Load("../../config/game.json")
	if err != nil {
		t.Fatal(err)
	}
	c, err := Load("../../config/trial.json", game)
	if err != nil {
		t.Fatal(err)
	}
	last := 0
	for n := 1; n <= 3; n++ {
		if v := c.many("panther", 2, n) * c.scaled("panther", n, 5, 1).HP; v <= last {
			t.Errorf("%d players face no more than %d", n, n-1)
		} else {
			last = v
		}
	}
	if c.scaled("warden", 1, 10, 1).HP <= c.scaled("warden", 1, 1, 1).HP || c.many("warden", 1, 3) != 1 {
		t.Error("the boss does not scale as it should")
	}
	for _, q := range []struct {
		level, lowest int
		mentor        bool
	}{{12, 2, true}, {12, 12, false}, {6, 5, false}, {30, 20, false}, {2, 2, false}} {
		if _, x := c.prize(q.level, false, q.lowest); (x.XP > 0) != q.mentor {
			t.Errorf("level %d with level %d: mentor %v", q.level, q.lowest, x)
		}
	}
	c.Foes["panther"] = Foe{}
	if c.validate(game) == nil {
		t.Error("accepted a broken foe")
	}
}

// A party that lost tries again together, and a companion can still leave the new instance.
func TestRetryTogetherAndLeave(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		p := open(t, nil)
		defer p.stop()
		a, b := p.arrive(t, 1, "warrior", 1), p.arrive(t, 2, "mage", 1)
		a.idle, b.idle = true, true // they lose, without playing
		ask(p, a, "create", "")
		ask(p, b, "join", a.board.Mine)
		ask(p, a, "start", "")
		until(t, "wave 1", time.Minute, func() bool { return a.in(Wave1)() && b.in(Wave1)() })
		first, _ := a.reading()
		until(t, "defeat", 6*time.Minute, func() bool { return a.in(Failed)() && b.in(Failed)() })
		until(t, "the way home", 30*time.Second, func() bool { return a.at() == p.city && b.at() == p.city })
		ask(p, a, "retry", "")
		ask(p, b, "retry", "")
		if a.board.Mine == "" || a.board.Mine != b.board.Mine {
			t.Fatalf("the companions did not meet again: %q and %q", a.board.Mine, b.board.Mine)
		}
		ask(p, a, "start", "")
		until(t, "a second run", time.Minute, func() bool { return a.in(Wave1)() && b.in(Wave1)() })
		if second, _ := a.reading(); second.Run == first.Run {
			t.Fatalf("the retry reused the instance %s", first.Run)
		}
		ask(p, b, "home", "") // the Leave trial button
		if b.at() != p.city {
			t.Error("a companion cannot leave the retried trial")
		}
		ask(p, a, "home", "")
		if a.at() != p.city {
			t.Error("the leader cannot leave the retried trial")
		}
	})
}
