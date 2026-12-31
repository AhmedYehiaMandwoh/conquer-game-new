// Package trial runs the Co-Solo Trial: short, private challenges for one to three players.
// It directs copies of an arena through world.Arena and knows nothing about sockets or storage.
package trial

import (
	"encoding/json"
	"fmt"
	"os"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/world"
)

// Trick is an attack announced on the ground before it lands.
type Trick struct {
	Kind   string  `json:"kind"` // circle under a target, cone in front, or a rush along a line
	Phase  int     `json:"phase"`
	Every  float64 `json:"every_s"`
	First  float64 `json:"first_s"`
	Range  float64 `json:"range"` // farthest target
	Warn   float64 `json:"warn_s"`
	Power  float64 `json:"power"` // multiple of a normal hit
	Radius float64 `json:"radius"`
	Length float64 `json:"length"`
	Width  float64 `json:"width"`
	Angle  float64 `json:"angle"` // whole opening in degrees
	Count  int     `json:"count"` // circles at once
}

type Foe struct {
	config.Monster
	Look   string  `json:"look"`
	Tricks []Trick `json:"tricks"`

	// a boss changes once below this share of health
	EnrageAt     float64        `json:"enrage_at"`
	EnrageAttack float64        `json:"enrage_attack"`
	EnrageFor    float64        `json:"enrage_s"` // roars this long
	Calls        map[string]int `json:"calls"`
}

type Pack struct {
	At   float64        `json:"at_s"`
	Foes map[string]int `json:"foes"`
}

type Stage struct {
	ID    State  `json:"id"`
	Title string `json:"title"`
	Hint  string `json:"hint"`
	Packs []Pack `json:"packs"`
}

// Scaling adjusts foes, written for one player of level 1, to a party.
type Scaling struct {
	LevelHP      float64            `json:"level_hp"` // added per level of the party's average
	LevelAttack  float64            `json:"level_attack"`
	LevelDefense float64            `json:"level_defense"`
	PartyCount   float64            `json:"party_count"` // added per companion
	PartyHP      float64            `json:"party_hp"`
	PartyAttack  float64            `json:"party_attack"`
	PartyBoss    float64            `json:"party_boss"` // instead of party_hp, for a boss that faces everyone alone
	ClassHP      map[string]float64 `json:"class_hp"`   // evens out how fast classes fight; 1 when missing
	StageHP      map[string]StageHP `json:"stage_hp"`   // more health for a stage at high levels
}

// StageHP gives a stage's foes more health once the party is past a level, so a levelled party clears
// it in the middle of its time band instead of on the floor of it.
type StageHP struct {
	From int     `json:"from_level"` // the level where it starts; nothing changes at or below it
	Per  float64 `json:"per_level"`  // added to the health for every level above it
}

type Reward struct {
	Gold      int            `json:"gold"`
	GoldLevel int            `json:"gold_level"`
	XP        int            `json:"xp"`
	XPLevel   int            `json:"xp_level"`
	Items     []config.Count `json:"items"`
	Flawless  []config.Count `json:"flawless"` // nobody fell
}

// Mentor is the extra for helping a novice of a much lower level.
type Mentor struct {
	Novice int            `json:"novice_level"`
	Gap    int            `json:"gap"`
	XP     float64        `json:"xp"` // share of the normal experience
	Items  []config.Count `json:"items"`
}

type Config struct {
	City     string         `json:"city"`
	Map      string         `json:"map"`
	Party    int            `json:"party"`
	Minutes  [2]int         `json:"minutes"`
	Limit    float64        `json:"limit_s"`
	Gather   float64        `json:"gather_s"`
	Rest     float64        `json:"rest_s"`    // between stages
	RestHeal float64        `json:"rest_heal"` // share of health given back then
	Rewards  float64        `json:"rewards_s"`
	Failed   float64        `json:"failed_s"`
	Scaling  Scaling        `json:"scaling"`
	Stages   []Stage        `json:"stages"`
	Foes     map[string]Foe `json:"foes"`
	Reward   Reward         `json:"reward"`
	Mentor   Mentor         `json:"mentor"`
	keeperAt world.Vec
}

func Load(path string, game *config.Game) (*Config, error) {
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	c := &Config{}
	if err := json.Unmarshal(raw, c); err != nil {
		return nil, fmt.Errorf("%s: %w", path, err)
	}
	if err := c.validate(game); err != nil {
		return nil, fmt.Errorf("%s: %w", path, err)
	}
	return c, nil
}

