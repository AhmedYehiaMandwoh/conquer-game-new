package world

import (
	"math"
	"testing"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
)

// armed gives a hero a weapon and recomputes him from it.
func armed(z *Zone, p *Player, weapon string) {
	z.do(func() {
		p.Own.Gear["weapon"] = weapon
		p.derive(z.game)
	})
}

// stand finds open ground a given distance from a point, for tests about reach.
func stand(z *Zone, at Vec, d float64) Vec {
	for a := 0.0; a < 2*math.Pi; a += .05 {
		if q := (Vec{at.X + math.Cos(a)*d, at.Y + math.Sin(a)*d}); z.Map.Landable(q) {
			return q
		}
	}
	return at
}

// dummy returns the nearest training dummy and where it stands.
func dummy(t *testing.T, z *Zone) (int64, Vec) {
	t.Helper()
	id, _ := nearest(z, "training_dummy")
	var at Vec
	z.do(func() { at = z.monsters[id].Pos })
	return id, at
}

func TestTheStaffSetsTheReach(t *testing.T) {
	z := testZone(t, nil)
	p, _ := hero(z, 1, "monkey_king", Vec{30, 20})
	for _, c := range []struct {
		weapon string
		want   float64
	}{{"", 2.2}, {"pole_1", 3.0}, {"pole_2", 3.8}, {"pole_3", 4.6}} {
		armed(z, p, c.weapon)
		z.do(func() {
			if math.Abs(p.reach-c.want) > 1e-6 {
				t.Errorf("%q: reach %.2f, want %.1f", c.weapon, p.reach, c.want)
			}
		})
	}
	z.do(func() { // Grow the Staff adds its own reach for as long as it lasts
		p.Own.Gear["weapon"] = "pole_3"
		p.derive(z.game)
		p.buffs = []buff{{"staff_grow", time.Now().Add(300 * time.Millisecond)}}
		p.derive(z.game)
		if math.Abs(p.reach-6.0) > 1e-6 {
			t.Errorf("with Grow the Staff: %.2f, want 6.0", p.reach)
		}
	})
	until(t, "the staff shrinks back", func() bool {
		var reach float64
		z.do(func() { reach = p.reach })
		return reach < 5
	})
}

func TestTheStaffReachesFurtherThanASword(t *testing.T) {
	z := testZone(t, nil)
	id, spot := dummy(t, z)
	p, out := hero(z, 1, "monkey_king", stand(z, spot, 3.9))
	armed(z, p, "pole_3")
	z.Attack(1, id)
	until(t, "a blow from 3.9 tiles", func() bool { return out.count("attack") > 0 })

	far, out2 := hero(z, 2, "monkey_king", stand(z, spot, 4.9))
	armed(z, far, "pole_3")
	z.Attack(2, id)
	until(t, "he walks the last tile", func() bool {
		var walking bool
		z.do(func() { walking = len(far.path) > 0 })
		return walking
	})
	if out2.count("attack") > 0 {
		t.Error("struck from 4.9 tiles, before closing")
	}
}

func TestTheSlamWarnsBeforeItLands(t *testing.T) {
	z := testZone(t, func(c *config.Game) {
		s := c.Content.Skills["pillar_slam"]
		s.Warmup = 0.3
		c.Content.Skills["pillar_slam"] = s
		for k, m := range c.Monsters {
			m.HP, m.Attack = 1_000_000, 1
			c.Monsters[k] = m
		}
	})
	id, spot := dummy(t, z)
	p, out := hero(z, 1, "monkey_king", near(z, spot, 1.0))
	armed(z, p, "pole_3")
	z.do(func() {
		p.Info.Level = 10
		p.derive(z.game)
		p.MP = p.MaxMP
	})
	z.Cast(1, "pillar_slam", id)
	until(t, "the warning", func() bool { return out.latest("mark") != nil })
	mark, _ := out.latest("mark").(protocol.Mark)
	if mark.Kind != "circle" || math.Abs(mark.Radius-4.5) > 1e-6 || mark.MS < 250 {
		t.Errorf("mark %+v", mark)
	}
	if out.count("skill") > 0 {
		t.Fatal("the blow landed before its wind-up was over")
	}
	until(t, "the blow lands", func() bool { return out.count("skill") > 0 })
	sk, _ := out.latest("skill").(protocol.Skill)
	if len(sk.Hits) == 0 {
		t.Error("the slam hit nothing inside its circle")
	}
}

