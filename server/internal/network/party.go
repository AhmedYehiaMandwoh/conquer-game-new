package network

import (
	"context"
	"errors"
	"fmt"
	"strings"
	"time"

	"twinrealms/server/internal/database"
	"twinrealms/server/internal/protocol"
	"twinrealms/server/internal/trial"
)

// A party is a live group of players: it is made, joined, handed over and
// disbanded while they are online, so it lives in memory only. Nothing about a
// party outlives the sessions in it, which is why there is no table for it.
type party struct {
	id      string
	leader  int64
	members []int64 // the leader first, then in the order they joined
}

// partyInvite is one waiting invitation, held for the invited character.
type partyInvite struct {
	party  string
	from   int64
	expiry time.Time
}

// partySnapshot is a party copied under the lock, safe to read afterwards.
type partySnapshot struct {
	id      string
	leader  int64
	members []int64
}

// snapshotLocked copies the party of a character. The caller holds s.mu.
func (s *Server) snapshotLocked(id int64) (partySnapshot, bool) {
	p := s.partyOf[id]
	if p == nil {
		return partySnapshot{}, false
	}
	return partySnapshot{id: p.id, leader: p.leader, members: append([]int64(nil), p.members...)}, true
}

// view builds the message for one member: only they learn whether they lead.
func (s *Server) view(snap partySnapshot, me int64) protocol.Party {
	v := protocol.Party{ID: snap.id, Max: s.partyRules.Max, Leader: snap.leader == me, Members: []protocol.PartyMember{}}
	for _, id := range snap.members {
		on := s.online(id)
		if on == nil {
			continue
		}
		_, level := on.zoneMember(id)
		v.Members = append(v.Members, protocol.PartyMember{ID: id, Name: on.name, Level: level, Leader: id == snap.leader})
	}
	return v
}

// tell sends the party as it now stands to every member in it.
func (s *Server) tell(snap partySnapshot) {
	for _, id := range snap.members {
		if on := s.online(id); on != nil {
			on.Send("party", s.view(snap, id))
		}
	}
}

// emptyParty is what a player who is in no party is sent.
func (s *Server) emptyParty() protocol.Party {
	return protocol.Party{Max: s.partyRules.Max, Members: []protocol.PartyMember{}}
}

// sendParty answers one member with the party as it now stands.
func (s *Server) sendParty(to *session, me int64) {
	s.mu.Lock()
	snap, ok := s.snapshotLocked(me)
	s.mu.Unlock()
	if !ok {
		to.Send("party", s.emptyParty())
		return
	}
	to.Send("party", s.view(snap, me))
}

// partySay carries a line to every member, wherever they are. except leaves
// one out, for news that is about them.
func (s *Server) partySay(snap partySnapshot, except int64, line protocol.Chat) {
	for _, id := range snap.members {
		if id == except {
			continue
		}
		if on := s.online(id); on != nil {
			on.Send("chat", line)
		}
	}
}

// partyMembers is the party as the trial hall sees it. It is what makes a
// party a group in the trial without the hall keeping a list of its own.
func (s *session) Party() (trial.PartyView, bool) {
	s.srv.mu.Lock()
	snap, ok := s.srv.snapshotLocked(s.character)
	s.srv.mu.Unlock()
	if !ok {
		return trial.PartyView{}, false
	}
	v := trial.PartyView{ID: snap.id, Leader: snap.leader}
	for _, id := range snap.members {
		if on := s.srv.online(id); on != nil {
			v.Members = append(v.Members, on)
		}
	}
	return v, true
}

// partyCommand answers one party request. It runs on the player's own goroutine.
func (s *session) partyCommand(m protocol.Envelope) {
	r, ok := decode[protocol.PartyRequest](s, m)
	if !ok {
		return
	}
	name := strings.TrimSpace(r.Name)
	switch r.Action {
	case "info":
		s.srv.sendParty(s, s.character)
	case "create":
		s.createParty()
	case "invite":
		s.inviteToParty(name)
	case "accept":
		s.answerPartyInvite(true)
	case "decline":
		s.answerPartyInvite(false)
	case "leave":
		s.leaveParty(false)
	case "kick":
		s.kickFromParty(name)
	case "promote":
		s.promoteInParty(name)
	default:
		s.system("Unknown party action.")
	}
}

