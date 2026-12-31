// Package protocol defines the JSON messages shared with the game client.
// The human-readable contract lives in shared/protocol/PROTOCOL.md.
package protocol

import "encoding/json"

// Version changes whenever client and server stop being compatible.
// 5: the Co-Solo Trial (trial*, temper) joined the protocol after 0.3.0, so a
// 0.3.0 server must refuse a 0.4.0 client instead of ignoring its trial frames.
// 6: parties joined it (party, party_invite, the party chat channel), so a
// server without them must refuse the client instead of dropping its party
// frames and its party chat in silence.
const Version = 6

// Envelope wraps every message: "t" names the type, "d" holds its payload.
type Envelope struct {
	Type string          `json:"t"`
	Data json.RawMessage `json:"d,omitempty"`
}

// Encode builds one wire frame.
func Encode(kind string, payload any) ([]byte, error) {
	return json.Marshal(struct {
		Type string `json:"t"`
		Data any    `json:"d,omitempty"`
	}{kind, payload})
}

// Client -> server.
type (
	Hello struct {
		Version int `json:"version"`
	}
	Credentials struct {
		Username string `json:"username"`
		Password string `json:"password"`
	}
	Resume struct {
		Token string `json:"token"`
	}
	CreateCharacter struct {
		Name       string `json:"name"`
		Class      string `json:"class"`
		Appearance int    `json:"appearance"`
	}
	Enter struct {
		CharacterID int64 `json:"character_id"`
	}
	AttackRequest struct {
		ID int64 `json:"id"`
	}
	SpendRequest struct {
		Attribute string `json:"attribute"`
	}
	// MoveRequest names a destination; "jump" uses it too.
	MoveRequest struct {
		X float64 `json:"x"`
		Y float64 `json:"y"`
	}
	// RunRequest holds or releases the running key.
	RunRequest struct {
		On bool `json:"on"`
	}
	CastRequest struct {
		Skill  string `json:"skill"`
		Target int64  `json:"target"`
	}
	// SlotRequest points at a bag slot: "use", "equip" and "discard".
	SlotRequest struct {
		Slot int `json:"slot"`
	}
	SwapRequest struct {
		From int `json:"from"`
		To   int `json:"to"`
	}
	UnequipRequest struct {
		Gear string `json:"gear"`
	}
	TradeRequest struct {
		NPC  int64  `json:"npc"`
		Item string `json:"item"` // buying
		Slot int    `json:"slot"` // selling
		N    int    `json:"n"`
	}
	QuestRequest struct {
		ID string `json:"id"`
	}
	// TrialRequest drives the Co-Solo Trial: board, solo, create, join, leave, start, retry and home.
	TrialRequest struct {
		Action string `json:"action"`
		ID     string `json:"id"`
	}
	ChatRequest struct {
		Channel string `json:"channel"`
		Text    string `json:"text"`
	}
	GuildRequest struct {
		Action string `json:"action"`
		Name   string `json:"name"`
	}
	// PartyRequest drives a party: info, create, invite, accept, decline,
	// leave, kick (the leader only) and promote (the leader only).
	PartyRequest struct {
		Action string `json:"action"`
		Name   string `json:"name"` // the player invited, kicked or promoted
	}
)

