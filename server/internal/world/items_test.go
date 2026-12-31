package world

import (
	"encoding/json"
	"math"
	"os"
	"reflect"
	"strings"
	"testing"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
)

// carry puts an item in the bag and returns the slot it landed in.
func carry(t *testing.T, z *Zone, p *Player, item string, n int) int {
	t.Helper()
	at := -1
	z.do(func() {
		if !p.Own.add(&z.game.Content, item, n) {
			t.Errorf("no room for %s", item)
			return
		}
		for i, s := range p.Own.Bag {
			if s.Item == item {
				at = i
				return
			}
		}
	})
	return at
}

// grown makes a player old enough to use the gear the plan sells from level 5 up.
func grown(z *Zone, p *Player, level int) {
	z.do(func() {
		p.Info.Level = level
		p.derive(z.game)
		p.HP, p.MP = p.MaxHP, p.MaxMP
	})
}

func TestTheShopsSellTheirShareOfTheNewGoods(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	p, _ := hero(z, 1, "warrior", z.Map.Spawn)
	z.do(func() { p.Own.Gold = 100000 })
	grown(z, p, 12)
	buy := func(keeper, item string, n int) {
		id, at := townsman(z, keeper)
		z.do(func() { p.Pos = near(z, at, 1) })
		z.Buy(1, id, item, n)
	}
	buy("tailor", "armor_warrior_2", 1)
	buy("grocer", "food_rice", 5)
	buy("merchant", "gourd_tiger", 1)
	buy("merchant", "ring_storm", 1)
	buy("tailor", "food_rice", 1) // the armourer does not sell food
	z.do(func() {
		if p.Own.amount("armor_warrior_2") != 1 || p.Own.amount("food_rice") != 5 ||
			p.Own.amount("gourd_tiger") != 1 || p.Own.amount("ring_storm") != 1 {
			t.Errorf("bought: armour %d, food %d, gourd %d, ring %d", p.Own.amount("armor_warrior_2"),
				p.Own.amount("food_rice"), p.Own.amount("gourd_tiger"), p.Own.amount("ring_storm"))
		}
		if want := 100000 - 2800 - 50 - 60 - 3200; p.Own.Gold != want {
			t.Errorf("%d gold left, want %d", p.Own.Gold, want)
		}
	})
}

func TestNewGearAsksForTheClassAndTheLevel(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	p, _ := hero(z, 1, "warrior", z.Map.Spawn)
	robes := carry(t, z, p, "armor_mage_1", 1)
	plate := carry(t, z, p, "armor_warrior_2", 1)
	ring := carry(t, z, p, "ring_storm", 1)
	z.Use(1, robes) // a mage's robe
	z.Use(1, plate) // level 11
	z.Use(1, ring)  // level 12
	z.do(func() {
		if len(p.Own.Gear) != 1 || p.Own.Gear["armor"] != "" { // only the starter weapon is worn
			t.Errorf("wore what it may not: %+v", p.Own.Gear)
		}
	})
	grown(z, p, 12)
	var bare float64
	z.do(func() { bare = p.defense })
	z.Use(1, plate)
	z.Use(1, ring)
	z.do(func() {
		if p.Own.Gear["armor"] != "armor_warrior_2" || p.Own.Gear["ring"] != "ring_storm" {
			t.Fatalf("worn: %+v", p.Own.Gear)
		}
		it := z.game.Content.Items["armor_warrior_2"]
		if p.defense < bare+it.Defense {
			t.Errorf("defence %.1f, was %.1f, the plate adds %.1f", p.defense, bare, it.Defense)
		}
		if p.MaxHP < int(it.HP) {
			t.Errorf("the plate adds no health: %d", p.MaxHP)
		}
	})
}

