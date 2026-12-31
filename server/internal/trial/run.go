package trial

import (
	"math"
	"math/rand/v2"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
	"twinrealms/server/internal/world"
)

// State is where a run stands:
//
//	lobby -> wave1 -> wave2 -> miniboss -> rewards -> return
//	             \________|________/
//	                   failed -> return
type State string

const (
	Lobby    State = "lobby"
	Wave1    State = "wave1"
	Wave2    State = "wave2"
	MiniBoss State = "miniboss"
	Rewards  State = "rewards"
	Failed   State = "failed"
	Return   State = "return"
)

const rushSpeed = 15.0

type member struct {
	name, class string
	level       int
	falls       int
	down        bool
}

// foe is a monster this run brought in.
type foe struct {
	kind    string
	phase   int
	next    []time.Time // when each trick may be used again
	busy    time.Time
	enraged bool
}

// mark is an announced attack that has not landed yet.
type mark struct {
	id, by int64
	at     time.Time
	power  float64
	covers func(world.Vec) bool
	rush   *world.Vec
}

// Run is one instance of the trial. Everything below "hall" is touched only by the arena's goroutine.
type Run struct {
	ID     string
	Solo   bool
	cfg    *Config
	arena  *world.Arena
	dice   *rand.Rand // this run's dice: pinned by a test, unpredictable in the game
	hall   *Hall
	stop   func()
	expect int

	state    State
	since    time.Time
	began    time.Time
	ended    time.Time
	stage    int
	pack     int
	resting  bool
	party    map[int64]*member
	foes     map[int64]*foe
	marks    []mark
	lastMark int64
	total    int
	told     string // the last picture sent, to notice changes
	leaving  map[int64]bool
}

func (r *Run) enter(s State, now time.Time) {
	r.state, r.since, r.resting = s, now, false
}

// step advances the state machine. The arena calls it after every simulation step.
func (r *Run) step(a *world.Arena, now time.Time) {
	fighters := a.Fighters()
	r.count(fighters)
	if r.state == Lobby && r.since.IsZero() {
		r.since = now
	}
	waited := now.Sub(r.since).Seconds()
	switch r.state {
	case Lobby:
		if len(fighters) == 0 {
			if waited > r.cfg.Gather+10 {
				r.close()
			}
			return
		}
		if waited >= r.cfg.Gather {
			r.began = now
			r.stage = 0
			r.begin(now)
		}
	case Wave1, Wave2, MiniBoss:
		switch {
		case len(fighters) == 0:
			r.close()
			return
		case !standing(fighters), now.Sub(r.began).Seconds() > r.cfg.Limit:
			r.fail(now)
		default:
			r.fight(fighters, now)
		}
	case Rewards, Failed:
		stay := r.cfg.Rewards
		if r.state == Failed {
			stay = r.cfg.Failed
		}
		if waited >= stay || len(fighters) == 0 {
			r.enter(Return, now)
		}
	case Return:
		if len(fighters) == 0 {
			r.close()
			return
		}
		for _, f := range fighters {
			if !r.leaving[f.ID] {
				r.leaving[f.ID] = true
				go r.hall.home(r, f.ID)
			}
		}
	}
	r.tell(fighters, now)
	if r.hall.observe != nil {
		r.hall.observe(r, fighters)
	}
}

func standing(all []world.Fighter) bool {
	for _, f := range all {
		if f.Alive {
			return true
		}
	}
	return false
}

// count keeps the party in step with who is actually here.
func (r *Run) count(all []world.Fighter) {
	here := map[int64]bool{}
	for _, f := range all {
		here[f.ID] = true
		m := r.party[f.ID]
		if m == nil {
			m = &member{name: f.Name, class: f.Class}
			r.party[f.ID] = m
		}
		m.level = f.Level
		if !f.Alive && !m.down {
			m.falls++
		}
		m.down = !f.Alive
	}
	for id := range r.party {
		if !here[id] {
			delete(r.party, id)
		}
	}
}

func (r *Run) begin(now time.Time) {
	r.enter(r.cfg.Stages[r.stage].ID, now)
	r.pack, r.total = 0, 0
	for _, p := range r.cfg.Stages[r.stage].Packs {
		for name, n := range p.Foes {
			r.total += r.cfg.many(name, n, len(r.party))
		}
	}
}

func (r *Run) level() float64 {
	sum := 0
	for _, m := range r.party {
		sum += m.level
	}
	return float64(sum) / float64(max(1, len(r.party)))
}

