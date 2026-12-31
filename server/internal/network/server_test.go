package network

import (
	"context"
	"encoding/json"
	"fmt"
	"math"
	"net/http/httptest"
	"os"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/coder/websocket"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/database"
	"twinrealms/server/internal/protocol"
	"twinrealms/server/internal/royale"
	"twinrealms/server/internal/trial"
	"twinrealms/server/internal/world"
)

// These tests drive the real server over real sockets and a real PostgreSQL.
// stack is a whole server for a test: its sockets, its database and the halls behind it.
type stack struct {
	url     string
	db      *database.DB
	cfg     *config.Game
	srv     *Server
	matches *royale.Hall
	arena   string       // the map a match is played on
	saves   atomic.Int64 // how many times a match wrote a character

	once  sync.Once
	stops []func()
}

// halt stops everything a restart would stop. The database stays open, so a test can
// still read what the server left behind.
func (s *stack) halt() {
	s.once.Do(func() {
		for _, f := range s.stops {
			f()
		}
	})
}

func start(t *testing.T, tune func(*config.Game)) (string, *database.DB) {
	t.Helper()
	st := startServer(t, tune)
	return st.url, st.db
}

func startServer(t *testing.T, tune func(*config.Game)) *stack {
	t.Helper()
	url := os.Getenv("TEST_DATABASE_URL")
	if url == "" {
		t.Skip("TEST_DATABASE_URL is not set")
	}
	cfg, err := config.Load("../../config/game.json")
	if err != nil {
		t.Fatal(err)
	}
	cfg.Limits.AuthBurst, cfg.TickMS, cfg.AutosaveSeconds = 1000, 20, 3600
	if tune != nil {
		tune(cfg)
	}
	maps, err := world.LoadMaps("../../../shared")
	if err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithCancel(context.Background())
	db, err := database.Open(ctx, url)
	if err != nil {
		t.Fatal(err)
	}
	zoneCtx, stopZones := context.WithCancel(context.Background())
	zones := map[string]*world.Zone{}
	for id, m := range maps {
		if m.Instance {
			continue
		}
		if zones[id], err = world.NewZone(m, cfg, func([]world.Snapshot) {}); err != nil {
			t.Fatal(err)
		}
		go zones[id].Run(zoneCtx)
	}
	srv, err := New(ctx, cfg, db, zones)
	if err != nil {
		t.Fatal(err)
	}
	rules, err := trial.Load("../../config/trial.json", cfg)
	if err != nil {
		t.Fatal(err)
	}
	rules.Gather = .5
	hall, err := trial.New(zoneCtx, rules, cfg, maps[rules.Map], zones[rules.City], func(all []world.Snapshot) {
		for _, s := range all {
			SaveSnapshot(context.Background(), db, s)
		}
	})
	if err != nil {
		t.Fatal(err)
	}
	srv.OpenTrials(hall)
	var st *stack
	matches, err := royale.New(zoneCtx, cfg, maps[rules.Map], zones[rules.City], db, func(ctx context.Context, s world.Snapshot) (bool, error) {
		st.saves.Add(1)
		return SaveSnapshot(ctx, db, s)
	})
	if err != nil {
		t.Fatal(err)
	}
	srv.OpenMatches(matches)
	h := httptest.NewServer(srv.Handler())
	st = &stack{url: "ws" + strings.TrimPrefix(h.URL, "http") + "/ws", db: db, cfg: cfg, srv: srv, matches: matches, arena: rules.Map,
		stops: []func(){cancel, srv.Wait, stopZones, h.Close}}
	t.Cleanup(func() { st.halt(); db.Close() })
	return st
}

type client struct {
	t *testing.T
	c *websocket.Conn
}

func dial(t *testing.T, url string) *client {
	t.Helper()
	c, _, err := websocket.Dial(context.Background(), url, nil)
	if err != nil {
		t.Fatal(err)
	}
	c.SetReadLimit(1 << 20)
	t.Cleanup(func() { c.CloseNow() })
	k := &client{t, c}
	k.send("hello", protocol.Hello{Version: protocol.Version})
	k.want("welcome", nil)
	return k
}

func (k *client) send(kind string, v any) {
	k.t.Helper()
	b, _ := protocol.Encode(kind, v)
	if err := k.c.Write(context.Background(), websocket.MessageText, b); err != nil {
		k.t.Fatal(err)
	}
}