func (c *Config) validate(game *config.Game) error {
	if c.Party < 1 || c.Limit <= 0 || c.Gather < 0 || c.Rest < 0 || c.Rewards <= 0 || c.Failed <= 0 {
		return fmt.Errorf("missing or non-positive value")
	}
	if len(c.Stages) != 3 || c.Stages[0].ID != Wave1 || c.Stages[1].ID != Wave2 || c.Stages[2].ID != MiniBoss {
		return fmt.Errorf("stages must be %s, %s and %s", Wave1, Wave2, MiniBoss)
	}
	known := func(list map[string]int) error {
		for name, n := range list {
			if _, ok := c.Foes[name]; !ok || n < 1 {
				return fmt.Errorf("foe %q is unknown or has no count", name)
			}
		}
		return nil
	}
	for _, s := range c.Stages {
		if len(s.Packs) == 0 {
			return fmt.Errorf("stage %s is empty", s.ID)
		}
		for _, p := range s.Packs {
			if err := known(p.Foes); err != nil || len(p.Foes) == 0 {
				return fmt.Errorf("stage %s: bad pack: %w", s.ID, err)
			}
		}
	}
	for name, f := range c.Foes {
		if f.Look == "" || f.Name == "" || f.HP <= 0 || f.Attack <= 0 || f.MoveSpeed <= 0 || f.Range <= 0 || f.AttackMS <= 0 {
			return fmt.Errorf("foe %q is invalid", name)
		}
		if err := known(f.Calls); err != nil {
			return err
		}
		for _, t := range f.Tricks {
			ok := t.Every > t.Warn && t.Warn > 0 && t.Power > 0 && t.Range > 0
			switch t.Kind {
			case "circle":
				ok = ok && t.Radius > 0
			case "cone":
				ok = ok && t.Length > 0 && t.Angle > 0
			case "rush":
				ok = ok && t.Length > 0 && t.Width > 0
			default:
				ok = false
			}
			if !ok {
				return fmt.Errorf("foe %q has an invalid %q", name, t.Kind)
			}
		}
	}
	for _, list := range [][]config.Count{c.Reward.Items, c.Reward.Flawless, c.Mentor.Items} {
		for _, i := range list {
			if _, ok := game.Content.Items[i.Item]; !ok || i.N < 1 {
				return fmt.Errorf("reward %q is invalid", i.Item)
			}
		}
	}
	for _, n := range game.Content.NPCs[c.City] {
		if n.Role == "trial" {
			c.keeperAt = world.Vec{X: n.X, Y: n.Y}
			return nil
		}
	}
	return fmt.Errorf("nobody in %s has the role trial", c.City)
}

// scaled returns a foe adjusted to a party of n players with this average level.
func (c *Config) scaled(name string, n int, level, tough float64) config.Monster {
	return c.scaledFor(name, n, level, tough, "")
}

// stageHealth is the extra health a stage's foes get at this level: 1 when the stage has none.
func (c *Config) stageHealth(stage State, level float64) float64 {
	e, ok := c.Scaling.StageHP[string(stage)]
	if !ok || e.Per <= 0 || level <= float64(e.From) {
		return 1
	}
	return 1 + e.Per*(level-float64(e.From))
}

// scaledFor is scaled for the foes of one stage.
func (c *Config) scaledFor(name string, n int, level, tough float64, stage State) config.Monster {
	f, s := c.Foes[name], c.Scaling
	up, more := level-1, float64(n-1)
	m := f.Monster
	crowd := s.PartyHP
	if f.Boss {
		crowd = s.PartyBoss
	}
	m.Level = max(1, int(level+.5))
	m.HP = int(float64(f.HP) * (1 + s.LevelHP*up) * (1 + crowd*more) * tough * c.stageHealth(stage, level))
	m.Attack *= (1 + s.LevelAttack*up) * (1 + s.PartyAttack*more)
	m.Defense *= 1 + s.LevelDefense*up
	m.Sight, m.Leash, m.Respawn = 1000, 1e9, 1e9
	m.XP, m.Gold, m.Loot = 0, [2]int{}, nil
	return m
}

// many scales a number of foes. A boss always comes alone.
func (c *Config) many(name string, count, n int) int {
	if c.Foes[name].Boss {
		return count
	}
	return int(float64(count)*(1+c.Scaling.PartyCount*float64(n-1)) + .5)
}
