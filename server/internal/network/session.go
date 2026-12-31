package network

import (
	"context"
	"encoding/json"
	"errors"
	"log/slog"
	"strconv"
	"sync"
	"time"

	"github.com/coder/websocket"

	"twinrealms/server/internal/auth"
	"twinrealms/server/internal/config"
	"twinrealms/server/internal/database"
	"twinrealms/server/internal/protocol"
	"twinrealms/server/internal/world"
)

const (
	dbTimeout   = 5 * time.Second
	idleTimeout = 45 * time.Second // clients ping every 10 s
)

type session struct {
	srv    *Server
	conn   *websocket.Conn
	ip     string
	ctx    context.Context
	cancel context.CancelFunc
	out    chan []byte
	done   chan struct{} // closed after the character is saved
	rate   bucket
	once   sync.Once

	// touched only by the reader goroutine
	greeted   bool
	account   int64
	token     string
	character int64
	name      string
	talk      bucket

	place sync.Mutex // guards zone: a trial moves players from other goroutines
	zone  *world.Zone
}

// Send queues a frame. A client too slow to drain its queue is dropped.
func (s *session) Send(kind string, payload any) {
	b, err := protocol.Encode(kind, payload)
	if err != nil {
		slog.Error("encode", "type", kind, "err", err)
		return
	}
	select {
	case s.out <- b:
	case <-s.ctx.Done():
	default:
		slog.Warn("client too slow, dropping", "ip", s.ip)
		s.cancel()
	}
}

func (s *session) fail(code, msg string) { s.Send("error", protocol.Error{Code: code, Message: msg}) }

// kick tells the client why and closes shortly after, so the notice gets out.
func (s *session) kick(code, msg string) {
	s.once.Do(func() {
		s.Send("kicked", protocol.Error{Code: code, Message: msg})
		time.AfterFunc(200*time.Millisecond, s.cancel)
	})
}

func (s *session) run() {
	defer close(s.done)
	go s.write()
	s.read()
	s.cancel()
	s.leave()
	if s.account != 0 {
		s.srv.release(s)
	}
	s.conn.Close(websocket.StatusNormalClosure, "")
}

func (s *session) write() {
	for {
		select {
		case <-s.ctx.Done():
			return
		case b := <-s.out:
			ctx, cancel := context.WithTimeout(s.ctx, 10*time.Second)
			err := s.conn.Write(ctx, websocket.MessageText, b)
			cancel()
			if err != nil {
				s.cancel()
				return
			}
		}
	}
}

func (s *session) read() {
	for {
		ctx, cancel := context.WithTimeout(s.ctx, idleTimeout)
		_, b, err := s.conn.Read(ctx)
		cancel()
		if err != nil {
			return
		}
		l := s.srv.cfg.Limits
		if !s.rate.allow(time.Now(), l.MessagesPerSecond, l.MessageBurst) {
			slog.Warn("message flood", "ip", s.ip, "account", s.account)
			s.conn.Close(websocket.StatusPolicyViolation, "too many messages")
			return
		}
		var m protocol.Envelope
		if json.Unmarshal(b, &m) != nil {
			s.fail("bad_message", "Malformed message.")
			continue
		}
		s.handle(m)
	}
}

func decode[T any](s *session, m protocol.Envelope) (v T, ok bool) {
	if json.Unmarshal(m.Data, &v) != nil {
		s.fail("bad_message", "Malformed message.")
		return v, false
	}
	return v, true
}

func (s *session) handle(m protocol.Envelope) {
	if !s.greeted {
		h, ok := decode[protocol.Hello](s, m)
		if !ok {
			return
		}
		if m.Type != "hello" || h.Version != protocol.Version {
			// name the version, so an old server and an old client can be told apart
			s.fail("version", "Server and client do not match: this server speaks protocol "+strconv.Itoa(protocol.Version)+". Update the game client.")
			return
		}
		s.greeted = true
		s.Send("welcome", map[string]int{"version": protocol.Version})
		return
	}
	switch m.Type {
	case "ping":
		s.Send("pong", m.Data)
		return
	case "register", "login", "resume":
		if s.account != 0 {
			s.fail("state", "Already signed in.")
			return
		}
		s.authenticate(m)
		return
	}
	if s.account == 0 {
		s.fail("unauthorized", "Please sign in first.")
		return
	}
	switch m.Type {
	case "char_create":
		s.createCharacter(m)
	case "enter":
		s.enter(m)
	case "leave_world":
		s.leave()
		s.sendCharacters()
	case "logout":
		ctx, cancel := context.WithTimeout(s.ctx, dbTimeout)
		defer cancel()
		if err := s.srv.db.EndSession(ctx, auth.HashToken(s.token)); err != nil {
			slog.Error("end session", "err", err)
		}
		s.kick("logout", "Signed out.")
	case "move", "run", "jump", "attack", "cast", "revive", "spend", "talk", "pickup", "use", "discard", "unequip", "swap",
		"buy", "sell", "temper", "quest_accept", "quest_finish", "chat", "guild", "party", "trial":
		if s.here() == nil {
			s.fail("state", "Not in the world.")
			return
		}
		s.play(m)
	default:
		s.fail("unknown", "Unknown message type.")
	}
}

