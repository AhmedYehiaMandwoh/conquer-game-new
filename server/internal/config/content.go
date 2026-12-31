package config

import (
	"encoding/json"
	"fmt"
	"os"
	"slices"
)

// GearSlots are the places equipment can be worn.
var GearSlots = []string{"weapon", "helmet", "armor", "necklace", "ring", "boots"}

type Item struct {
	Name    string   `json:"name"`
	Slot    string   `json:"slot"` // a gear slot, "potion", "material", "food" or "gourd"
	Price   int      `json:"price"`
	Level   int      `json:"level"`
	Text    string   `json:"text"`
	Classes []string `json:"classes,omitempty"` // empty fits everyone
	Stack   int      `json:"stack,omitempty"`
	Attack  float64  `json:"attack,omitempty"`
	Defense float64  `json:"defense,omitempty"`
	Crit    float64  `json:"crit,omitempty"`
	Speed   float64  `json:"speed,omitempty"` // .05 is five percent faster
	Reach   float64  `json:"reach,omitempty"` // tiles a long weapon adds to the class range
	HP      int      `json:"hp,omitempty"`
	MP      int      `json:"mp,omitempty"`
	HealHP  int      `json:"heal_hp,omitempty"`
	HealMP  int      `json:"heal_mp,omitempty"`
	RegenHP float64  `json:"regen_hp,omitempty"`   // health a second while a food lasts, in a fight too
	RegenMP float64  `json:"regen_mp,omitempty"`   // mana a second, likewise
	Haste   float64  `json:"haste,omitempty"`      // blows divided by 1+haste, cooldowns by 1+haste/2
	Lasts   float64  `json:"duration_s,omitempty"` // seconds a food or a gourd keeps working
}

// Eaten reports whether an item is consumed for a while rather than worn or drunk at once.
func (i Item) Eaten() bool { return i.Slot == "food" || i.Slot == "gourd" }

// Skill kinds: strike hits the target, blast an area around it, sweep an area
// around the caster, leap jumps to the target first, buff and heal help the caster.
type Skill struct {
	Name     string  `json:"name"`
	Class    string  `json:"class"`
	Level    int     `json:"level"`
	Kind     string  `json:"kind"`
	MP       int     `json:"mp"`
	Cooldown float64 `json:"cooldown_s"`
	FX       string  `json:"fx"` // picture the client draws
	Text     string  `json:"text"`
	Power    float64 `json:"power,omitempty"` // multiple of a normal hit
	Radius   float64 `json:"radius,omitempty"`
	Range    float64 `json:"range,omitempty"`
	Duration float64 `json:"duration_s,omitempty"`
	Attack   float64 `json:"attack,omitempty"`
	Defense  float64 `json:"defense,omitempty"`
	Crit     float64 `json:"crit,omitempty"`
	Speed    float64 `json:"speed,omitempty"`
	Heal     float64 `json:"heal,omitempty"`      // share of full health
	Reach    float64 `json:"reach,omitempty"`     // tiles a buff adds
	Warmup   float64 `json:"warmup_s,omitempty"`  // wind-up before the blow lands
	Count    int     `json:"count,omitempty"`     // copies of the caster the buff puts on the field
	Share    float64 `json:"share,omitempty"`     // of the caster's blow, for each copy
	Angle    float64 `json:"angle,omitempty"`     // degrees of a cleave's arc
	Stagger  float64 `json:"stagger_s,omitempty"` // between one copy's blow and the next
	Strikes  int     `json:"strikes,omitempty"`   // blows a skill lands as, the power split over them
	Volley   float64 `json:"volley,omitempty"`    // one blow from every copy, the moment they appear
}

type Quest struct {
	ID      string   `json:"id"`
	Name    string   `json:"name"`
	Level   int      `json:"level"`
	Monster string   `json:"monster"`
	Count   int      `json:"count"`
	XP      int      `json:"xp"`
	Gold    int      `json:"gold"`
	Items   []string `json:"items"`
	Text    string   `json:"text"`
	Done    string   `json:"done"`
}

type NPC struct {
	ID     string     `json:"id"`
	Name   string     `json:"name"`
	Title  string     `json:"title"`
	Role   string     `json:"role"` // quest, shop, talk or trial
	Model  string     `json:"model"`
	X      float64    `json:"x"`
	Y      float64    `json:"y"`
	Face   [2]float64 `json:"face"`
	Wander float64    `json:"wander"`
	Lines  []string   `json:"lines"`
	Shop   []string   `json:"shop"`
	Forge  bool       `json:"forge"` // tempers weapons
}

// Loot is an item and its chance to drop, written ["item", 0.1].
type Loot struct {
	Item   string
	Chance float64
}