// Server -> client.
type (
	Error struct {
		Code    string `json:"code"`
		Message string `json:"message"`
	}
	Character struct {
		ID         int64  `json:"id"`
		Name       string `json:"name"`
		Class      string `json:"class"`
		Appearance int    `json:"appearance"`
		Level      int    `json:"level"`
	}
	AuthOK struct {
		Token      string      `json:"token"`
		Characters []Character `json:"characters"`
		// Looks names the appearances a class may be played with, when it is not all of them.
		Looks map[string][]int `json:"looks,omitempty"`
		// Flames names the colour of the fire on each class whose weapon burns, as rrggbb.
		Flames map[string]string `json:"flames,omitempty"`
	}
	Point  [2]float64
	Entity struct {
		Character
		// Monster names the monster kind; empty for players. Monster ids are negative.
		Monster string  `json:"monster,omitempty"`
		HP      int     `json:"hp"`
		MaxHP   int     `json:"max_hp"`
		X       float64 `json:"x"`
		Y       float64 `json:"y"`
		Speed   float64 `json:"speed"`
		Helm    bool    `json:"helm,omitempty"`
		Guild   string  `json:"guild,omitempty"`
		// Reach is how far a player's weapon reaches, in tiles: the staff grows, the reach grows.
		Reach float64 `json:"reach,omitempty"`
		Boss  bool    `json:"boss,omitempty"`
		NPC   *NPC    `json:"npc,omitempty"`
		// Gait of a player: walk, run or jump. AirMS is what is left of a jump.
		Gait   string  `json:"gait,omitempty"`
		AirMS  int     `json:"air_ms,omitempty"`
		Height float64 `json:"height,omitempty"` // the top of a jump arc, in px
		// Path holds the remaining waypoints when the entity is walking.
		Path []Point `json:"path,omitempty"`
	}
	Move struct {
		ID    int64   `json:"id"`
		Speed float64 `json:"speed"`
		Gait  string  `json:"gait,omitempty"` // players only
		// Path starts at the authoritative current position.
		Path []Point `json:"path"`
	}
	// Stamina goes to its owner while it changes.
	Stamina struct {
		Value int  `json:"value"`
		Max   int  `json:"max"`
		Spent bool `json:"spent,omitempty"` // out of breath, walking until it recovers
	}
	NPC struct {
		Key   string     `json:"key"`
		Title string     `json:"title"`
		Role  string     `json:"role"`
		Model string     `json:"model"`
		Face  [2]float64 `json:"face"`
	}
	// Jump starts at From; the entity lands on To after MS.
	Jump struct {
		ID   int64 `json:"id"`
		From Point `json:"from"`
		To   Point `json:"to"`
		MS   int   `json:"ms"`
		// Height is the top of the arc in pixels, so the client draws the leap the server decided.
		Height float64 `json:"height,omitempty"`
	}
	Hit struct {
		ID     int64 `json:"id"` // the target
		Damage int   `json:"damage"`
		Crit   bool  `json:"crit,omitempty"`
		HP     int   `json:"hp"`
	}
	// Skill announces a cast and everything it struck. At is the centre of its effect.
	Skill struct {
		ID     int64  `json:"id"`
		Skill  string `json:"skill"`
		Target int64  `json:"target,omitempty"`
		At     Point  `json:"at"`
		Leap   *Point `json:"leap,omitempty"`
		Hits   []Hit  `json:"hits"`
		MS     int    `json:"ms"`
	}
	Cooldown struct {
		Skill string `json:"skill"`
		MS    int    `json:"ms"`
	}
	Buff struct {
		Skill string `json:"skill,omitempty"`
		Item  string `json:"item,omitempty"` // a food or a gourd, drawn with the item's icon
		MS    int    `json:"ms"`
	}
	// Stance says how far a player's weapon reaches right now, in tiles. Sent when it changes.
	Stance struct {
		ID    int64   `json:"id"`
		Reach float64 `json:"reach"`
	}
	// Strike is one more blow of a skill that lands as a run of them: the same target, or the same area.
	Strike struct {
		ID    int64  `json:"id"` // the player
		Skill string `json:"skill"`
		Round int    `json:"round"` // 2 of 3
		Of    int    `json:"of"`
		Hits  []Hit  `json:"hits"`
	}
	// Copy is one blow from a copy of a player: its own number, on the target he struck.
	Copy struct {
		ID     int64 `json:"id"` // the player the copy belongs to
		By     int64 `json:"by"` // which copy
		Target int64 `json:"target"`
		Damage int   `json:"damage"`
		HP     int   `json:"hp"` // the target's remaining health
	}
	// Clones says how many copies of a player are striking with him, and for how much longer.
	// X and Y are the point they stand around: the target, or the player when he has none.
	Clones struct {
		ID int64   `json:"id"`
		N  int     `json:"n"`
		MS int     `json:"ms"`
		X  float64 `json:"x,omitempty"`
		Y  float64 `json:"y,omitempty"`
	}
	Drop struct {
		ID    int64   `json:"id"`
		Item  string  `json:"item,omitempty"`
		Gold  int     `json:"gold,omitempty"`
		N     int     `json:"n,omitempty"`
		X     float64 `json:"x"`
		Y     float64 `json:"y"`
		Owner int64   `json:"owner,omitempty"`
	}
	Look struct {
		ID    int64  `json:"id"`
		Helm  bool   `json:"helm"`
		Guild string `json:"guild"`
	}
	Dialog struct {
		ID    int64    `json:"id"`
		Lines []string `json:"lines"`
		Shop  []string `json:"shop,omitempty"`
		Forge bool     `json:"forge,omitempty"` // tempers weapons
	}
	Quests struct {
		Active map[string]int `json:"active"` // kills so far
		Done   []string       `json:"done"`
	}
	Chat struct {
		Channel string `json:"channel"`
		From    string `json:"from,omitempty"`
		Text    string `json:"text"`
	}
	GuildMember struct {
		Name   string `json:"name"`
		Class  string `json:"class"`
		Level  int    `json:"level"`
		Leader bool   `json:"leader"`
		Online bool   `json:"online"`
	}
	Guild struct {
		Name    string        `json:"name"` // empty when in no guild
		Leader  bool          `json:"leader"`
		Members []GuildMember `json:"members"`
	}
	PartyMember struct {
		ID     int64  `json:"id"`
		Name   string `json:"name"`
		Level  int    `json:"level"`
		Leader bool   `json:"leader"`
	}
	// Party is the party a player is in. It has no members when they are in none.
	Party struct {
		ID      string        `json:"id"`
		Max     int           `json:"max"`    // players a party takes
		Leader  bool          `json:"leader"` // the receiver leads it
		Members []PartyMember `json:"members"`
	}
	// PartyInvite asks the receiver to join a party.
	PartyInvite struct {
		Party string `json:"party"`
		From  string `json:"from"`
	}
	Despawn struct {
		ID int64 `json:"id"`
	}
	// Attack announces one swing and its outcome.
	Attack struct {
		ID     int64 `json:"id"`
		Target int64 `json:"target"`
		Damage int   `json:"damage"`
		Crit   bool  `json:"crit,omitempty"`
		HP     int   `json:"hp"` // the target's remaining health
		MS     int   `json:"ms"` // time until the attacker may swing again
	}
	Health struct {
		ID    int64 `json:"id"`
		HP    int   `json:"hp"`
		MaxHP int   `json:"max_hp"`
		Level int   `json:"level"`
	}
	// Stats is the private character sheet, sent only to its owner.
	Stats struct {
		Level      int     `json:"level"`
		XP         int     `json:"xp"`
		NextXP     int     `json:"next_xp"`
		HP         int     `json:"hp"`
		MaxHP      int     `json:"max_hp"`
		MP         int     `json:"mp"`
		MaxMP      int     `json:"max_mp"`
		Attack     int     `json:"attack"`
		Defense    int     `json:"defense"`
		Crit       float64 `json:"crit"`
		Points     int     `json:"points"`
		Speed      float64 `json:"speed"`
		Attributes any     `json:"attributes"`
	}
	// Trial is the whole state of a running Co-Solo Trial, sent to its party whenever it changes.
	Trial struct {
		Run     string        `json:"run"`
		State   string        `json:"state"` // lobby, wave1, wave2, miniboss, rewards, failed or return
		Solo    bool          `json:"solo"`
		Title   string        `json:"title"`
		Hint    string        `json:"hint,omitempty"`
		Resting bool          `json:"resting,omitempty"` // between two stages
		Left    int           `json:"left"`              // foes of this stage, those still to come included
		Total   int           `json:"total"`
		LimitMS int           `json:"limit_ms,omitempty"`
		WaitMS  int           `json:"wait_ms,omitempty"` // until the next state
		Boss    int64         `json:"boss,omitempty"`
		Phase   int           `json:"phase,omitempty"`
		Party   []TrialMember `json:"party"`
	}
	TrialMember struct {
		ID    int64  `json:"id"`
		Name  string `json:"name"`
		Class string `json:"class,omitempty"`
		Level int    `json:"level"`
		Down  bool   `json:"down,omitempty"`
	}
	// Mark warns of a blow that has not landed yet: a circle, a cone or, for a rush, a strip.
	// MS 0 takes the warning away again, which is how a cancelled wind-up is told.
	Mark struct {
		ID     int64   `json:"id"`
		By     int64   `json:"by"`
		Kind   string  `json:"kind"`
		At     Point   `json:"at"`
		Dir    Point   `json:"dir"`
		Radius float64 `json:"radius"` // or length
		Width  float64 `json:"width,omitempty"`
		Angle  float64 `json:"angle,omitempty"`
		MS     int     `json:"ms"`
	}
	// TrialMark is the arena's name for the same warning.
	TrialMark = Mark
	TrialBlow struct {
		ID   int64 `json:"id"`
		By   int64 `json:"by"`
		Hits []Hit `json:"hits"`
	}
	TrialItem struct {
		Item string `json:"item"`
		N    int    `json:"n"`
	}
	TrialPrize struct {
		XP    int         `json:"xp"`
		Items []TrialItem `json:"items"`
	}
	TrialOver struct {
		Run      string      `json:"run"`
		Solo     bool        `json:"solo"`
		Won      bool        `json:"won"`
		Text     string      `json:"text,omitempty"`
		Seconds  int         `json:"seconds"`
		Falls    int         `json:"falls,omitempty"`
		Flawless bool        `json:"flawless,omitempty"`
		Gold     int         `json:"gold,omitempty"`
		XP       int         `json:"xp,omitempty"`
		Items    []TrialItem `json:"items,omitempty"`
		Mentor   *TrialPrize `json:"mentor,omitempty"` // extra for helping a novice
	}
	TrialGroup struct {
		ID      string        `json:"id"`
		Members []TrialMember `json:"members"` // the first one leads
	}
	// TrialBoard is what the keeper offers.
	TrialBoard struct {
		Minutes      [2]int       `json:"minutes"`
		Party        int          `json:"party"`
		Level        int          `json:"level"`
		Gold         int          `json:"gold"`
		XP           int          `json:"xp"`
		Items        []TrialItem  `json:"items"`
		MentorGap    int          `json:"mentor_gap"`
		MentorNovice int          `json:"mentor_novice"`
		Mine         string       `json:"mine,omitempty"`
		Groups       []TrialGroup `json:"groups"`
	}
	WorldEnter struct {
		SelfID   int64    `json:"self_id"`
		Stats    Stats    `json:"stats"`
		Map      any      `json:"map"`
		Entities []Entity `json:"entities"`
		Drops    []Drop   `json:"drops"`
		Bag      any      `json:"bag"`
		Quests   Quests   `json:"quests"`
		Catalog  any      `json:"catalog"`
	}
)