// play forwards in-world requests; the zone decides whether they are possible.
func (s *session) play(m protocol.Envelope) {
	switch m.Type {
	case "move":
		if r, ok := decode[protocol.MoveRequest](s, m); ok {
			s.here().Move(s.character, world.Vec{X: r.X, Y: r.Y})
		}
	case "run":
		if r, ok := decode[protocol.RunRequest](s, m); ok {
			s.here().Hurry(s.character, r.On)
		}
	case "attack":
		if r, ok := decode[protocol.AttackRequest](s, m); ok {
			s.here().Attack(s.character, r.ID)
		}
	case "spend":
		if r, ok := decode[protocol.SpendRequest](s, m); ok {
			s.here().Spend(s.character, r.Attribute)
		}
	case "revive":
		s.here().Revive(s.character)
	case "jump":
		if r, ok := decode[protocol.MoveRequest](s, m); ok {
			s.here().Jump(s.character, world.Vec{X: r.X, Y: r.Y})
		}
	case "cast":
		if r, ok := decode[protocol.CastRequest](s, m); ok {
			s.here().Cast(s.character, r.Skill, r.Target)
		}
	case "talk":
		if r, ok := decode[protocol.AttackRequest](s, m); ok {
			s.here().Talk(s.character, r.ID)
		}
	case "pickup":
		if r, ok := decode[protocol.AttackRequest](s, m); ok {
			s.here().Pickup(s.character, r.ID)
		}
	case "use":
		if r, ok := decode[protocol.SlotRequest](s, m); ok {
			s.here().Use(s.character, r.Slot)
		}
	case "discard":
		if r, ok := decode[protocol.SlotRequest](s, m); ok {
			s.here().Discard(s.character, r.Slot)
		}
	case "unequip":
		if r, ok := decode[protocol.UnequipRequest](s, m); ok {
			s.here().Unequip(s.character, r.Gear)
		}
	case "swap":
		if r, ok := decode[protocol.SwapRequest](s, m); ok {
			s.here().Swap(s.character, r.From, r.To)
		}
	case "buy":
		if r, ok := decode[protocol.TradeRequest](s, m); ok {
			s.here().Buy(s.character, r.NPC, r.Item, r.N)
		}
	case "sell":
		if r, ok := decode[protocol.TradeRequest](s, m); ok {
			s.here().Sell(s.character, r.NPC, r.Slot, r.N)
		}
	case "temper":
		if r, ok := decode[protocol.TradeRequest](s, m); ok {
			s.here().Temper(s.character, r.NPC)
		}
	case "trial":
		if r, ok := decode[protocol.TrialRequest](s, m); ok && s.srv.trials != nil {
			s.srv.trials.Handle(s, r)
		}
	case "quest_accept":
		if r, ok := decode[protocol.QuestRequest](s, m); ok {
			s.here().AcceptQuest(s.character, r.ID)
		}
	case "quest_finish":
		if r, ok := decode[protocol.QuestRequest](s, m); ok {
			s.here().FinishQuest(s.character, r.ID)
		}
	case "chat":
		s.chat(m)
	case "guild":
		s.guild(m)
	case "party":
		s.partyCommand(m)
	}
}

func (s *session) internal(what string, err error) {
	slog.Error(what, "account", s.account, "err", err)
	s.fail("internal", "Server error. Please try again.")
}