func TestAHitTakesTheWindUpBack(t *testing.T) {
	z := testZone(t, func(c *config.Game) {
		s := c.Content.Skills["pillar_slam"]
		s.Warmup = 0.8
		c.Content.Skills["pillar_slam"] = s
	})
	id, spot := dummy(t, z)
	p, out := hero(z, 1, "monkey_king", near(z, spot, 1.0))
	armed(z, p, "pole_3")
	z.do(func() {
		p.Info.Level = 10
		p.derive(z.game)
		p.MP = p.MaxMP
	})
	z.Cast(1, "pillar_slam", id)
	until(t, "the warning", func() bool { return out.latest("mark") != nil })
	var mana int
	z.do(func() {
		mana = p.MP
		z.harm(&unit{Info: protocol.Character{ID: -999999}}, &p.unit, 1, time.Now())
	})
	until(t, "the warning is taken away", func() bool {
		m, _ := out.latest("mark").(protocol.Mark)
		return m.MS == 0
	})
	time.Sleep(900 * time.Millisecond)
	if out.count("skill") > 0 {
		t.Error("the blow landed after a hit took it back")
	}
	z.do(func() {
		skill := z.game.Content.Skills["pillar_slam"]
		if want := min(mana+skill.MP/2, p.MaxMP); p.MP != want {
			t.Errorf("mana %d after the cancel, want %d", p.MP, want)
		}
		if p.ready["pillar_slam"].Before(time.Now()) {
			t.Error("the cooldown came back with the mana")
		}
	})
}

func TestCopiesStrikeOneAfterAnother(t *testing.T) {
	z := testZone(t, func(c *config.Game) {
		cl := c.Content.Skills["clone_call"]
		cl.Duration, cl.Count, cl.Share, cl.Stagger = 4.0, 6, 0.08, 0.06
		c.Content.Skills["clone_call"] = cl
		for k, m := range c.Monsters {
			m.HP, m.Attack, m.Passive, m.Sight = 1_000_000, 1, true, 0
			c.Monsters[k] = m
		}
	})
	id, spot := dummy(t, z)
	p, out := hero(z, 1, "monkey_king", near(z, spot, 1.0))
	armed(z, p, "pole_3")
	z.do(func() {
		p.Info.Level = 10
		p.derive(z.game)
		p.MP = p.MaxMP
	})
	z.Cast(1, "clone_call", 0)
	until(t, "six copies", func() bool {
		c, _ := out.latest("clones").(protocol.Clones)
		return c.N == 6
	})
	z.do(func() {
		p.MP, p.castAt, p.swingAt, p.ready = p.MaxMP, time.Time{}, time.Time{}, map[string]time.Time{}
	})
	var before int
	z.do(func() { before = z.monsters[id].HP })
	z.Cast(1, "staff_jab", id)
	until(t, "his own blow", func() bool { return out.count("skill") > 0 })
	z.do(func() { p.target, p.queued = 0, "" }) // stop him swinging again, so the count is exact
	sk, _ := out.latest("skill").(protocol.Skill)
	if len(sk.Hits) != 1 {
		t.Fatalf("his blow carries %d hits, want one: the copies are their own frames", len(sk.Hits))
	}
	if n := out.count("copy"); n != 0 {
		t.Fatalf("%d copies struck in the same instant as him", n)
	}
	until(t, "the first copy", func() bool { return out.count("copy") > 0 })
	if n := out.count("copy"); n >= 6 {
		t.Errorf("%d copies landed together, want them one at a time", n)
	}
	until(t, "all six", func() bool { return out.count("copy") == 6 })
	last, _ := out.latest("copy").(protocol.Copy)
	want := max(1, int(math.Round(float64(sk.Hits[0].Damage)*0.08)))
	if last.Damage != want {
		t.Errorf("a copy hit for %d, want %d", last.Damage, want)
	}
	if last.ID != 1 {
		t.Errorf("a copy's blow is not attributed to the player: %+v", last)
	}
	if last.By != cloneID(1, 5) {
		t.Errorf("the last blow came from %d, want the sixth copy %d", last.By, cloneID(1, 5))
	}
	z.do(func() {
		total := sk.Hits[0].Damage + 6*last.Damage
		if got := before - z.monsters[id].HP; got != total {
			t.Errorf("the target lost %d, want %d", got, total)
		}
		if got := z.monsters[id].hurtBy[1]; got != total {
			t.Errorf("his share of the kill is %d, want %d", got, total)
		}
	})
}

func TestTheCleaveTakesThePackInFront(t *testing.T) {
	z := testZone(t, func(c *config.Game) {
		c.Combat.Spread, c.Combat.CritPerAgility = 0, 0 // the numbers below are then exact
		for k, m := range c.Monsters {
			m.HP, m.Attack, m.Passive, m.Sight = 1_000_000, 1, true, 0
			c.Monsters[k] = m
		}
	})
	var ids []int64
	z.do(func() {
		for id := range z.monsters {
			ids = append(ids, id)
		}
	})
	if len(ids) < 5 {
		t.Fatalf("the map has %d monsters, want five for this", len(ids))
	}
	p, out := hero(z, 1, "monkey_king", Vec{30, 20})
	armed(z, p, "pole_1") // reach 3.0: three in front, one behind, one too far
	var at Vec
	z.do(func() {
		at = p.Pos
		for _, m := range z.monsters { // everything else well out of the way
			m.Pos = Vec{at.X - 60, at.Y - 60}
		}
	})
	front := []Vec{{at.X + 2.4, at.Y}, {at.X + 2.0, at.Y + 1.2}, {at.X + 2.0, at.Y - 1.2}}
	behind, beyond := Vec{at.X - 2.4, at.Y}, Vec{at.X + 3.6, at.Y}
	for i, v := range front {
		z.do(func() { z.monsters[ids[i]].Pos = v })
	}
	z.do(func() {
		z.monsters[ids[3]].Pos = behind
		z.monsters[ids[4]].Pos = beyond
		p.Info.Level = 10
		p.derive(z.game)
		p.MP = p.MaxMP
		p.target = ids[0] // so the arc points straight ahead
	})
	before := map[int64]int{}
	z.do(func() {
		for _, id := range ids[:5] {
			before[id] = z.monsters[id].HP
		}
	})
	z.Cast(1, "reaping_arc", 0)
	until(t, "the arc", func() bool { return out.count("skill") > 0 })
	sk, _ := out.latest("skill").(protocol.Skill)
	if len(sk.Hits) != 3 {
		t.Fatalf("%d monsters were hit, want the three in front", len(sk.Hits))
	}
	z.do(func() {
		for i, id := range ids[:5] {
			lost := before[id] - z.monsters[id].HP
			switch {
			case i < 3 && lost <= 0:
				t.Errorf("the monster at %v in the arc took nothing", front[i])
			case i >= 3 && lost != 0:
				t.Errorf("the monster %d outside the arc took %d", i, lost)
			}
		}
	})
}