// tough is the average of what the classes of the party ask for.
func (r *Run) tough() float64 {
	sum := 0.0
	for _, m := range r.party {
		if k := r.cfg.Scaling.ClassHP[m.class]; k > 0 {
			sum += k
		} else {
			sum++
		}
	}
	return sum / float64(max(1, len(r.party)))
}

func (r *Run) fight(all []world.Fighter, now time.Time) {
	s := r.cfg.Stages[r.stage]
	if r.resting {
		if now.Sub(r.since).Seconds() >= r.cfg.Rest {
			r.stage++
			r.begin(now)
		}
		return
	}
	for r.pack < len(s.Packs) && now.Sub(r.since).Seconds() >= s.Packs[r.pack].At {
		for name, n := range s.Packs[r.pack].Foes {
			r.summon(name, r.cfg.many(name, n, len(r.party)), all, now)
		}
		r.pack++
	}
	r.land(now)
	for id, f := range r.foes {
		if seen, ok := r.arena.Foe(id); ok {
			r.scheme(id, f, seen, all, now)
			continue
		}
		delete(r.foes, id)
		r.forget(id)
	}
	if r.pack < len(s.Packs) || len(r.foes) > 0 {
		return
	}
	if r.stage+1 == len(r.cfg.Stages) {
		r.win(now)
		return
	}
	r.since, r.resting = now, true
	for id := range r.party { // the fallen rejoin the others
		r.arena.Raise(id, .5)
		r.arena.Mend(id, r.cfg.RestHeal)
	}
}

// summon brings foes in at a distance from everyone.
func (r *Run) summon(name string, n int, all []world.Fighter, now time.Time) {
	c := r.cfg.Foes[name]
	var stage State
	if r.stage < len(r.cfg.Stages) {
		stage = r.cfg.Stages[r.stage].ID
	}
	kind := r.cfg.scaledFor(name, len(r.party), r.level(), r.tough(), stage)
	for range n {
		at := world.Vec{X: 20, Y: 14}
		if !c.Boss {
			for range 60 {
				p := world.Vec{X: 9 + r.dice.Float64()*22, Y: 9 + r.dice.Float64()*22}
				near := math.Inf(1)
				for _, f := range all {
					near = min(near, math.Hypot(p.X-f.Pos.X, p.Y-f.Pos.Y))
				}
				if r.arena.Open(p) && near > 5 && near < 11 {
					at = p
					break
				}
			}
		}
		id := r.arena.Summon(c.Look, kind, at)
		f := &foe{kind: name, phase: 1}
		for _, t := range c.Tricks {
			f.next = append(f.next, now.Add(seconds(t.First+r.dice.Float64())))
		}
		r.foes[id] = f
		r.arena.Hold(id, now.Add(seconds(.9))) // a moment to see it arrive
	}
}

func seconds(s float64) time.Duration { return time.Duration(s * float64(time.Second)) }

// scheme lets a foe announce one of its special attacks.
func (r *Run) scheme(id int64, f *foe, seen world.Foe, all []world.Fighter, now time.Time) {
	c := r.cfg.Foes[f.kind]
	if c.EnrageAt > 0 && !f.enraged && float64(seen.HP) < c.EnrageAt*float64(seen.MaxHP) {
		f.enraged, f.phase = true, 2
		f.busy = now.Add(seconds(c.EnrageFor))
		r.forget(id)
		r.arena.Hold(id, f.busy)
		for i, t := range c.Tricks {
			f.next[i] = f.busy.Add(seconds(t.First))
		}
		r.arena.Tell("trial_roar", protocol.Despawn{ID: id})
		for name, n := range c.Calls {
			n = r.cfg.many(name, n, len(r.party))
			r.total += n
			r.summon(name, n, all, now)
		}
		return
	}
	if now.Before(f.busy) {
		return
	}
	var target *world.Fighter
	for i := range all {
		if all[i].Alive && (target == nil || all[i].ID == seen.Target) {
			target = &all[i]
		}
	}
	if target == nil {
		return
	}
	d := math.Hypot(target.Pos.X-seen.Pos.X, target.Pos.Y-seen.Pos.Y)
	for i, t := range c.Tricks {
		if (t.Phase != 0 && t.Phase != f.phase) || now.Before(f.next[i]) || d > t.Range {
			continue
		}
		f.next[i] = now.Add(seconds(t.Every * (.9 + r.dice.Float64()*.2)))
		power := t.Power
		if f.enraged && c.EnrageAttack > 0 {
			power *= c.EnrageAttack
		}
		f.busy = now.Add(seconds(t.Warn + .45))
		r.arena.Hold(id, f.busy)
		r.announce(id, t, power, seen.Pos, *target, all, now)
		return
	}
}