func (s *session) authenticate(m protocol.Envelope) {
	if !s.srv.auth.allow(s.ip) {
		s.fail("rate_limited", "Too many attempts. Please wait a moment.")
		return
	}
	ctx, cancel := context.WithTimeout(s.ctx, 15*time.Second)
	defer cancel()
	db := s.srv.db
	var acc database.Account
	var err error
	token := ""
	if m.Type == "resume" {
		r, ok := decode[protocol.Resume](s, m)
		if !ok {
			return
		}
		token = r.Token
		acc, err = db.AccountBySession(ctx, auth.HashToken(token))
		if errors.Is(err, database.ErrNotFound) {
			s.fail("session_expired", "Your session expired. Please sign in again.")
			return
		}
	} else {
		c, ok := decode[protocol.Credentials](s, m)
		if !ok {
			return
		}
		if m.Type == "register" {
			if err := auth.ValidateCredentials(c.Username, c.Password); err != nil {
				s.fail("invalid", err.Error())
				return
			}
			acc.ID, err = db.CreateAccount(ctx, c.Username, auth.HashPassword(c.Password))
			if errors.Is(err, database.ErrTaken) {
				s.fail("taken", "That username is already taken.")
				return
			}
		} else {
			acc, err = db.AccountByName(ctx, c.Username)
			if err == nil || errors.Is(err, database.ErrNotFound) {
				if len(c.Password) > 72 || !auth.VerifyPassword(c.Password, acc.PasswordHash) {
					slog.Info("failed login", "ip", s.ip)
					s.fail("credentials", "Wrong username or password.")
					return
				}
			}
		}
	}
	if err != nil {
		s.internal("authenticate", err)
		return
	}
	if acc.Banned {
		s.fail("banned", "This account is suspended.")
		return
	}
	if err := s.srv.claim(acc.ID, s); err != nil {
		return
	}
	s.account = acc.ID // from here run() releases the claim
	if m.Type != "resume" {
		token = auth.NewToken()
		ttl := time.Duration(s.srv.cfg.SessionHours) * time.Hour
		if err := db.StartSession(ctx, acc.ID, auth.HashToken(token), ttl); err != nil {
			s.internal("start session", err)
			s.cancel()
			return
		}
	}
	s.token = token
	slog.Info("signed in", "account", acc.ID, "how", m.Type)
	s.sendCharacters()
}

func public(c database.Character) protocol.Character {
	return protocol.Character{ID: c.ID, Name: c.Name, Class: c.Class, Appearance: c.Appearance, Level: c.Level}
}

func (s *session) sendCharacters() {
	ctx, cancel := context.WithTimeout(s.ctx, dbTimeout)
	defer cancel()
	list, err := s.srv.db.Characters(ctx, s.account)
	if err != nil {
		s.internal("list characters", err)
		return
	}
	msg := protocol.AuthOK{Token: s.token, Characters: []protocol.Character{}, Looks: map[string][]int{}}
	for _, c := range list {
		msg.Characters = append(msg.Characters, public(c))
	}
	for name, c := range s.srv.cfg.Classes {
		if looks := s.srv.cfg.Looks(name); len(looks) < s.srv.cfg.Appearances {
			msg.Looks[name] = looks
		}
		if c.Flame != "" {
			if msg.Flames == nil {
				msg.Flames = map[string]string{}
			}
			msg.Flames[name] = c.Flame
		}
	}
	s.Send("auth_ok", msg)
}

func (s *session) createCharacter(m protocol.Envelope) {
	r, ok := decode[protocol.CreateCharacter](s, m)
	if !ok {
		return
	}
	if err := auth.ValidateCharacterName(r.Name); err != nil {
		s.fail("invalid", err.Error())
		return
	}
	cfg := s.srv.cfg
	if _, ok := cfg.Classes[r.Class]; !ok || r.Appearance < 0 || r.Appearance >= cfg.Appearances {
		s.fail("invalid", "Unknown class or appearance.")
		return
	}
	if !cfg.AllowsAppearance(r.Class, r.Appearance) {
		s.fail("invalid", "That class is not played with that appearance.")
		return
	}
	ctx, cancel := context.WithTimeout(s.ctx, dbTimeout)
	defer cancel()
	spawn := s.srv.zones[cfg.StartMap].Map.Spawn
	err := s.srv.db.CreateCharacter(ctx, s.account, database.Character{Name: r.Name, Class: r.Class,
		Appearance: r.Appearance, MapID: cfg.StartMap, X: spawn.X, Y: spawn.Y}, cfg.MaxCharacters)
	switch {
	case errors.Is(err, database.ErrTaken):
		s.fail("taken", "That character name is already taken.")
	case errors.Is(err, database.ErrLimit):
		s.fail("limit", "You have no free character slots.")
	case err != nil:
		s.internal("create character", err)
	default:
		s.sendCharacters()
	}
}

