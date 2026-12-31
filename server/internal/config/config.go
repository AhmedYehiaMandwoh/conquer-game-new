// Package config loads tunable gameplay values from JSON and secrets from the environment.
package config

import (
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"os"
	"path/filepath"
	"time"
)

type Attributes struct {
	Strength int `json:"strength"`
	Agility  int `json:"agility"`
	Vitality int `json:"vitality"`
	Spirit   int `json:"spirit"`
}

// Ref returns the named attribute, or nil if there is no such attribute.
func (a *Attributes) Ref(name string) *int {
	switch name {
	case "strength":
		return &a.Strength
	case "agility":
		return &a.Agility
	case "vitality":
		return &a.Vitality
	case "spirit":
		return &a.Spirit
	}
	return nil
}

type Class struct {
	HP         int        `json:"hp"`
	MP         int        `json:"mp"`
	MoveSpeed  float64    `json:"move_speed"`
	Attack     float64    `json:"attack"`
	Defense    float64    `json:"defense"`
	Range      float64    `json:"range"`
	AttackMS   int        `json:"attack_ms"`
	Power      string     `json:"power"` // attribute that drives damage
	Attributes Attributes `json:"attributes"`
	LevelHP    int        `json:"level_hp"`
	LevelMP    int        `json:"level_mp"`
	// Appearances lists the looks this class may be played with; empty means all of them.
	// 0 is the man and 1 the woman.
	Appearances []int `json:"appearances"`
	// Flame is the colour of the fire that follows this class's weapon, as rrggbb.
	// No colour, no fire: the client lights a weapon only where the server says so.
	Flame string `json:"flame"`
}

type Combat struct {
	HPPerVitality      float64 `json:"hp_per_vitality"`
	MPPerSpirit        float64 `json:"mp_per_spirit"`
	AttackPerPower     float64 `json:"attack_per_power"`
	DefensePerVitality float64 `json:"defense_per_vitality"`
	DefensePerAgility  float64 `json:"defense_per_agility"`
	CritPerAgility     float64 `json:"crit_per_agility"`
	CritMax            float64 `json:"crit_max"`
	CritMultiplier     float64 `json:"crit_multiplier"`
	Spread             float64 `json:"spread"`
	PointsPerLevel     int     `json:"points_per_level"`
	LevelAttack        float64 `json:"level_attack"`
	XPBase             float64 `json:"xp_base"`
	XPPower            float64 `json:"xp_power"`
	MaxLevel           int     `json:"max_level"`
	RegenDelay         float64 `json:"regen_delay_s"`
	RegenPercent       float64 `json:"regen_percent"`
	ReviveDelay        float64 `json:"revive_delay_s"`
	Corpse             float64 `json:"corpse_s"`
	JumpRange          float64 `json:"jump_range"` // tiles
	JumpSpeed          float64 `json:"jump_speed"`
	JumpBase           float64 `json:"jump_base_s"`     // air time, before the tiles are added
	JumpPerTile        float64 `json:"jump_per_tile_s"` // and per tile of the leap
	HeightBase         float64 `json:"height_base_px"`  // the top of the arc, for the client
	HeightPerTile      float64 `json:"height_per_tile_px"`
	JumpCooldown       float64 `json:"jump_cooldown_s"` // after landing
	LootOwner          float64 `json:"loot_owner_s"`    // only the best damage dealer may pick up at first
	LootStay           float64 `json:"loot_stay_s"`
	SellPercent        int     `json:"sell_percent"`
	PotionCooldown     float64 `json:"potion_cooldown_s"`
	GuildCost          int     `json:"guild_cost"`
	GuildLevel         int     `json:"guild_level"`
}

// NextXP is the experience needed to leave a level; 0 at the maximum level.
// The curve lives here because a character is also levelled outside a zone, when a
// match pays its result, and there must be one copy of it.
func (c *Combat) NextXP(level int) int {
	if level >= c.MaxLevel {
		return 0
	}
	return int(c.XPBase * math.Pow(float64(level), c.XPPower))
}