// want skips other messages until one of the given kind arrives.
func (k *client) want(kind string, v any) {
	k.t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	for {
		_, b, err := k.c.Read(ctx)
		if err != nil {
			k.t.Fatalf("waiting for %q: %v", kind, err)
		}
		var m protocol.Envelope
		json.Unmarshal(b, &m)
		if m.Type == kind {
			if v != nil {
				if err := json.Unmarshal(m.Data, v); err != nil {
					k.t.Fatal(err)
				}
			}
			return
		}
		if m.Type == "error" {
			k.t.Fatalf("waiting for %q, got error %s", kind, m.Data)
		}
	}
}

func (k *client) wantError(code string) {
	k.t.Helper()
	var e protocol.Error
	k.want("error", &e)
	if e.Code != code {
		k.t.Fatalf("got error %q, want %q", e.Code, code)
	}
}

var serial = time.Now().UnixNano() % 1e9

func unique(p string) string { serial++; return fmt.Sprintf("%s%d", p, serial) }

type hero struct {
	*client
	user, token string
	id          int64
	enter       protocol.WorldEnter
}

func (h *hero) self() protocol.Entity {
	for _, e := range h.enter.Entities {
		if e.ID == h.enter.SelfID {
			return e
		}
	}
	h.t.Fatal("self missing from the snapshot")
	return protocol.Entity{}
}

func (h *hero) players() (n int) {
	for _, e := range h.enter.Entities {
		if e.Monster == "" && e.NPC == nil {
			n++
		}
	}
	return
}

func join(t *testing.T, url, class string) *hero {
	t.Helper()
	h := &hero{client: dial(t, url), user: unique("u")}
	h.send("register", protocol.Credentials{Username: h.user, Password: "password-1"})
	var a protocol.AuthOK
	h.want("auth_ok", &a)
	h.send("char_create", protocol.CreateCharacter{Name: unique("H"), Class: class, Appearance: 1})
	h.want("auth_ok", &a)
	h.token, h.id = a.Token, a.Characters[0].ID
	h.send("enter", protocol.Enter{CharacterID: h.id})
	h.want("world_enter", &h.enter)
	return h
}

func TestTwoPlayersSeeEachOtherMove(t *testing.T) {
	url, _ := start(t, nil)
	a := join(t, url, "warrior")
	b := join(t, url, "mage")
	var seen protocol.Entity
	a.want("spawn", &seen)
	if seen.ID != b.id || seen.Class != "mage" || b.players() != 2 {
		t.Fatalf("players do not see each other: %+v", seen)
	}
	at := a.self()
	a.send("run", protocol.RunRequest{On: true})
	a.send("move", protocol.MoveRequest{X: at.X + 3, Y: at.Y})
	var mv protocol.Move
	for mv.ID != a.id { // monsters wander too
		b.want("move", &mv)
	}
	last := mv.Path[len(mv.Path)-1]
	if mv.ID != a.id || mv.Speed != 5 || mv.Gait != "run" || math.Abs(last[0]-at.X-3) > .01 {
		t.Fatalf("wrong movement broadcast: %+v", mv)
	}
	a.c.CloseNow()
	var gone protocol.Despawn
	b.want("despawn", &gone)
	if gone.ID != a.id {
		t.Fatal("wrong player left")
	}
}

func TestPositionSurvivesReconnect(t *testing.T) {
	url, _ := start(t, nil)
	a := join(t, url, "archer")
	at := a.self()
	a.send("move", protocol.MoveRequest{X: at.X + 1, Y: at.Y})
	time.Sleep(500 * time.Millisecond)
	// resuming while the old socket is still open must replace it cleanly
	b := &hero{client: dial(t, url)}
	b.send("resume", protocol.Resume{Token: a.token})
	b.want("auth_ok", nil)
	a.want("kicked", nil)
	b.send("enter", protocol.Enter{CharacterID: a.id})
	b.want("world_enter", &b.enter)
	if got := b.self(); math.Abs(got.X-at.X-1) > .01 || b.players() != 1 {
		t.Fatalf("position lost: %+v, was at %.2f", got, at.X)
	}
}