func (s *session) enter(m protocol.Envelope) {
	r, ok := decode[protocol.Enter](s, m)
	if !ok {
		return
	}
	if s.here() != nil {
		s.fail("state", "Already in the world.")
		return
	}
	ctx, cancel := context.WithTimeout(s.ctx, dbTimeout)
	defer cancel()
	// The row is read first even for a player who is in a match, because this read is
	// also what proves the character belongs to this account. Nothing is written.
	c, err := s.srv.db.Character(ctx, s.account, r.CharacterID)
	if errors.Is(err, database.ErrNotFound) {
		s.fail("not_found", "Character not found.")
		return
	} else if err != nil {
		s.internal("load character", err)
		return
	}
	// A character who is in a match comes back to the body he left, not to the row:
	// nothing was saved when his connection went, so the row is still the original.
	if h := s.srv.matches; h != nil {
		if z, info, ok := h.Rejoin(c.ID, s); ok {
			s.character, s.name = info.ID, info.Name
			s.place.Lock()
			s.zone = z
			s.place.Unlock()
			s.srv.mu.Lock()
			s.srv.playing[info.ID] = s
			s.srv.mu.Unlock()
			slog.Info("entered a match", "character", info.ID, "map", z.Map.ID)
			return
		}
	}
	cfg := s.srv.cfg
	if look := cfg.Appearance(c.Class, c.Appearance); look != c.Appearance {
		// the class lost this look: the character keeps its name, class, level and gear
		if err := s.srv.db.SetAppearance(ctx, c.ID, look); err != nil {
			slog.Error("migrate appearance", "character", c.ID, "err", err)
		}
		c.Appearance = look
	}
	class, ok := cfg.Classes[c.Class]
	if !ok {
		s.internal("load character", errors.New("class missing from config: "+c.Class))
		return
	}
	z := s.srv.zones[c.MapID]
	if z == nil { // the map was removed from the data
		z = s.srv.zones[cfg.StartMap]
		c.X, c.Y = z.Map.Spawn.X, z.Map.Spawn.Y
	}
	p := world.NewPlayer(public(c), world.Vec{X: c.X, Y: c.Y}, class, s, c.HP, c.MP)
	p.XP, p.Points = c.XP, c.Points
	p.Spent = config.Attributes{Strength: c.Strength, Agility: c.Agility, Vitality: c.Vitality, Spirit: c.Spirit}
	if p.Own, err = world.Restore(cfg, c.Class, c.Gold, c.State); err != nil {
		s.internal("load belongings", err)
		return
	}
	g, err := s.srv.db.GuildOf(ctx, c.ID)
	if err != nil {
		s.internal("load guild", err)
		return
	}
	p.Guild = world.Guild{ID: g.ID, Name: g.Name}
	if z.Join(p) {
		s.character, s.name = c.ID, c.Name
		s.place.Lock()
		s.zone = z
		s.place.Unlock()
		s.srv.mu.Lock()
		s.srv.playing[c.ID] = s
		s.srv.mu.Unlock()
		slog.Info("entered world", "character", c.ID, "map", z.Map.ID)
	}
}

func (s *session) leave() {
	if s.here() == nil {
		return
	}
	s.srv.mu.Lock()
	delete(s.srv.playing, s.character)
	delete(s.srv.invites, s.character)
	delete(s.srv.partyInvites, s.character)
	s.srv.mu.Unlock()
	s.leaveParty(true) // a party outlives the player who left it
	if s.srv.matches != nil && s.srv.matches.InMatch(s.character) {
		// In a match the body stays in the arena without a connection, and nothing is
		// saved: the account is what the drop wrote until the result pays the prize.
		// Everything above still had to happen, or the server keeps a dead session
		// online, invites a corpse to guilds and leaves a ghost in its party.
		s.place.Lock()
		s.zone = nil
		s.place.Unlock()
		if s.srv.trials != nil {
			s.srv.trials.Drop(s.character)
		}
		return
	}
	s.place.Lock()
	snap, ok := s.zone.Leave(s.character)
	s.zone = nil
	s.place.Unlock()
	if s.srv.trials != nil {
		s.srv.trials.Drop(s.character)
	}
	if !ok {
		return
	}
	// not s.ctx: the connection is usually gone by now
	ctx, cancel := context.WithTimeout(context.Background(), dbTimeout)
	defer cancel()
	if _, err := SaveSnapshot(ctx, s.srv.db, snap); err != nil {
		slog.Error("save character", "character", snap.CharacterID, "err", err)
	}
}

// Home takes the player out of the world when their match is over. Nothing is saved:
// the character is read from the database again, prize included, so the client is handed
// the character list and asks for it like any other entry.
func (s *session) Home() {
	s.leave() // inside a match this keeps the body and saves nothing
	select {
	case <-s.ctx.Done():
		return // the client is gone: there is nobody to hand the list to
	default:
	}
	s.sendCharacters() // the client answers with enter, which loads the row
}

// SaveSnapshot persists what a zone reported about a character. It reports whether the
// row was written: false means a newer save is already stored, and a caller that cannot
// go on without the save (a match's drop) has to know the difference.
func SaveSnapshot(ctx context.Context, db *database.DB, s world.Snapshot) (bool, error) {
	state, err := json.Marshal(s.Own)
	if err != nil {
		return false, err
	}
	return db.SaveCharacter(ctx, database.Character{ID: s.CharacterID, MapID: s.MapID, X: s.Pos.X, Y: s.Pos.Y, Level: s.Level, XP: s.XP, Points: s.Points,
		Strength: s.Spent.Strength, Agility: s.Spent.Agility, Vitality: s.Spent.Vitality, Spirit: s.Spent.Spirit, HP: s.HP, MP: s.MP, Gold: s.Own.Gold, State: state}, s.At)
}
