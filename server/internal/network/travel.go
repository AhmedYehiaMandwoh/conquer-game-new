package network

import (
	"twinrealms/server/internal/trial"
	"twinrealms/server/internal/world"
)

// OpenTrials offers the Co-Solo Trial. Call it before the first connection.
func (s *Server) OpenTrials(h *trial.Hall) { s.trials = h }

// everywhere lists the open world and every running instance.
func (s *Server) everywhere() (all []*world.Zone) {
	for _, z := range s.zones {
		all = append(all, z)
	}
	if s.trials != nil {
		all = append(all, s.trials.Zones()...)
	}
	return
}

// here is the zone the player is in, or nil.
func (s *session) here() *world.Zone {
	s.place.Lock()
	defer s.place.Unlock()
	return s.zone
}

// The methods below make a session a trial.Guest. They are safe to call from any goroutine
// once the player has entered the world.

func (s *session) Character() int64 { return s.character }

func (s *session) Name() string { return s.name }

func (s *session) Level() (level int) {
	if z := s.here(); z != nil {
		_, level = z.Member(s.character)
	}
	return
}

// Travel moves the player to another zone without leaving the world.
func (s *session) Travel(to *world.Zone, ready func(*world.Player)) bool {
	s.place.Lock()
	defer s.place.Unlock()
	if s.zone == nil || s.zone == to {
		return false
	}
	p := s.zone.Take(s.character)
	if p == nil {
		return false
	}
	ready(p)
	if to.Join(p) {
		s.zone = to
		return true
	}
	// the destination closed: back to where the player came from
	p.Visit(p.Pos, nil)
	s.zone.Join(p)
	return false
}