// player finds a character by name. It reports database.ErrNotFound when no
// such character exists.
func (s *session) player(name string) (int64, error) {
	ctx, cancel := context.WithTimeout(s.ctx, dbTimeout)
	defer cancel()
	return s.srv.db.CharacterByName(ctx, name)
}

// find resolves the name in a party request, answering the player itself when
// the name is empty, unknown or their own.
func (s *session) find(name string) (int64, bool) {
	if name == "" {
		s.system("Name the player you mean.")
		return 0, false
	}
	id, err := s.player(name)
	switch {
	case errors.Is(err, database.ErrNotFound) || id == s.character:
		s.system("There is no such player.")
		return 0, false
	case err != nil:
		s.internal("find player", err)
		return 0, false
	}
	return id, true
}

// partyNote is party news for one player: it belongs on the party channel,
// where a player reading party chat expects it.
func (s *session) partyNote(text string) {
	s.Send("chat", protocol.Chat{Channel: "party", Text: text})
}

func (s *session) createParty() {
	s.srv.mu.Lock()
	if s.srv.partyOf[s.character] != nil {
		s.srv.mu.Unlock()
		s.system("You are already in a party.")
		return
	}
	s.srv.lastParty++
	p := &party{id: fmt.Sprintf("p%d", s.srv.lastParty), leader: s.character, members: []int64{s.character}}
	s.srv.parties[p.id] = p
	s.srv.partyOf[s.character] = p
	delete(s.srv.partyInvites, s.character) // an invitation is moot once you have a party
	s.srv.mu.Unlock()
	s.system(fmt.Sprintf("Your party is ready. It takes %d players; invite them by name.", s.srv.partyRules.Max))
	s.srv.sendParty(s, s.character)
}

func (s *session) inviteToParty(name string) {
	s.srv.mu.Lock()
	snap, in := s.srv.snapshotLocked(s.character)
	s.srv.mu.Unlock()
	switch {
	case !in:
		s.system("You are not in a party.")
		return
	case snap.leader != s.character:
		s.system("Only the party leader can invite.")
		return
	}
	id, ok := s.find(name)
	if !ok {
		return
	}
	other := s.srv.online(id)
	if other == nil {
		s.system(name + " is not online.")
		return
	}
	s.srv.mu.Lock()
	switch {
	case s.srv.partyOf[id] != nil:
		s.srv.mu.Unlock()
		s.system(name + " is already in a party.")
		return
	case len(snap.members) >= s.srv.partyRules.Max:
		s.srv.mu.Unlock()
		s.system("Your party is full.")
		return
	}
	s.srv.partyInvites[id] = partyInvite{party: snap.id, from: s.character, expiry: time.Now().Add(time.Duration(s.srv.partyRules.InviteWait))}
	s.srv.mu.Unlock()
	other.Send("party_invite", protocol.PartyInvite{Party: snap.id, From: s.name})
	s.system("Invitation sent to " + name + ".")
}

func (s *session) answerPartyInvite(accept bool) {
	s.srv.mu.Lock()
	inv, has := s.srv.partyInvites[s.character]
	delete(s.srv.partyInvites, s.character)
	s.srv.mu.Unlock()
	if !has || time.Now().After(inv.expiry) {
		s.partyNote("That invitation has expired.")
		return
	}
	if !accept {
		if leader := s.srv.online(inv.from); leader != nil {
			leader.partyNote(s.name + " declined your invitation.")
		}
		return
	}
	s.srv.mu.Lock()
	p := s.srv.parties[inv.party]
	switch {
	case p == nil:
		s.srv.mu.Unlock()
		s.system("That party no longer exists.")
		return
	case s.srv.partyOf[s.character] != nil:
		s.srv.mu.Unlock()
		s.system("You are already in a party.")
		return
	case len(p.members) >= s.srv.partyRules.Max:
		s.srv.mu.Unlock()
		s.system("That party is full.")
		return
	}
	p.members = append(p.members, s.character)
	s.srv.partyOf[s.character] = p
	snap := partySnapshot{id: p.id, leader: p.leader, members: append([]int64(nil), p.members...)}
	s.srv.mu.Unlock()
	s.srv.partySay(snap, s.character, protocol.Chat{Channel: "party", Text: s.name + " joined the party."})
	s.srv.tell(snap)
}