func TestTheCleaveCostsManaAndWaitsItsTurn(t *testing.T) {
	z := testZone(t, func(c *config.Game) {
		for k, m := range c.Monsters {
			m.HP, m.Attack, m.Passive, m.Sight = 1_000_000, 1, true, 0
			c.Monsters[k] = m
		}
	})
	id, spot := dummy(t, z)
	p, out := hero(z, 1, "monkey_king", near(z, spot, 1.0))
	armed(z, p, "pole_3")
	z.do(func() {
		p.Info.Level = 10
		p.derive(z.game)
		p.MP = p.MaxMP
		p.target = id
	})
	z.Cast(1, "reaping_arc", 0)
	until(t, "the arc", func() bool { return out.count("skill") > 0 })
	n := out.count("skill")
	z.Cast(1, "reaping_arc", 0) // still cooling down
	time.Sleep(200 * time.Millisecond)
	if out.count("skill") != n {
		t.Error("cleaved inside the cooldown")
	}
	z.do(func() { p.MP, p.castAt, p.swingAt, p.ready = 0, time.Time{}, time.Time{}, map[string]time.Time{} })
	z.Cast(1, "reaping_arc", 0)
	time.Sleep(200 * time.Millisecond)
	if out.count("skill") != n {
		t.Error("cleaved without mana")
	}
}

func TestTheCleaveHitsSofterThanTheJab(t *testing.T) {
	z := testZone(t, func(c *config.Game) {
		c.Combat.Spread, c.Combat.CritPerAgility = 0, 0
		for k, m := range c.Monsters {
			m.HP, m.Attack, m.Passive, m.Sight = 1_000_000, 1, true, 0
			c.Monsters[k] = m
		}
	})
	id, spot := dummy(t, z)
	p, out := hero(z, 1, "monkey_king", near(z, spot, 1.0))
	armed(z, p, "pole_3")
	z.do(func() {
		p.Info.Level = 10
		p.derive(z.game)
		p.MP = p.MaxMP
	})
	z.Cast(1, "staff_jab", id)
	until(t, "the jab", func() bool { return out.count("skill") > 0 })
	jab, _ := out.latest("skill").(protocol.Skill)
	z.do(func() {
		p.MP, p.castAt, p.swingAt, p.target, p.ready = p.MaxMP, time.Time{}, time.Time{}, id, map[string]time.Time{}
	})
	z.Cast(1, "reaping_arc", 0)
	until(t, "the arc", func() bool { return out.count("skill") == 2 })
	arc, _ := out.latest("skill").(protocol.Skill)
	if len(arc.Hits) == 0 || len(jab.Hits) == 0 {
		t.Fatal("nothing was hit")
	}
	if arc.Hits[0].Damage >= jab.Hits[0].Damage {
		t.Errorf("the cleave hits for %d, the jab for %d: the cleave must be softer on each target",
			arc.Hits[0].Damage, jab.Hits[0].Damage)
	}
}

func TestManaAndCooldownStillHold(t *testing.T) {
	z := testZone(t, nil)
	id, spot := dummy(t, z)
	p, out := hero(z, 1, "monkey_king", near(z, spot, 1.0))
	armed(z, p, "pole_3")
	z.do(func() {
		p.Info.Level = 10
		p.derive(z.game)
		p.MP = p.MaxMP
	})
	z.Cast(1, "staff_jab", id)
	until(t, "the jab", func() bool { return out.count("skill") > 0 })
	n := out.count("skill")
	z.Cast(1, "staff_jab", id) // still cooling down
	time.Sleep(200 * time.Millisecond)
	if out.count("skill") != n {
		t.Error("cast inside the cooldown")
	}
	z.do(func() { p.MP, p.castAt, p.swingAt, p.ready = 0, time.Time{}, time.Time{}, map[string]time.Time{} })
	z.Cast(1, "sweeping_staff", 0)
	time.Sleep(200 * time.Millisecond)
	if out.count("skill") != n {
		t.Error("cast without mana")
	}
}
