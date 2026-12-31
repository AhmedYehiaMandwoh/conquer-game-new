package network

import (
	"context"
	"errors"
	"log/slog"
	"regexp"
	"strings"
	"time"
	"unicode"

	"twinrealms/server/internal/database"
	"twinrealms/server/internal/protocol"
	"twinrealms/server/internal/world"
)

const (
	chatLength   = 160
	chatRate     = 0.7 // lines per second
	chatBurst    = 4
	guildSize    = 50
	inviteExpiry = 2 * time.Minute
)

var guildName = regexp.MustCompile(`^[A-Za-z][A-Za-z0-9 ]{1,18}[A-Za-z0-9]$`)

type invite struct {
	guild  database.Guild
	expiry time.Time
}

func (s *session) system(text string) {
	s.Send("chat", protocol.Chat{Channel: "system", Text: text})
}

// clean removes control characters and trims a line to its limit.
func clean(text string) string {
	r := []rune(strings.TrimSpace(strings.Map(func(r rune) rune {
		if unicode.IsControl(r) || unicode.Is(unicode.Cf, r) {
			return -1
		}
		return r
	}, text)))
	return string(r[:min(len(r), chatLength)])
}

func (s *session) chat(m protocol.Envelope) {
	r, ok := decode[protocol.ChatRequest](s, m)
	if !ok {
		return
	}
	line := protocol.Chat{Channel: r.Channel, From: s.name, Text: clean(r.Text)}
	if line.Text == "" {
		return
	}
	if !s.talk.allow(time.Now(), chatRate, chatBurst) {
		s.system("You are talking too fast.")
		return
	}
	var guild int64
	switch r.Channel {
	case "world":
	case "guild":
		g, _ := s.here().Member(s.character)
		if guild = g.ID; guild == 0 {
			s.system("You are not in a guild.")
			return
		}
	case "party":
		s.srv.mu.Lock()
		snap, ok := s.srv.snapshotLocked(s.character)
		s.srv.mu.Unlock()
		if !ok {
			s.system("You are not in a party.")
			return
		}
		s.srv.partySay(snap, 0, line)
		return
	default:
		return
	}
	for _, z := range s.srv.everywhere() {
		z.Say(guild, line)
	}
}

func (s *Server) online(character int64) *session {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.playing[character]
}

func (s *session) guild(m protocol.Envelope) {
	r, ok := decode[protocol.GuildRequest](s, m)
	if !ok {
		return
	}
	ctx, cancel := context.WithTimeout(s.ctx, dbTimeout)
	defer cancel()
	db := s.srv.db
	mine, err := db.GuildOf(ctx, s.character)
	if err != nil {
		s.internal("guild", err)
		return
	}
	name := strings.TrimSpace(r.Name)
	switch r.Action {
	case "info":
		s.srv.guildInfo(ctx, mine.ID, s)
		return
	case "create":
		s.found(ctx, mine, name)
		return
	case "accept":
		s.srv.mu.Lock()
		inv, has := s.srv.invites[s.character]
		delete(s.srv.invites, s.character)
		s.srv.mu.Unlock()
		if !has || time.Now().After(inv.expiry) {
			s.system("That invitation has expired.")
			return
		}
		switch err := db.JoinGuild(ctx, s.character, inv.guild.ID, guildSize); {
		case errors.Is(err, database.ErrMember):
			s.system("Leave your guild first.")
		case errors.Is(err, database.ErrLimit):
			s.system("That guild is full.")
		case errors.Is(err, database.ErrNotFound):
			s.system("That guild no longer exists.")
		case err != nil:
			s.internal("join guild", err)
		default:
			s.here().SetGuild(s.character, world.Guild{ID: inv.guild.ID, Name: inv.guild.Name})
			s.srv.guildSay(inv.guild.ID, s.name+" joined the guild.")
			s.srv.guildInfo(ctx, inv.guild.ID, nil)
		}
		return
	case "decline":
		s.srv.mu.Lock()
		delete(s.srv.invites, s.character)
		s.srv.mu.Unlock()
		return
	}
	if mine.ID == 0 {
		s.system("You are not in a guild.")
		return
	}
	if r.Action == "leave" {
		s.remove(ctx, mine, s.character, s.name)
		return
	}
	if r.Action != "invite" && r.Action != "kick" {
		return
	}
	if !mine.Leader {
		s.system("Only the guild leader can do that.")
		return
	}
	id, err := db.CharacterByName(ctx, name)
	if errors.Is(err, database.ErrNotFound) || id == s.character {
		s.system("There is no such player.")
		return
	} else if err != nil {
		s.internal("guild", err)
		return
	}
	theirs, err := db.GuildOf(ctx, id)
	if err != nil {
		s.internal("guild", err)
		return
	}
	if r.Action == "kick" {
		if theirs.ID != mine.ID {
			s.system("That player is not in your guild.")
			return
		}
		s.remove(ctx, mine, id, name)
		return
	}
	other := s.srv.online(id)
	if other == nil {
		s.system(name + " is not online.")
		return
	}
	if theirs.ID != 0 {
		s.system(name + " is already in a guild.")
		return
	}
	s.srv.mu.Lock()
	s.srv.invites[id] = invite{mine, time.Now().Add(inviteExpiry)}
	s.srv.mu.Unlock()
	other.Send("guild_invite", map[string]string{"guild": mine.Name, "from": s.name})
	s.system("Invitation sent to " + name + ".")
}

