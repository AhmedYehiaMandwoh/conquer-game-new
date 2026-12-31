package world

import (
	"encoding/json"
	"testing"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
)

func townsman(z *Zone, key string) (id int64, at Vec) {
	z.do(func() {
		for _, n := range z.npcs {
			if n.def.ID == key {
				id, at = n.Info.ID, n.Pos
			}
		}
	})
	return
}

func near(z *Zone, at Vec, r float64) Vec {
	for {
		if p := around(at, r); z.Map.Landable(p) {
			return p
		}
	}
}

func (b *Belongings) amount(item string) (n int) {
	for _, s := range b.Bag {
		if s.Item == item {
			n += s.N
		}
	}
	return
}

func TestShop(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	id, at := townsman(z, "merchant")
	p, out := hero(z, 1, "warrior", near(z, at, 2))
	z.do(func() { p.Own.Gold = 100 })
	z.Buy(1, id, "potion_hp", 2)
	z.Buy(1, id, "glaive_3", 1)     // not on sale here
	z.Buy(1, id, "potion_hp", -5)   // nonsense amounts
	z.Buy(1, id, "potion_hp", 1000) //
	z.Buy(1, id, "potion_hp", 50)   // too expensive
	z.do(func() {
		if p.Own.Gold != 76 || p.Own.amount("potion_hp") != 7 || p.Own.amount("glaive_3") != 0 {
			t.Errorf("after buying: %d gold, %+v", p.Own.Gold, p.Own.Bag[:4])
		}
	})
	z.Sell(1, id, 0, 500) // only what is there
	z.Sell(1, id, 0, 1)
	z.Sell(1, id, -1, 1)
	z.Sell(1, id, 9999, 1)
	z.do(func() {
		if p.Own.Gold != 76+7*3 || p.Own.amount("potion_hp") != 0 {
			t.Errorf("after selling: %d gold, %+v", p.Own.Gold, p.Own.Bag[:4])
		}
		p.Pos = z.Map.Spawn
		for z.npcs[id].Pos.dist(p.Pos) <= tradeReach {
			p.Pos.X++
		}
	})
	z.Buy(1, id, "potion_hp", 1)
	z.do(func() {
		if p.Own.amount("potion_hp") != 0 {
			t.Error("bought from across the city")
		}
	})
	z.Hurry(1, true)
	z.Talk(1, id) // runs back and opens the shop
	until(t, "the shop to open", func() bool { return out.count("dialog") > 0 })
}

func TestEquipment(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	p, _ := hero(z, 1, "warrior", z.Map.Spawn)
	var bare float64
	z.do(func() {
		bare = p.defense
		p.Own.add(&z.game.Content, "helmet_iron", 1)
		p.Own.add(&z.game.Content, "staff_1", 1)
	})
	z.Use(1, 2) // level 3 item at level 1
	z.Use(1, 3) // another class's weapon
	z.do(func() {
		if p.defense != bare || p.Own.Gear["weapon"] != "glaive_1" {
			t.Error("wore something forbidden")
		}
		p.Info.Level = 3
	})
	z.Use(1, 2)
	z.do(func() {
		if p.Own.Gear["helmet"] != "helmet_iron" || p.defense < bare+5 || !p.entity().Helm || p.Own.amount("helmet_iron") != 0 {
			t.Errorf("helmet not worn: %+v", p.Own.Gear)
		}
		for i := range p.Own.Bag {
			p.Own.Bag[i] = Slot{"ring_bone", 1}
		}
	})
	z.Unequip(1, "helmet") // no room
	z.do(func() {
		if p.Own.Gear["helmet"] == "" {
			t.Error("the helmet vanished")
		}
		p.Own.Bag[5] = Slot{}
	})
	z.Unequip(1, "helmet")
	z.do(func() {
		if p.Own.Gear["helmet"] != "" || p.Own.amount("helmet_iron") != 1 {
			t.Error("the helmet did not return to the bag")
		}
	})
}