func TestFoodMendsHimInAFight(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	p, out := hero(z, 1, "warrior", z.Map.Spawn)
	grown(z, p, 6)                         // the soup is cooked for level 4 and up
	soup := carry(t, z, p, "food_soup", 2) // 7 health and 5 mana a second
	z.do(func() { p.HP, p.MP, p.foughtAt = p.MaxHP-100, p.MaxMP-100, time.Now() })
	var hp, mp int
	z.do(func() { hp, mp = p.HP, p.MP })
	z.Use(1, soup)
	z.do(func() {
		p.foughtAt = time.Now() // a blow just landed: no resting, only the food
		if p.Own.amount("food_soup") != 1 {
			t.Error("the soup was not eaten")
		}
	})
	buffs, ok := out.latest("buffs").([]protocol.Buff)
	if !ok || len(buffs) != 1 || buffs[0].Item != "food_soup" || buffs[0].Skill != "" || buffs[0].MS <= 0 {
		t.Fatalf("the client was not told what he ate: %+v", out.latest("buffs"))
	}
	until(t, "two seconds of soup", func() bool {
		var ok bool
		z.do(func() { p.foughtAt = time.Now(); ok = p.HP >= hp+14 && p.MP >= mp+10 })
		return ok
	})
	z.do(func() {
		if p.HP > p.MaxHP || p.MP > p.MaxMP {
			t.Errorf("mended past the top: %d / %d", p.HP, p.MP)
		}
	})
}

func TestOneFoodAndOneGourdAtATime(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	p, _ := hero(z, 1, "warrior", z.Map.Spawn)
	grown(z, p, 6)
	rice := carry(t, z, p, "food_rice", 1)
	tea := carry(t, z, p, "food_tea", 1)
	tiger := carry(t, z, p, "gourd_tiger", 1)
	stone := carry(t, z, p, "gourd_stone", 1)
	z.Use(1, rice)
	z.Use(1, tea) // replaces the rice
	z.Use(1, tiger)
	z.Use(1, stone) // replaces the tiger
	z.do(func() {
		var food, gourd []string
		for _, b := range p.buffs {
			if b.item == "" {
				t.Errorf("a skill's buff appeared from nowhere: %+v", b)
				continue
			}
			switch z.game.Content.Items[b.item].Slot {
			case "food":
				food = append(food, b.item)
			case "gourd":
				gourd = append(gourd, b.item)
			}
		}
		if len(food) != 1 || food[0] != "food_tea" {
			t.Errorf("food in hand: %v", food)
		}
		if len(gourd) != 1 || gourd[0] != "gourd_stone" {
			t.Errorf("gourd in hand: %v", gourd)
		}
	})
}

func TestGourdsRaiseTheNumbersAndEnd(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	p, _ := hero(z, 1, "warrior", z.Map.Spawn)
	grown(z, p, 6)
	var attack, defense, crit, speed float64
	z.do(func() { attack, defense, crit, speed = p.attack, p.defense, p.crit, p.full })
	tiger := carry(t, z, p, "gourd_tiger", 1) // +20% attack
	z.Use(1, tiger)
	z.do(func() {
		if math.Abs(p.attack-attack*1.2) > 0.01 {
			t.Errorf("attack %.2f, was %.2f, the gourd adds a fifth", p.attack, attack)
		}
		if p.defense != defense || p.crit != crit {
			t.Error("the tiger gourd changed more than the attack")
		}
	})
	stone := carry(t, z, p, "gourd_stone", 1) // +30% defence, and the tiger goes
	z.Use(1, stone)
	z.do(func() {
		if math.Abs(p.attack-attack) > 0.01 {
			t.Errorf("the two gourds stack: attack %.2f", p.attack)
		}
		if math.Abs(p.defense-defense*1.3) > 0.01 {
			t.Errorf("defence %.2f, was %.2f", p.defense, defense)
		}
		p.buffs[0].until = time.Now().Add(-time.Second) // drunk to the end
	})
	until(t, "the gourd to wear off", func() bool {
		var back bool
		z.do(func() { back = math.Abs(p.defense-defense) < 0.01 && p.full == speed })
		return back
	})
}