// Advance adds experience to a level and reports where it leaves the character: the
// level it reached, the experience left towards the next one, and the points the levels
// are worth. A player levelling in a zone and an account levelled by a match result both
// come through here, so the two can never drift apart.
func (c *Combat) Advance(level, xp, gained int) (int, int, int) {
	if c.NextXP(level) == 0 { // at the top there is nothing left to earn
		return level, xp, 0
	}
	points := 0
	xp += gained
	for {
		need := c.NextXP(level)
		if need == 0 {
			xp = 0
			break
		}
		if xp < need {
			break
		}
		xp -= need
		level++
		points += c.PointsPerLevel
	}
	return level, xp, points
}

type Monster struct {
	Name      string  `json:"name"`
	Level     int     `json:"level"`
	HP        int     `json:"hp"`
	Attack    float64 `json:"attack"`
	Defense   float64 `json:"defense"`
	MoveSpeed float64 `json:"move_speed"`
	Range     float64 `json:"range"`
	AttackMS  int     `json:"attack_ms"`
	Sight     float64 `json:"sight"` // attacks players this close; 0 only fights back
	Leash     float64 `json:"leash"` // gives up this far from home
	XP        int     `json:"xp"`
	Respawn   float64 `json:"respawn_s"`
	Gold      [2]int  `json:"gold"` // least and most dropped
	Loot      []Loot  `json:"loot"`
	Passive   bool    `json:"passive,omitempty"` // never moves or strikes
	Boss      bool    `json:"boss,omitempty"`
}

// Movement is how players get about. Classes state their running speed.
type Movement struct {
	WalkFactor float64 `json:"walk_factor"` // walking speed as a part of running speed
	Stamina    Stamina `json:"stamina"`
}

// Stamina limits running. While disabled, running is free.
type Stamina struct {
	Enabled bool    `json:"enabled"`
	Max     float64 `json:"max"`
	Drain   float64 `json:"drain_per_s"`
	Recover float64 `json:"recover_per_s"`
	Restart float64 `json:"restart"` // an exhausted runner walks until this much is back
}

type Limits struct {
	MessagesPerSecond float64 `json:"messages_per_second"`
	MessageBurst      float64 `json:"message_burst"`
	AuthPerMinute     float64 `json:"auth_per_minute"`
	AuthBurst         float64 `json:"auth_burst"`
	MaxConnections    int     `json:"max_connections"`
}

// Party is the size of a party and how long an invitation waits for an answer.
type Party struct {
	Max        int      `json:"max"`             // players in one party, the leader included
	InviteWait Duration `json:"invite_expiry_s"` // how long an invitation waits for an answer
}

type Game struct {
	TickMS          int              `json:"tick_ms"`
	AutosaveSeconds int              `json:"autosave_seconds"`
	SessionHours    int              `json:"session_hours"`
	MaxCharacters   int              `json:"max_characters"`
	StartMap        string           `json:"start_map"`
	Appearances     int              `json:"appearances"`
	Limits          Limits           `json:"limits"`
	Classes         map[string]Class `json:"classes"`

	Party    Party              `json:"party"`
	Movement Movement           `json:"movement"`
	Combat   Combat             `json:"combat"`
	Monsters map[string]Monster `json:"monsters"`

	Content Content `json:"-"`
}

func Load(path string) (*Game, error) {
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var g Game
	if err := json.Unmarshal(raw, &g); err != nil {
		return nil, fmt.Errorf("%s: %w", path, err)
	}
	g.Party.fill()
	if err := g.validate(); err != nil {
		return nil, err
	}
	return &g, g.loadContent(filepath.Join(filepath.Dir(path), "content.json"))
}

// Looks is every appearance a class may be played with, in order.
func (g *Game) Looks(class string) (out []int) {
	if c, ok := g.Classes[class]; ok && len(c.Appearances) > 0 {
		return append(out, c.Appearances...)
	}
	for i := range g.Appearances {
		out = append(out, i)
	}
	return out
}