func TestSwapKeepsEveryItem(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	p, _ := hero(z, 1, "mage", z.Map.Spawn)
	for _, s := range [][2]int{{0, 1}, {1, 0}, {0, 9}, {9, 0}, {0, 0}, {-1, 2}, {2, 999}, {5, 6}} {
		z.Swap(1, s[0], s[1])
	}
	z.do(func() {
		p.Own.Bag[7] = Slot{"potion_hp", 97}
		for i, s := range p.Own.Bag[:7] {
			if s.Item == "potion_hp" {
				p.Own.Bag[0], p.Own.Bag[i] = p.Own.Bag[i], p.Own.Bag[0]
			}
		}
	})
	z.Swap(1, 0, 7) // stacks merge up to 99
	z.do(func() {
		if p.Own.amount("potion_hp") != 102 || p.Own.amount("potion_mp") != 5 || p.Own.Bag[7].N != 99 {
			t.Errorf("items lost or copied: %+v", p.Own.Bag[:10])
		}
	})
}

func TestPotion(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	p, _ := hero(z, 1, "warrior", z.Map.Spawn)
	z.Use(1, 0)                                        // healthy: not wasted
	z.do(func() { p.HP, p.foughtAt = 10, time.Now() }) // fighting: nothing heals by itself
	z.Use(1, 0)
	z.Use(1, 0) // still on cooldown
	z.do(func() {
		if p.HP != 100 || p.Own.amount("potion_hp") != 4 {
			t.Errorf("%d hp, %d potions left", p.HP, p.Own.amount("potion_hp"))
		}
	})
}

// A jump asked for in the air is kept, the newest one, and carried out as soon as the legs are free.
// Walking somewhere else forgets it: one click must jump, and one order must not be two.
func TestJumpKeptForTheLanding(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	p, out := hero(z, 1, "warrior", z.Map.Spawn)
	from := z.Map.Spawn
	z.Jump(1, Vec{from.X, from.Y + 6})
	z.Jump(1, Vec{from.X + 6, from.Y}) // in the air: kept, not dropped
	until(t, "the jump that waited for the landing", func() (ok bool) {
		z.do(func() { ok = out.count("jump") == 2 })
		return
	})
	until(t, "him landing", func() (ok bool) { z.do(func() { ok = p.air == 0 }); return })
	z.Jump(1, Vec{from.X, from.Y + 6})
	until(t, "the third jump", func() (ok bool) { z.do(func() { ok = out.count("jump") == 3 }); return })
	z.Jump(1, Vec{from.X + 6, from.Y})
	z.Move(1, Vec{from.X, from.Y + 3}) // another order forgets the jump he asked for in the air
	until(t, "him walking on", func() (ok bool) { z.do(func() { ok = p.air == 0 }); return })
	z.do(func() {
		if n := out.count("jump"); n != 3 {
			t.Errorf("%d jumps, want 3: a jump asked for in the air is kept, and a walk order drops it", n)
		}
	})
}