// The Fury Gourd takes all of its haste off the blow time and only half of it off a skill's
// cooldown, so a class that lives on its cooldowns does not get twice the gourd the others get.
func TestFuryGourdHurriesBlowsAndSkills(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	p, out := hero(z, 1, "warrior", z.Map.Spawn)
	grown(z, p, 6)
	var plain time.Duration
	var base float64
	z.do(func() {
		plain = p.interval
		base = z.game.Content.Skills["iron_wall"].Cooldown
	})
	fury := carry(t, z, p, "gourd_fury", 1) // haste 0.2
	z.Use(1, fury)
	z.do(func() {
		if want := time.Duration(float64(plain) / 1.2); p.interval != want {
			t.Errorf("a blow takes %v, want %v", p.interval, want)
		}
		p.MP = p.MaxMP
	})
	z.Cast(1, "iron_wall", 0)
	cd, ok := out.latest("cooldown").(protocol.Cooldown)
	if !ok || cd.Skill != "iron_wall" {
		t.Fatalf("no cooldown was sent: %+v", out.latest("cooldown"))
	}
	// half strength: 0.2 of haste shortens a 20 s cooldown by a tenth, not a fifth
	if want := int(base / 1.1 * 1000); math.Abs(float64(cd.MS-want)) > 2 {
		t.Errorf("cooldown %d ms, want %d: haste should count half on a cooldown", cd.MS, want)
	}
	z.do(func() {
		blow := float64(plain) / float64(p.interval) // how much faster he strikes
		cool := base * 1000 / float64(cd.MS)         // how much faster a skill returns
		if blow <= cool {
			t.Errorf("haste moves a blow x%.3f and a cooldown x%.3f: they must not move together", blow, cool)
		}
		if math.Abs(blow-1.2) > 0.01 || math.Abs(cool-1.1) > 0.01 {
			t.Errorf("blow x%.3f, cooldown x%.3f, want x1.2 and x1.1", blow, cool)
		}
		if p.interval >= plain || cd.MS >= int(base*1000) {
			t.Error("the gourd is no benefit at all")
		}
	})
}

func TestFoodAndGourdEndWithAFall(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	p, _ := hero(z, 1, "warrior", z.Map.Spawn)
	grown(z, p, 6)
	var attack, defense float64
	z.do(func() { attack, defense = p.attack, p.defense })
	rice := carry(t, z, p, "food_rice", 1)
	tiger := carry(t, z, p, "gourd_tiger", 1)
	z.Use(1, rice)
	z.Use(1, tiger)
	z.do(func() {
		if len(p.buffs) != 2 {
			t.Fatalf("%d things in hand, want two", len(p.buffs))
		}
		p.HP = 0
		z.die(&p.unit, time.Now())
	})
	z.do(func() {
		if len(p.buffs) != 0 {
			t.Errorf("%d buffs outlived him", len(p.buffs))
		}
		if math.Abs(p.attack-attack) > 0.01 || math.Abs(p.defense-defense) > 0.01 {
			t.Errorf("attack %.2f, defence %.2f after the fall", p.attack, p.defense)
		}
	})
}

// The plan the art side shipped is the source for the items: every item in it is in the content
// with the numbers it was given, and every shop that was asked to stock it does.
//
// Only the items and the shops are read. The same file carries the skills and the jump, which
// belong to another agent and are theirs to change: a new power or cooldown there must never fail
// the item build, so those sections are not decoded at all.
func TestThePlanIsAllInTheContent(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	raw, err := os.ReadFile("../../../docs/items_plan.json")
	if err != nil {
		t.Fatal(err)
	}
	var plan struct {
		Items map[string]config.Item `json:"items"`
		Shops map[string][]string    `json:"shops"`
	}
	if err := json.Unmarshal(raw, &plan); err != nil {
		t.Fatal(err)
	}
	if len(plan.Items) != 43 {
		t.Fatalf("the plan holds %d items", len(plan.Items))
	}
	for name, want := range plan.Items {
		got, ok := z.game.Content.Items[name]
		if !ok {
			t.Errorf("%s never reached the content", name)
			continue
		}
		if !reflect.DeepEqual(got, want) { // every field, so a stat cannot drift quietly
			t.Errorf("%s: %+v, the plan says %+v", name, got, want)
		}
	}
	for shop, goods := range plan.Shops {
		keeper := shop[:strings.Index(shop, " ")]
		sold := map[string]bool{}
		for _, n := range z.game.Content.NPCs["twin_city"] {
			if n.ID != keeper {
				continue
			}
			for _, g := range n.Shop {
				sold[g] = true
			}
		}
		for _, g := range goods {
			if !sold[g] {
				t.Errorf("%s does not sell %s", keeper, g)
			}
		}
	}
}