// AllowsAppearance reports whether a class may be played with this look.
func (g *Game) AllowsAppearance(class string, appearance int) bool {
	for _, a := range g.Looks(class) {
		if a == appearance {
			return true
		}
	}
	return false
}

// Appearance turns a stored look into one the class still allows: a character that was
// made with a look that has left the game keeps its class, level and belongings and
// comes back as the first look the class has.
func (g *Game) Appearance(class string, appearance int) int {
	if g.AllowsAppearance(class, appearance) {
		return appearance
	}
	if looks := g.Looks(class); len(looks) > 0 {
		return looks[0]
	}
	return appearance
}

func (g *Game) validate() error {
	l := g.Limits
	if g.TickMS <= 0 || g.AutosaveSeconds <= 0 || g.SessionHours <= 0 || g.MaxCharacters <= 0 ||
		g.Appearances <= 0 || g.StartMap == "" || len(g.Classes) == 0 {
		return errors.New("game config: missing or non-positive value")
	}
	if g.Party.Max < 2 || g.Party.InviteWait <= 0 {
		return errors.New("game config: a party needs room for two players and an invitation that lasts")
	}
	if l.MessagesPerSecond <= 0 || l.MessageBurst < 1 || l.AuthPerMinute <= 0 || l.AuthBurst < 1 || l.MaxConnections <= 0 {
		return errors.New("game config: invalid limits")
	}
	if m := g.Movement; m.WalkFactor <= 0 || m.WalkFactor > 1 ||
		(m.Stamina.Enabled && (m.Stamina.Max <= 0 || m.Stamina.Drain <= 0 || m.Stamina.Recover <= 0 || m.Stamina.Restart > m.Stamina.Max)) {
		return errors.New("game config: invalid movement values")
	}
	for name, c := range g.Classes {
		if c.HP <= 0 || c.MP < 0 || c.MoveSpeed <= 0 || c.Attack <= 0 || c.Range <= 0 || c.AttackMS <= 0 || c.Attributes.Ref(c.Power) == nil {
			return fmt.Errorf("game config: class %q is invalid", name)
		}
	}
	for name, m := range g.Monsters {
		if m.Name == "" || m.Level < 1 || m.HP <= 0 || m.Attack <= 0 || m.MoveSpeed <= 0 || m.Range <= 0 || m.AttackMS <= 0 || m.Leash <= 0 || m.Respawn <= 0 {
			return fmt.Errorf("game config: monster %q is invalid", name)
		}
	}
	if c := g.Combat; c.CritMultiplier < 1 || c.Spread < 0 || c.Spread >= 1 || c.XPBase <= 0 || c.XPPower < 1 || c.MaxLevel < 1 || c.PointsPerLevel < 0 ||
		c.JumpRange <= 0 || c.JumpSpeed <= 0 || c.SellPercent < 0 || c.SellPercent > 100 || c.GuildCost < 0 {
		return errors.New("game config: invalid combat values")
	}
	return nil
}

// Defaults for a config file that leaves the party block out.
const (
	partyMax        = 5
	partyInviteWait = 2 * time.Minute
)

func (p *Party) fill() {
	if p.Max <= 0 {
		p.Max = partyMax
	}
	if p.InviteWait <= 0 {
		p.InviteWait = Duration(partyInviteWait)
	}
}

// Duration reads a number of seconds from JSON.
type Duration time.Duration

func (d *Duration) UnmarshalJSON(b []byte) error {
	var seconds float64
	if err := json.Unmarshal(b, &seconds); err != nil {
		return err
	}
	*d = Duration(time.Duration(seconds * float64(time.Second)))
	return nil
}

func (d Duration) MarshalJSON() ([]byte, error) {
	return json.Marshal(time.Duration(d).Seconds())
}

// Env returns an environment variable or a default.
func Env(key, def string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return def
}