// leaveParty takes a character out of its party, handing the lead on or
// disbanding the party when the last member goes. The caller is told through
// dropParty, so a closing connection takes the same path.
func (s *session) leaveParty(quiet bool) {
	snap, left, lead, gone := s.srv.dropParty(s.character)
	if !left {
		if !quiet {
			s.system("You are not in a party.")
		}
		return
	}
	if gone {
		if !quiet {
			s.partyNote("Your party is disbanded.")
			s.Send("party", s.srv.emptyParty())
		}
		return
	}
	if !quiet {
		s.Send("party", s.srv.emptyParty())
	}
	s.srv.partySay(snap, s.character, protocol.Chat{Channel: "party", Text: s.name + " left the party."})
	if lead != 0 {
		if on := s.srv.online(lead); on != nil {
			s.srv.partySay(snap, 0, protocol.Chat{Channel: "party", Text: on.name + " is now the leader."})
		}
	}
	s.srv.tell(snap)
}

// dropParty removes a character from its party and reports what happened: the
// party as it stands now, whether there was one, the new leader if the lead
// changed hands, and whether the party is gone. It is safe on a closing
// session, which is why leaving the world goes through it.
func (s *Server) dropParty(id int64) (snap partySnapshot, left bool, lead int64, gone bool) {
	s.mu.Lock()
	defer s.mu.Unlock()
	p := s.partyOf[id]
	if p == nil {
		return partySnapshot{}, false, 0, false
	}
	delete(s.partyOf, id)
	p.members = remove(p.members, id)
	if len(p.members) == 0 {
		delete(s.parties, p.id)
		return partySnapshot{id: p.id, leader: p.leader}, true, 0, true
	}
	if p.leader == id {
		p.leader = p.members[0]
		lead = p.leader
	}
	return partySnapshot{id: p.id, leader: p.leader, members: append([]int64(nil), p.members...)}, true, lead, false
}

// remove takes one id out of a list, keeping the order.
func remove(ids []int64, id int64) []int64 {
	out := ids[:0]
	for _, other := range ids {
		if other != id {
			out = append(out, other)
		}
	}
	return out
}

func (s *session) kickFromParty(name string) {
	s.srv.mu.Lock()
	snap, in := s.srv.snapshotLocked(s.character)
	s.srv.mu.Unlock()
	switch {
	case !in:
		s.system("You are not in a party.")
		return
	case snap.leader != s.character:
		s.system("Only the party leader can do that.")
		return
	}
	id, ok := s.find(name)
	if !ok {
		return
	}
	if !contains(snap.members, id) {
		s.system(name + " is not in your party.")
		return
	}
	now, _, _, gone := s.srv.dropParty(id)
	if gone {
		return
	}
	if other := s.srv.online(id); other != nil {
		other.partyNote("You were removed from the party.")
		other.Send("party", s.srv.emptyParty())
	}
	s.srv.partySay(now, id, protocol.Chat{Channel: "party", Text: name + " was removed from the party."})
	s.srv.tell(now)
}

func (s *session) promoteInParty(name string) {
	s.srv.mu.Lock()
	snap, in := s.srv.snapshotLocked(s.character)
	s.srv.mu.Unlock()
	switch {
	case !in:
		s.system("You are not in a party.")
		return
	case snap.leader != s.character:
		s.system("Only the party leader can do that.")
		return
	}
	id, ok := s.find(name)
	if !ok {
		return
	}
	s.srv.mu.Lock()
	p := s.srv.partyOf[id]
	if p == nil || p.id != snap.id {
		s.srv.mu.Unlock()
		s.system(name + " is not in your party.")
		return
	}
	p.leader = id
	p.members = append([]int64{id}, remove(p.members, id)...)
	now := partySnapshot{id: p.id, leader: p.leader, members: append([]int64(nil), p.members...)}
	s.srv.mu.Unlock()
	s.srv.partySay(now, 0, protocol.Chat{Channel: "party", Text: name + " is now the leader."})
	s.srv.tell(now)
}

func contains(ids []int64, id int64) bool {
	for _, other := range ids {
		if other == id {
			return true
		}
	}
	return false
}