// announce draws the danger on the ground and remembers it until it lands.
func (r *Run) announce(by int64, t Trick, power float64, from world.Vec, target world.Fighter, all []world.Fighter, now time.Time) {
	add := func(m mark, w protocol.TrialMark) {
		r.lastMark++
		m.id, m.by, m.power, m.at = r.lastMark, by, power, now.Add(seconds(t.Warn))
		r.marks = append(r.marks, m)
		w.ID, w.By, w.Kind, w.MS = m.id, by, t.Kind, int(t.Warn*1000)
		r.arena.Tell("trial_mark", w)
	}
	dx, dy := target.Pos.X-from.X, target.Pos.Y-from.Y
	d := max(.01, math.Hypot(dx, dy))
	dx, dy = dx/d, dy/d
	switch t.Kind {
	case "circle":
		spots := []world.Vec{target.Pos}
		for _, f := range all { // one under everybody first, the rest scattered around the target
			if f.Alive && f.ID != target.ID && len(spots) < t.Count {
				spots = append(spots, f.Pos)
			}
		}
		for tries := 0; len(spots) < t.Count && tries < 60; tries++ {
			a, far := r.dice.Float64()*2*math.Pi, t.Radius*(1.5+r.dice.Float64()*1.3)
			p := world.Vec{X: target.Pos.X + math.Cos(a)*far, Y: target.Pos.Y + math.Sin(a)*far}
			free := r.arena.Open(p)
			for _, s := range spots {
				free = free && math.Hypot(p.X-s.X, p.Y-s.Y) > t.Radius*1.3
			}
			if free {
				spots = append(spots, p)
			}
		}
		for _, at := range spots {
			add(mark{covers: func(p world.Vec) bool { return math.Hypot(p.X-at.X, p.Y-at.Y) <= t.Radius }},
				protocol.TrialMark{At: protocol.Point{at.X, at.Y}, Radius: t.Radius})
		}
	case "cone":
		open := math.Cos(t.Angle / 2 * math.Pi / 180)
		add(mark{covers: func(p world.Vec) bool {
			x, y := p.X-from.X, p.Y-from.Y
			far := math.Hypot(x, y)
			return far <= t.Length && (far < .3 || (x*dx+y*dy)/far >= open)
		}}, protocol.TrialMark{At: protocol.Point{from.X, from.Y}, Dir: protocol.Point{dx, dy}, Radius: t.Length, Angle: t.Angle})
	case "rush":
		end := r.arena.Reach(from, world.Vec{X: from.X + dx*t.Length, Y: from.Y + dy*t.Length})
		long := math.Hypot(end.X-from.X, end.Y-from.Y)
		add(mark{rush: &end, covers: func(p world.Vec) bool {
			x, y := p.X-from.X, p.Y-from.Y
			along, off := x*dx+y*dy, math.Abs(x*dy-y*dx)
			return along >= -.3 && along <= long+.4 && off <= t.Width/2
		}}, protocol.TrialMark{At: protocol.Point{from.X, from.Y}, Dir: protocol.Point{dx, dy}, Radius: long, Width: t.Width})
	}
}

// land lets every mark strike whose time has come.
func (r *Run) land(now time.Time) {
	var left []mark
	due := r.marks
	r.marks = nil
	for _, m := range due {
		if now.Before(m.at) {
			left = append(left, m)
			continue
		}
		r.arena.Blow(m.by, m.power, m.covers, now, func(hits []protocol.Hit) {
			r.arena.Tell("trial_blow", protocol.TrialBlow{ID: m.id, By: m.by, Hits: hits})
		})
		if m.rush != nil {
			r.arena.Rush(m.by, *m.rush, rushSpeed, now)
		}
	}
	r.marks = append(left, r.marks...)
}

// forget wipes what a foe had announced.
func (r *Run) forget(by int64) {
	var left []mark
	for _, m := range r.marks {
		if m.by == by {
			r.arena.Tell("trial_calm", protocol.Despawn{ID: m.id})
		} else {
			left = append(left, m)
		}
	}
	r.marks = left
}

func (r *Run) fail(now time.Time) {
	why := "The court has beaten you this time. Nothing was lost."
	if now.Sub(r.began).Seconds() > r.cfg.Limit {
		why = "Time is up. Nothing was lost."
	}
	r.over(Failed, now)
	r.arena.Tell("trial_over", protocol.TrialOver{Run: r.ID, Solo: r.Solo, Text: why, Seconds: int(r.ended.Sub(r.began).Seconds())})
}