func TestAccessControl(t *testing.T) {
	url, db := start(t, nil)
	a := join(t, url, "assassin")
	k := dial(t, url)
	k.send("enter", protocol.Enter{CharacterID: a.id})
	k.wantError("unauthorized")
	k.send("login", protocol.Credentials{Username: a.user, Password: "password-2"})
	k.wantError("credentials")
	k.send("login", protocol.Credentials{Username: "nobody_here", Password: "password-1"})
	k.wantError("credentials")
	k.send("resume", protocol.Resume{Token: "forged"})
	k.wantError("session_expired")
	k.send("register", protocol.Credentials{Username: strings.ToUpper(a.user), Password: "password-1"})
	k.wantError("taken")
	k.send("register", protocol.Credentials{Username: unique("u"), Password: "password-1"})
	k.want("auth_ok", nil)
	k.send("enter", protocol.Enter{CharacterID: a.id}) // someone else's character
	k.wantError("not_found")
	k.send("move", protocol.MoveRequest{X: 1, Y: 1})
	k.wantError("state")
	k.send("char_create", protocol.CreateCharacter{Name: unique("H"), Class: "god"})
	k.wantError("invalid")
	for range 4 {
		k.send("char_create", protocol.CreateCharacter{Name: unique("H"), Class: "mage"})
		k.want("auth_ok", nil)
	}
	k.send("char_create", protocol.CreateCharacter{Name: unique("H"), Class: "mage"})
	k.wantError("limit")
	acc, err := db.AccountByName(context.Background(), a.user)
	if err != nil || !strings.HasPrefix(acc.PasswordHash, "$argon2id$") {
		t.Fatal("password is not hashed in the database")
	}
}

func TestStaleSaveIsIgnored(t *testing.T) {
	url, db := start(t, nil)
	a := join(t, url, "mage")
	ctx, now := context.Background(), time.Now()
	acc, _ := db.AccountByName(ctx, a.user)
	c := database.Character{ID: a.id, MapID: "twin_city", X: 5, Y: 5, Level: 3, XP: 7}
	db.SaveCharacter(ctx, c, now)
	c.X, c.Level = 9, 1
	db.SaveCharacter(ctx, c, now.Add(-time.Second))
	if c, err := db.Character(ctx, acc.ID, a.id); err != nil || c.X != 5 || c.Level != 3 || c.XP != 7 {
		t.Fatalf("stale save won: %+v %v", c, err)
	}
}

func TestProgressSurvivesRelogin(t *testing.T) {
	url, _ := start(t, func(c *config.Game) {
		m := c.Monsters["moon_fox"]
		m.HP, m.XP = 1, 75 // one hit, one level
		c.Monsters["moon_fox"] = m
		k := c.Classes["warrior"]
		k.MoveSpeed = 60
		c.Classes["warrior"] = k
	})
	a := join(t, url, "warrior")
	for _, e := range a.enter.Entities {
		if e.Monster == "moon_fox" {
			a.send("attack", protocol.AttackRequest{ID: e.ID})
			break
		}
	}
	a.want("level_up", nil)
	a.send("spend", protocol.SpendRequest{Attribute: "vitality"})
	var st protocol.Stats
	for st.Points != 3 {
		a.want("stats", &st)
	}
	a.send("leave_world", nil)
	var list protocol.AuthOK
	a.want("auth_ok", &list)
	if list.Characters[0].Level != 2 {
		t.Fatalf("level was not stored: %+v", list.Characters)
	}
	a.send("enter", protocol.Enter{CharacterID: a.id})
	a.want("world_enter", &a.enter)
	got := a.enter.Stats
	if got.Level != 2 || got.XP != 5 || got.Points != 3 || got.MaxHP != st.MaxHP || a.enter.Entities == nil {
		t.Fatalf("progress lost: %+v, had %+v", got, st)
	}
}

func TestLimits(t *testing.T) {
	url, _ := start(t, func(c *config.Game) { c.Limits.AuthBurst = 2; c.Limits.AuthPerMinute = 1 })
	k := dial(t, url)
	for range 2 {
		k.send("resume", protocol.Resume{Token: "x"})
		k.wantError("session_expired")
	}
	k.send("resume", protocol.Resume{Token: "x"})
	k.wantError("rate_limited")

	k = dial(t, url)
	for range 100 {
		b, _ := protocol.Encode("ping", 1)
		k.c.Write(context.Background(), websocket.MessageText, b)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	for {
		if _, _, err := k.c.Read(ctx); err != nil {
			if ctx.Err() != nil {
				t.Fatal("flooding client was not disconnected")
			}
			return
		}
	}
}