func (s *session) found(ctx context.Context, mine database.Guild, name string) {
	c := s.srv.cfg.Combat
	_, level := s.here().Member(s.character)
	switch {
	case mine.ID != 0:
		s.system("Leave your guild first.")
		return
	case !guildName.MatchString(name):
		s.system("A guild name has 3 to 20 letters, digits or spaces.")
		return
	case level < c.GuildLevel:
		s.system("Founding a guild needs a higher level.")
		return
	case !s.here().Pay(s.character, c.GuildCost):
		s.system("You do not have enough gold.")
		return
	}
	id, err := s.srv.db.CreateGuild(ctx, s.character, name)
	if err != nil {
		s.here().Pay(s.character, -c.GuildCost)
		if errors.Is(err, database.ErrTaken) {
			s.system("That guild name is taken.")
		} else {
			s.internal("create guild", err)
		}
		return
	}
	s.here().SetGuild(s.character, world.Guild{ID: id, Name: name})
	s.system("You founded " + name + ".")
	s.srv.guildInfo(ctx, id, nil)
}

// remove takes a character out of a guild and tells everyone involved.
func (s *session) remove(ctx context.Context, g database.Guild, id int64, name string) {
	if err := s.srv.db.LeaveGuild(ctx, id, g.ID); err != nil {
		s.internal("leave guild", err)
		return
	}
	s.srv.guildSay(g.ID, name+" left the guild.")
	for _, z := range s.srv.everywhere() {
		z.SetGuild(id, world.Guild{})
	}
	if other := s.srv.online(id); other != nil {
		other.Send("guild_info", protocol.Guild{Members: []protocol.GuildMember{}})
	}
	s.srv.guildInfo(ctx, g.ID, nil)
}

func (s *Server) guildSay(guild int64, text string) {
	for _, z := range s.everywhere() {
		z.Say(guild, protocol.Chat{Channel: "guild", Text: text})
	}
}

// guildInfo sends the member list to one session, or to every member online.
func (s *Server) guildInfo(ctx context.Context, guild int64, to *session) {
	info := protocol.Guild{Members: []protocol.GuildMember{}}
	if guild == 0 {
		to.Send("guild_info", info)
		return
	}
	list, err := s.db.GuildMembers(ctx, guild)
	if err != nil {
		slog.Error("guild members", "err", err)
		return
	}
	leads := map[*session]bool{}
	for _, m := range list {
		on := s.online(m.ID)
		if on != nil {
			leads[on] = m.Leader
			if g, _ := on.zoneMember(m.ID); g.ID == guild {
				info.Name = g.Name
			}
		}
		info.Members = append(info.Members, protocol.GuildMember{Name: m.Name, Class: m.Class, Level: m.Level, Leader: m.Leader, Online: on != nil})
	}
	for on, leader := range leads {
		if to == nil || on == to {
			info.Leader = leader
			on.Send("guild_info", info)
		}
	}
}

// zoneMember is safe to call from other sessions: it asks the zones, not the session.
func (s *session) zoneMember(id int64) (g world.Guild, level int) {
	for _, z := range s.srv.everywhere() {
		if g, level = z.Member(id); level > 0 {
			return
		}
	}
	return
}