func (r *Run) over(s State, now time.Time) {
	for id := range r.foes {
		r.forget(id)
		r.arena.Hold(id, now.Add(time.Hour))
	}
	r.ended = now
	r.enter(s, now)
}

// win pays everyone who is still here, once: the state it leaves behind never leads back.
func (r *Run) win(now time.Time) {
	r.over(Rewards, now)
	falls, lowest := 0, math.MaxInt
	for _, m := range r.party {
		falls += m.falls
		lowest = min(lowest, m.level)
	}
	for id, m := range r.party {
		r.arena.Raise(id, 1)
		out := protocol.TrialOver{Run: r.ID, Solo: r.Solo, Won: true, Seconds: int(r.ended.Sub(r.began).Seconds()), Falls: m.falls, Flawless: falls == 0}
		prize, extra := r.cfg.prize(m.level, falls == 0, lowest)
		out.Gold, out.XP, out.Items = prize.Gold, prize.XP, wire(prize.Items)
		if extra.XP > 0 || len(extra.Items) > 0 {
			out.Mentor = &protocol.TrialPrize{XP: extra.XP, Items: wire(extra.Items)}
			prize.XP += extra.XP
			prize.Items = append(prize.Items, extra.Items...)
		}
		r.arena.Award(id, prize)
		r.arena.TellOne(id, "trial_over", out)
	}
}

// prize is what a player of some level earns, and the mentor's extra on top of it.
func (c *Config) prize(level int, flawless bool, lowest int) (main, extra world.Prize) {
	w := c.Reward
	main = world.Prize{Gold: w.Gold + w.GoldLevel*(level-1), XP: w.XP + w.XPLevel*(level-1), Items: append([]config.Count{}, w.Items...)}
	if flawless {
		for _, f := range w.Flawless {
			main.Items = more(main.Items, f)
		}
	}
	if m := c.Mentor; lowest <= m.Novice && level-lowest >= m.Gap {
		extra = world.Prize{XP: int(float64(main.XP) * m.XP), Items: append([]config.Count{}, m.Items...)}
	}
	return
}

func more(list []config.Count, add config.Count) []config.Count {
	for i := range list {
		if list[i].Item == add.Item {
			list[i].N += add.N
			return list
		}
	}
	return append(list, add)
}

func wire(list []config.Count) (out []protocol.TrialItem) {
	for _, i := range list {
		out = append(out, protocol.TrialItem{Item: i.Item, N: i.N})
	}
	return
}

func (r *Run) close() { go r.hall.closed(r, r.state) }

// tell sends the whole picture whenever it changed, so late or lost details cannot pile up.
func (r *Run) tell(all []world.Fighter, now time.Time) {
	w := protocol.Trial{Run: r.ID, State: string(r.state), Solo: r.Solo, Resting: r.resting, Total: r.total}
	wait := 0.0
	switch r.state {
	case Lobby:
		w.Title, w.Hint = "Get ready", r.cfg.Stages[0].Hint
		wait = r.cfg.Gather - now.Sub(r.since).Seconds()
	case Wave1, Wave2, MiniBoss:
		s := r.cfg.Stages[r.stage]
		w.Title, w.Hint, w.Left = s.Title, s.Hint, len(r.foes)
		for _, p := range s.Packs[r.pack:] {
			for name, n := range p.Foes {
				w.Left += r.cfg.many(name, n, len(r.party))
			}
		}
		if r.resting {
			w.Title, w.Hint = s.Title+" cleared", r.cfg.Stages[r.stage+1].Hint
			wait = r.cfg.Rest - now.Sub(r.since).Seconds()
		}
		for id, f := range r.foes {
			if r.cfg.Foes[f.kind].Boss {
				w.Boss, w.Phase = id, f.phase
			}
		}
		w.LimitMS = int((r.cfg.Limit - now.Sub(r.began).Seconds()) * 1000)
	case Rewards:
		w.Title = "Victory"
		wait = r.cfg.Rewards - now.Sub(r.since).Seconds()
	case Failed:
		w.Title = "Defeat"
	}
	for _, f := range all {
		w.Party = append(w.Party, protocol.TrialMember{ID: f.ID, Name: f.Name, Class: f.Class, Level: f.Level, Down: !f.Alive})
	}
	key := w
	key.LimitMS = 0
	b, _ := protocol.Encode("", key)
	if string(b) == r.told {
		return
	}
	r.told = string(b)
	w.WaitMS = int(max(0, wait) * 1000)
	r.arena.Tell("trial", w)
}