func (l *Loot) UnmarshalJSON(b []byte) error {
	return json.Unmarshal(b, &[]any{&l.Item, &l.Chance})
}

// Count is an item and an amount, written ["item", 5].
type Count struct {
	Item string
	N    int
}

func (c *Count) UnmarshalJSON(b []byte) error { return json.Unmarshal(b, &[]any{&c.Item, &c.N}) }

type Start struct {
	Gold  int               `json:"gold"`
	Items []Count           `json:"items"`
	Gear  map[string]string `json:"gear"` // weapon of each class
	Bag   int               `json:"bag"`
}

// Forge is the tempering of weapons.
type Forge struct {
	Item   string      `json:"item"`
	Attack float64     `json:"attack"` // gained per step, .03 is three percent
	Steps  []ForgeStep `json:"steps"`
}

type ForgeStep struct {
	N    int `json:"n"`
	Gold int `json:"gold"`
}

type Content struct {
	Start  Start            `json:"start"`
	Items  map[string]Item  `json:"items"`
	Skills map[string]Skill `json:"skills"`
	Quests []Quest          `json:"quests"` // told in this order
	NPCs   map[string][]NPC `json:"npcs"`   // by map
	Forge  Forge            `json:"forge"`
}

// Catalog is the part of the content every client needs.
func (c *Content) Catalog(r *Combat) any {
	return map[string]any{"items": c.Items, "skills": c.Skills, "quests": c.Quests, "forge": c.Forge,
		"rules": map[string]any{"jump_range": r.JumpRange, "sell_percent": r.SellPercent, "guild_cost": r.GuildCost, "guild_level": r.GuildLevel}}
}

func (g *Game) loadContent(path string) error {
	raw, err := os.ReadFile(path)
	if err != nil {
		return err
	}
	c := &g.Content
	if err := json.Unmarshal(raw, c); err != nil {
		return fmt.Errorf("%s: %w", path, err)
	}
	bad := func(what, name string) error { return fmt.Errorf("%s: %s %q is invalid", path, what, name) }
	known := func(items ...string) bool {
		return !slices.ContainsFunc(items, func(i string) bool { _, ok := c.Items[i]; return !ok })
	}
	for name, i := range c.Items {
		worn := slices.Contains(GearSlots, i.Slot)
		kept := i.Slot == "potion" || i.Slot == "material" || worn
		if i.Name == "" || i.Price < 0 || i.Level < 1 || (!kept && !i.Eaten()) || (i.Eaten() && i.Lasts <= 0) {
			return bad("item", name)
		}
	}
	for name, s := range c.Skills {
		_, ok := g.Classes[s.Class]
		aimed := s.Kind == "strike" || s.Kind == "blast" || s.Kind == "leap"
		arc := s.Kind == "cleave" // everything in front, as far as the weapon reaches
		if !ok || s.MP < 0 || s.Cooldown <= 0 || s.Level < 1 || (!aimed && !arc && s.Kind != "sweep" && s.Kind != "buff" && s.Kind != "heal") ||
			((aimed || arc || s.Kind == "sweep") && s.Power <= 0) || (arc && (s.Angle <= 0 || s.Angle > 360)) ||
			(s.Kind == "buff" && s.Duration <= 0) || (s.Kind == "heal" && s.Heal <= 0) {
			return bad("skill", name)
		}
	}
	for _, q := range c.Quests {
		if _, ok := g.Monsters[q.Monster]; !ok || q.ID == "" || q.Count < 1 || !known(q.Items...) {
			return bad("quest", q.ID)
		}
	}
	for _, list := range c.NPCs {
		for _, n := range list {
			if n.ID == "" || n.Model == "" || !known(n.Shop...) || (n.Role != "quest" && n.Role != "shop" && n.Role != "talk" && n.Role != "trial") {
				return bad("npc", n.ID)
			}
		}
	}
	for name, m := range g.Monsters {
		for _, l := range m.Loot {
			if !known(l.Item) {
				return bad("loot of", name)
			}
		}
		if m.Gold[0] < 0 || m.Gold[1] < m.Gold[0] {
			return bad("gold of", name)
		}
	}
	if f := c.Forge; len(f.Steps) > 0 && (!known(f.Item) || f.Attack <= 0) {
		return bad("forge", f.Item)
	}
	if c.Start.Bag < 1 || c.Start.Gold < 0 {
		return bad("start", "bag")
	}
	for _, i := range c.Start.Items {
		if !known(i.Item) {
			return bad("start item", i.Item)
		}
	}
	for class := range g.Classes {
		if !known(c.Start.Gear[class]) {
			return bad("start weapon of", class)
		}
	}
	return nil
}