func TestJump(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	p, out := hero(z, 1, "warrior", z.Map.Spawn)
	from, c := z.Map.Spawn, z.game.Combat
	z.Jump(1, Vec{from.X, from.Y + 60})
	z.Jump(1, Vec{from.X, from.Y - 5}) // no steering in the air
	z.Move(1, Vec{from.X, from.Y + 3}) // walks after landing
	var land Vec
	z.do(func() {
		land = p.path[0]
		if d := from.dist(land); d > c.JumpRange+.01 || d < 1 || !z.Map.Landable(land) || p.air == 0 {
			t.Errorf("jumped %.2f tiles to %v", d, land)
		}
		if s := z.snapshot(p); s.Pos != land {
			t.Error("a jumper must be stored where they land")
		}
	})
	z.Attack(1, -1)
	until(t, "the landing", func() (ok bool) { z.do(func() { ok = p.air == 0 }); return })
	z.Jump(1, from) // legs need a moment
	if out.count("jump") != 1 {
		t.Fatalf("%d jumps", out.count("jump"))
	}
	until(t, "the walk after landing", func() (ok bool) {
		z.do(func() { ok = p.Pos.dist(Vec{from.X, from.Y + 3}) < .1 })
		return
	})
	// roofs are no place to land
	z.do(func() { p.Pos = Vec{21.5, 14.5}; p.jumpAt = time.Time{} })
	z.Jump(1, Vec{14, 14})
	z.do(func() {
		if len(p.path) == 1 && !z.Map.Landable(p.path[0]) {
			t.Errorf("landed on a roof at %v", p.path[0])
		}
	})
	for y := range z.Map.Height {
		for x := range z.Map.Width {
			if at := (Vec{float64(x) + .5, float64(y) + .5}); z.Map.Landable(at) && len(z.Map.FindPath(at, z.Map.Spawn)) == 0 && at.dist(z.Map.Spawn) > 1 {
				t.Fatalf("%v is a trap", at)
			}
		}
	}
}

func TestSkills(t *testing.T) {
	t.Parallel()
	z := testZone(t, func(c *config.Game) {
		m := c.Monsters["moon_fox"]
		m.HP, m.Attack = 100000, 1
		c.Monsters["moon_fox"] = m
	})
	id, at := nearest(z, "moon_fox")
	p, out := hero(z, 1, "warrior", at)
	z.Cast(1, "spirit_bolt", id) // a mage's skill
	z.Cast(1, "iron_wall", 0)    // level 3
	z.Cast(1, "nonsense", id)
	z.do(func() {
		if p.queued != "" || len(p.buffs) > 0 || p.MP != p.MaxMP {
			t.Error("cast something it may not")
		}
	})
	z.Cast(1, "ember_cut", id)
	until(t, "the cut", func() bool { return out.count("skill") == 1 })
	for range 50 {
		z.Cast(1, "ember_cut", id)
	}
	z.do(func() {
		if p.MP > p.MaxMP-z.game.Content.Skills["ember_cut"].MP || p.queued != "" {
			t.Errorf("mana %d of %d, queued %q", p.MP, p.MaxMP, p.queued)
		}
		if h := out.latest("skill").(protocol.Skill); len(h.Hits) != 1 || h.Hits[0].ID != id || h.Hits[0].Damage < 1 {
			t.Errorf("wrong hits: %+v", h)
		}
		p.Info.Level = 5
		p.derive(z.game)
		p.HP, p.MP = p.MaxHP, p.MaxMP
	})
	time.Sleep(castPause)
	var before float64
	z.do(func() { before = p.defense })
	z.Cast(1, "iron_wall", 0)
	z.do(func() {
		if p.defense < before*1.59 || len(p.buffs) != 1 {
			t.Errorf("defense %.1f, was %.1f", p.defense, before)
		}
		p.buffs[0].until = time.Now()
	})
	time.Sleep(60 * time.Millisecond)
	z.do(func() {
		if p.defense != before {
			t.Error("the buff never ends")
		}
		m := z.monsters[id]
		m.path, m.target = nil, 0
		p.Pos, p.target, p.path, p.swingAt = near(z, m.Pos, 6), 0, nil, time.Time{}
	})
	time.Sleep(castPause)
	z.Cast(1, "dragon_leap", id)
	until(t, "the leap", func() bool { h, ok := out.latest("skill").(protocol.Skill); return ok && h.Leap != nil })
	z.do(func() {
		if d := p.Pos.dist(z.monsters[id].Pos); d > 2.5 || !z.Map.Landable(p.Pos) {
			t.Errorf("leapt to %.1f tiles away", d)
		}
		p.MP = 0
	})
	n := out.count("skill")
	time.Sleep(castPause)
	z.Cast(1, "whirl", 0)
	if out.count("skill") != n {
		t.Error("cast without mana")
	}
}

