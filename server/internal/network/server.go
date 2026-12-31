// Package network terminates WebSocket connections and turns frames into game calls.
package network

import (
	"context"
	"encoding/json"
	"fmt"
	"log/slog"
	"net"
	"net/http"
	"sync"
	"time"

	"github.com/coder/websocket"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/database"
	"twinrealms/server/internal/royale"
	"twinrealms/server/internal/trial"
	"twinrealms/server/internal/world"
)

type Server struct {
	cfg   *config.Game
	db    *database.DB
	zones map[string]*world.Zone
	ctx   context.Context
	auth  *ipLimiter

	mu       sync.Mutex
	conns    int
	accounts map[int64]*session // one live session per account
	playing  map[int64]*session // by character, while in the world
	invites  map[int64]invite   // guild invitations by invited character
	wg       sync.WaitGroup

	// parties live only while their members do, so they are kept here and not
	// in PostgreSQL
	parties      map[string]*party
	partyOf      map[int64]*party
	partyInvites map[int64]partyInvite // by invited character
	lastParty    int
	partyRules   config.Party
	trials       *trial.Hall  // nil without trials
	matches      *royale.Hall // nil without Last Banner
}

func New(ctx context.Context, cfg *config.Game, db *database.DB, zones map[string]*world.Zone) (*Server, error) {
	if zones[cfg.StartMap] == nil {
		return nil, fmt.Errorf("start map %q does not exist", cfg.StartMap)
	}
	return &Server{cfg: cfg, db: db, zones: zones, ctx: ctx, accounts: map[int64]*session{}, playing: map[int64]*session{}, invites: map[int64]invite{},
		parties: map[string]*party{}, partyOf: map[int64]*party{}, partyInvites: map[int64]partyInvite{}, partyRules: cfg.Party,
		auth: newIPLimiter(cfg.Limits.AuthPerMinute, cfg.Limits.AuthBurst)}, nil
}

func (s *Server) Handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /ws", s.serveWS)
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, _ *http.Request) {
		online := 0
		for _, z := range s.everywhere() {
			online += z.Count()
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(map[string]any{"status": "ok", "online": online})
	})
	return mux
}

// Wait blocks until every session saved its character.
func (s *Server) Wait() { s.wg.Wait() }

func (s *Server) serveWS(w http.ResponseWriter, r *http.Request) {
	s.mu.Lock()
	if s.ctx.Err() != nil || s.conns >= s.cfg.Limits.MaxConnections {
		s.mu.Unlock()
		http.Error(w, "server full", http.StatusServiceUnavailable)
		return
	}
	s.conns++
	s.wg.Add(1)
	s.mu.Unlock()
	defer func() {
		s.mu.Lock()
		s.conns--
		s.mu.Unlock()
		s.wg.Done()
	}()
	c, err := websocket.Accept(w, r, nil) // rejects cross-origin browser pages
	if err != nil {
		return
	}
	c.SetReadLimit(4096)
	ip, _, _ := net.SplitHostPort(r.RemoteAddr)
	ctx, cancel := context.WithCancel(s.ctx)
	ses := &session{srv: s, conn: c, ip: ip, ctx: ctx, cancel: cancel,
		out: make(chan []byte, 256), done: make(chan struct{}),
		rate: bucket{s.cfg.Limits.MessageBurst, time.Now()}, talk: bucket{chatBurst, time.Now()}}
	ses.run()
}

// claim makes ses the account's only session, waiting for an older one to save and leave.
func (s *Server) claim(id int64, ses *session) error {
	for {
		s.mu.Lock()
		old := s.accounts[id]
		if old == nil || old == ses {
			s.accounts[id] = ses
			s.mu.Unlock()
			return nil
		}
		s.mu.Unlock()
		slog.Info("replacing session", "account", id)
		old.kick("replaced", "This account signed in from another location.")
		select {
		case <-old.done:
		case <-ses.ctx.Done():
			return ses.ctx.Err()
		}
	}
}

func (s *Server) release(ses *session) {
	s.mu.Lock()
	if s.accounts[ses.account] == ses {
		delete(s.accounts, ses.account)
	}
	s.mu.Unlock()
}