func TestEverySkillWorks(t *testing.T) {
	t.Parallel()
	z := testZone(t, func(c *config.Game) {
		for k, m := range c.Monsters {
			m.HP, m.Attack = 1000000, 1
			c.Monsters[k] = m
		}
	})
	heroes := map[string]*Player{}
	outs := map[string]*recorder{}
	id, _ := nearest(z, "training_dummy")
	var spot Vec
	z.do(func() { spot = z.monsters[id].Pos })
	n := int64(1)
	for class := range z.game.Classes {
		heroes[class], outs[class] = hero(z, n, class, near(z, spot, 2))
		n++
	}
	for name, s := range z.game.Content.Skills {
		p := heroes[s.Class]
		z.do(func() {
			p.Info.Level = 10
			p.derive(z.game)
			p.MP, p.castAt, p.swingAt, p.target = p.MaxMP, time.Time{}, time.Time{}, 0
			for _, o := range outs {
				o.Send("skill", nil)
			}
		})
		z.Cast(p.Info.ID, name, id)
		until(t, name, func() (ok bool) {
			z.do(func() {
				for _, o := range outs {
					h, has := o.latest("skill").(protocol.Skill)
					ok = ok || (has && h.Skill == name && (len(h.Hits) > 0 || s.Power == 0))
				}
			})
			return
		})
	}
}

func TestLoot(t *testing.T) {
	t.Parallel()
	z := testZone(t, func(c *config.Game) {
		m := c.Monsters["moon_fox"]
		m.HP, m.Gold, m.Loot = 1, [2]int{7, 7}, []config.Loot{{Item: "ring_bone", Chance: 1}}
		c.Monsters["moon_fox"] = m
	})
	id, at := nearest(z, "moon_fox")
	p, out := hero(z, 1, "warrior", at)
	thief, _ := hero(z, 2, "assassin", at)
	z.Attack(1, id)
	until(t, "loot", func() bool { return out.count("drop") == 2 })
	var ids []int64
	z.do(func() {
		for i := range z.drops {
			ids = append(ids, i)
		}
	})
	for _, i := range ids {
		z.do(func() { d := z.drops[i]; thief.Pos = Vec{d.X, d.Y} })
		z.Pickup(2, i)
		time.Sleep(50 * time.Millisecond)
	}
	z.do(func() {
		if thief.Own.Gold != 100 || len(z.drops) != 2 {
			t.Error("stole fresh loot")
		}
	})
	for n, i := range ids {
		z.Pickup(1, i)
		until(t, "pickup", func() bool { return out.count("got") == n+1 })
	}
	z.do(func() {
		if p.Own.Gold != 107 || p.Own.amount("ring_bone") != 1 || len(z.drops) != 0 {
			t.Errorf("%d gold, %d rings, %d drops", p.Own.Gold, p.Own.amount("ring_bone"), len(z.drops))
		}
	})
	z.Discard(1, 0)
	z.do(func() {
		if p.Own.amount("potion_hp") != 0 || len(z.drops) != 1 {
			t.Error("discarding failed")
		}
	})
}

func TestQuest(t *testing.T) {
	t.Parallel()
	z := testZone(t, func(c *config.Game) {
		m := c.Monsters["training_dummy"]
		m.HP = 1
		c.Monsters["training_dummy"] = m
	})
	_, elder := townsman(z, "elder")
	id, at := nearest(z, "training_dummy")
	p, _ := hero(z, 1, "archer", at)
	z.AcceptQuest(1, "first_steps") // far away
	z.do(func() {
		if len(p.Own.Active) != 0 {
			t.Error("accepted from afar")
		}
		p.Pos = near(z, elder, 2)
	})
	z.AcceptQuest(1, "wolf_pack") // out of order
	z.AcceptQuest(1, "first_steps")
	z.FinishQuest(1, "first_steps") // nothing done yet
	z.do(func() {
		if len(p.Own.Active) != 1 || len(p.Own.Done) != 0 {
			t.Errorf("quests: %+v %+v", p.Own.Active, p.Own.Done)
		}
		p.Pos = at
	})
	z.Attack(1, id)
	until(t, "the kill to count", func() (ok bool) { z.do(func() { ok = p.Own.Active["first_steps"] == 1 }); return })
	z.do(func() { p.Pos, p.path = near(z, elder, 2), nil })
	xp := 0
	z.do(func() { xp = p.XP })
	z.FinishQuest(1, "first_steps")
	z.FinishQuest(1, "first_steps") // one reward only
	z.AcceptQuest(1, "first_steps")
	z.do(func() {
		if p.Own.Gold != 130 || p.XP != xp+20 || p.Own.amount("potion_hp") != 6 || len(p.Own.Done) != 1 || len(p.Own.Active) != 0 {
			t.Errorf("reward: %d gold, %d xp, %+v", p.Own.Gold, p.XP-xp, p.Own)
		}
	})
}

func TestBelongingsSurviveStorage(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	b, _ := Restore(z.game, "mage", 0, nil)
	b.add(&z.game.Content, "ring_jade", 1)
	b.Active["boar_trouble"], b.Gold = 3, 555
	raw, _ := json.Marshal(b)
	c, err := Restore(z.game, "mage", b.Gold, raw)
	if again, _ := json.Marshal(c); err != nil || string(again) != string(raw) || c.Gold != 555 {
		t.Fatalf("%v\n%s\n%s", err, raw, again)
	}
	c, err = Restore(z.game, "mage", 1, []byte(`{"bag":[{"item":"gone","n":3}],"gear":{"ring":"gone"}}`))
	if err != nil || c.Bag[0].N != 0 || len(c.Gear) != 0 || len(c.Bag) != z.game.Content.Start.Bag {
		t.Fatalf("removed items must not break loading: %+v %v", c, err)
	}
}

func TestTempering(t *testing.T) {
	t.Parallel()
	z := testZone(t, nil)
	id, at := townsman(z, "smith")
	p, out := hero(z, 1, "warrior", near(z, at, 2))
	other, _ := townsman(z, "tailor")
	var before float64
	z.do(func() { before = p.attack; p.Own.Gold = 1000 })
	z.Temper(1, id) // no material
	z.do(func() {
		if p.Own.Forge != 0 || p.Own.Gold != 1000 {
			t.Errorf("tempered for nothing: +%d, %d gold", p.Own.Forge, p.Own.Gold)
		}
		p.Own.add(&z.game.Content, "star_iron", 5)
	})
	z.Temper(1, other) // sells armour only
	z.Temper(1, id)
	z.Temper(1, id)
	z.Temper(1, id) // the material is used up
	z.do(func() {
		if p.Own.Forge != 2 || p.Own.amount("star_iron") != 0 || p.Own.Gold != 1000-60-120 || p.attack <= before*1.07 {
			t.Errorf("+%d, %d left, %d gold, attack %.1f from %.1f", p.Own.Forge, p.Own.amount("star_iron"), p.Own.Gold, p.attack, before)
		}
	})
	if out.count("tempered") != 2 {
		t.Error("the client was not told")
	}
	raw, _ := json.Marshal(p.Own.clone())
	if b, err := Restore(z.game, "warrior", 0, raw); err != nil || b.Forge != 2 {
		t.Errorf("stored as +%d, %v", b.Forge, err)
	}
	z.do(func() {
		p.Own.Forge, p.Own.Gold = len(z.game.Content.Forge.Steps), 1e6
		p.Own.add(&z.game.Content, "star_iron", 99)
	})
	z.Temper(1, id)
	z.do(func() {
		if p.Own.Forge != len(z.game.Content.Forge.Steps) || p.Own.amount("star_iron") != 99 {
			t.Error("tempered beyond the limit")
		}
	})
}
