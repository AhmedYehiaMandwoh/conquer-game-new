package world

import (
	"encoding/json"
	"log/slog"
	"maps"
	"math/rand/v2"
	"slices"
	"time"

	"twinrealms/server/internal/config"
	"twinrealms/server/internal/protocol"
)

const (
	tradeReach  = 6.0
	pickupReach = 1.2
)

// Slot is one square of the bag; N is 0 when it is empty.
type Slot struct {
	Item string `json:"item,omitempty"`
	N    int    `json:"n,omitempty"`
}

// Belongings is everything a character owns or has done. It is stored as JSON.
type Belongings struct {
	Gold   int               `json:"-"` // its own database column
	Bag    []Slot            `json:"bag"`
	Gear   map[string]string `json:"gear"`
	Active map[string]int    `json:"active"` // quest -> kills
	Done   []string          `json:"done"`
	Forge  int               `json:"forge,omitempty"` // how often the weapon was tempered
	Owed   map[string]int    `json:"owed,omitempty"`  // rewards waiting for room in the bag
}

// Restore reads stored belongings. Without any it hands out the starter kit.
func Restore(g *config.Game, class string, gold int, state []byte) (b Belongings, err error) {
	c := &g.Content
	if state == nil {
		b = Belongings{Gold: gold + c.Start.Gold, Gear: map[string]string{"weapon": c.Start.Gear[class]}}
	} else if err = json.Unmarshal(state, &b); err != nil {
		return b, err
	} else {
		b.Gold = gold
	}
	if b.Gear == nil {
		b.Gear = map[string]string{}
	}
	if b.Active == nil {
		b.Active = map[string]int{}
	}
	for i, s := range b.Bag { // items removed from the game
		if _, ok := c.Items[s.Item]; s.N > 0 && !ok {
			slog.Warn("unknown item dropped", "item", s.Item, "n", s.N)
			b.Bag[i] = Slot{}
		}
	}
	for slot, item := range b.Gear {
		if _, ok := c.Items[item]; !ok {
			delete(b.Gear, slot)
		}
	}
	for len(b.Bag) < c.Start.Bag {
		b.Bag = append(b.Bag, Slot{})
	}
	if state == nil {
		for _, i := range c.Start.Items {
			b.add(c, i.Item, i.N)
		}
	}
	return b, nil
}

func (b *Belongings) clone() Belongings {
	return Belongings{b.Gold, slices.Clone(b.Bag), maps.Clone(b.Gear), maps.Clone(b.Active), slices.Clone(b.Done), b.Forge, maps.Clone(b.Owed)}
}

func (b *Belongings) view() any {
	c := b.clone()
	return map[string]any{"gold": c.Gold, "slots": c.Bag, "gear": c.Gear, "forge": c.Forge}
}

func (b *Belongings) quests() protocol.Quests {
	c := b.clone()
	return protocol.Quests{Active: c.Active, Done: c.Done}
}

// add puts n pieces into the bag, all or nothing.
func (b *Belongings) add(c *config.Content, item string, n int) bool {
	limit := max(1, c.Items[item].Stack)
	bag := slices.Clone(b.Bag)
	for pass := range 2 { // fill open stacks first
		for i := range bag {
			if n > 0 && ((pass == 0 && bag[i].N > 0 && bag[i].Item == item) || (pass == 1 && bag[i].N == 0)) {
				k := min(n, limit-bag[i].N)
				if k > 0 {
					bag[i] = Slot{item, bag[i].N + k}
					n -= k
				}
			}
		}
	}
	if n > 0 {
		return false
	}
	b.Bag = bag
	return true
}

func (b *Belongings) take(slot, n int) {
	if b.Bag[slot].N -= n; b.Bag[slot].N <= 0 {
		b.Bag[slot] = Slot{}
	}
}

// at returns the content of a slot the client named.
func (b *Belongings) at(slot int) (Slot, bool) {
	if slot < 0 || slot >= len(b.Bag) || b.Bag[slot].N == 0 {
		return Slot{}, false
	}
	return b.Bag[slot], true
}

func (p *Player) notice(text string) {
	p.Out.Send("chat", protocol.Chat{Channel: "system", Text: text})
}

func (p *Player) sendBag() { p.Out.Send("bag", p.Own.view()) }

// act runs f for a living player.
func (z *Zone) act(id int64, f func(p *Player)) {
	z.do(func() {
		if p := z.players[id]; p != nil && p.alive() {
			f(p)
		}
	})
}

// refit recomputes a player after gear or buffs changed.
func (z *Zone) refit(p *Player) {
	speed, reach := p.Speed, p.reach
	p.derive(z.game)
	if p.reach != reach {
		z.stance(p)
	}
	z.broadcast(0, "health", p.health())
	p.Out.Send("stats", p.stats(&z.game.Combat))
	if p.Speed != speed && len(p.path) > 0 && p.air == 0 {
		z.stride(&p.unit)
	}
}

// stance tells everyone how far this player's weapon reaches now.
func (z *Zone) stance(p *Player) {
	z.broadcast(0, "stance", protocol.Stance{ID: p.Info.ID, Reach: p.reach})
}

// Use drinks a potion or puts equipment on.
func (z *Zone) Use(id int64, slot int) {
	z.act(id, func(p *Player) {
		s, ok := p.Own.at(slot)
		if !ok {
			return
		}
		it, now := z.game.Content.Items[s.Item], time.Now()
		if it.Slot == "material" {
			p.notice("A smith can temper your weapon with this.")
			return
		}
		if it.Eaten() {
			z.consume(p, slot, s.Item, it, now)
			return
		}
		if it.Slot != "potion" {
			z.equip(p, slot, s.Item, it)
			return
		}
		if now.Before(p.potionAt) {
			return
		}
		if (it.HealHP == 0 || p.HP == p.MaxHP) && (it.HealMP == 0 || p.MP == p.MaxMP) {
			p.notice("You do not need that now.")
			return
		}
		wait := time.Duration(z.game.Combat.PotionCooldown * float64(time.Second))
		p.potionAt = now.Add(wait)
		p.HP, p.MP = min(p.MaxHP, p.HP+it.HealHP), min(p.MaxMP, p.MP+it.HealMP)
		p.Own.take(slot, 1)
		p.sendBag()
		p.Out.Send("cooldown", protocol.Cooldown{Skill: "potion", MS: int(wait / time.Millisecond)})
		p.Out.Send("stats", p.stats(&z.game.Combat))
		z.broadcast(0, "health", p.health())
	})
}

// consume eats a food or drinks a gourd. One of each works at a time: a second replaces the first,
// and both end when he falls.
func (z *Zone) consume(p *Player, slot int, name string, it config.Item, now time.Time) {
	if len(it.Classes) > 0 && !slices.Contains(it.Classes, p.Info.Class) {
		p.notice("Your class cannot use " + it.Name + ".")
		return
	}
	if p.Info.Level < it.Level {
		p.notice(it.Name + " needs a higher level.")
		return
	}
	kept := []buff{}
	for _, b := range p.buffs {
		if b.item == "" || z.game.Content.Items[b.item].Slot != it.Slot {
			kept = append(kept, b)
		}
	}
	p.buffs = append(kept, buff{item: name, until: now.Add(time.Duration(it.Lasts * float64(time.Second)))})
	p.Own.take(slot, 1)
	p.sendBag()
	p.sendBuffs(now)
	z.refit(p)
}

func (z *Zone) equip(p *Player, slot int, name string, it config.Item) {
	if len(it.Classes) > 0 && !slices.Contains(it.Classes, p.Info.Class) {
		p.notice("Your class cannot use " + it.Name + ".")
		return
	}
	if p.Info.Level < it.Level {
		p.notice(it.Name + " needs a higher level.")
		return
	}
	p.Own.Bag[slot] = Slot{}
	if old := p.Own.Gear[it.Slot]; old != "" {
		p.Own.Bag[slot] = Slot{old, 1}
	}
	p.Own.Gear[it.Slot] = name
	z.dressed(p)
}

func (z *Zone) dressed(p *Player) {
	p.sendBag()
	z.refit(p)
	z.look(p)
}

func (z *Zone) look(p *Player) {
	z.broadcast(0, "look", protocol.Look{ID: p.Info.ID, Helm: p.Own.Gear["helmet"] != "", Guild: p.Guild.Name})
}

// Unequip moves worn gear back into the bag.
func (z *Zone) Unequip(id int64, gear string) {
	z.act(id, func(p *Player) {
		item := p.Own.Gear[gear]
		if item == "" {
			return
		}
		if !p.Own.add(&z.game.Content, item, 1) {
			p.notice("Your bag is full.")
			return
		}
		delete(p.Own.Gear, gear)
		z.dressed(p)
	})
}

// Swap moves a bag slot onto another.
func (z *Zone) Swap(id int64, from, to int) {
	z.act(id, func(p *Player) {
		b := p.Own.Bag
		a, ok := p.Own.at(from)
		if !ok || to < 0 || to >= len(b) || from == to {
			return
		}
		if limit := z.game.Content.Items[a.Item].Stack; b[to].N > 0 && b[to].Item == a.Item && limit > 1 {
			k := min(a.N, limit-b[to].N)
			b[to].N += k
			p.Own.take(from, k)
		} else {
			b[from], b[to] = b[to], b[from]
		}
		p.sendBag()
	})
}

// Discard drops a bag slot on the ground, where anyone may take it.
func (z *Zone) Discard(id int64, slot int) {
	z.act(id, func(p *Player) {
		if s, ok := p.Own.at(slot); ok && p.air == 0 {
			p.Own.take(slot, s.N)
			z.put(p.Pos, drop{Drop: protocol.Drop{Item: s.Item, N: s.N}}, time.Now())
			p.sendBag()
		}
	})
}

// trader returns the shopkeeper if the player stands close enough.
func (z *Zone) trader(p *Player, id int64) *npc {
	n := z.npcs[id]
	if n == nil || n.def.Role != "shop" || n.Pos.dist(p.Pos) > tradeReach {
		p.notice("The merchant is too far away.")
		return nil
	}
	return n
}

func (z *Zone) Buy(id, seller int64, item string, count int) {
	z.act(id, func(p *Player) {
		n := z.trader(p, seller)
		if n == nil || count < 1 || count > 99 || !slices.Contains(n.def.Shop, item) {
			return
		}
		cost := z.game.Content.Items[item].Price * count
		if p.Own.Gold < cost {
			p.notice("You do not have enough gold.")
			return
		}
		if !p.Own.add(&z.game.Content, item, count) {
			p.notice("Your bag is full.")
			return
		}
		p.Own.Gold -= cost
		p.sendBag()
		p.Out.Send("traded", map[string]any{"item": item, "n": count, "gold": -cost})
	})
}

func (z *Zone) Sell(id, buyer int64, slot, count int) {
	z.act(id, func(p *Player) {
		s, ok := p.Own.at(slot)
		if z.trader(p, buyer) == nil || !ok || count < 1 {
			return
		}
		count = min(count, s.N)
		gold := z.game.Content.Items[s.Item].Price * z.game.Combat.SellPercent / 100 * count
		p.Own.take(slot, count)
		p.Own.Gold += gold
		p.sendBag()
		p.Out.Send("traded", map[string]any{"item": s.Item, "n": -count, "gold": gold})
	})
}

// Pay takes gold if the player has it; a negative amount gives it back.
func (z *Zone) Pay(id int64, gold int) (ok bool) {
	z.do(func() {
		if p := z.players[id]; p != nil && p.Own.Gold >= gold {
			p.Own.Gold -= gold
			p.sendBag()
			ok = true
		}
	})
	return
}

type drop struct {
	protocol.Drop
	free time.Time // when others may take it
	gone time.Time
}

func (d *drop) wire() protocol.Drop { return d.Drop }

func (d *drop) name(c *config.Content) string { return c.Items[d.Item].Name }

func (z *Zone) loot(m *monster, now time.Time) {
	var owner int64
	best := 0
	for id, dealt := range m.hurtBy {
		if dealt > best && z.players[id] != nil {
			owner, best = id, dealt
		}
	}
	if g := m.kind.Gold; g[1] > 0 {
		z.put(m.Pos, drop{Drop: protocol.Drop{Gold: g[0] + rand.IntN(g[1]-g[0]+1), Owner: owner}}, now)
	}
	for _, l := range m.kind.Loot {
		if rand.Float64() < l.Chance {
			z.put(m.Pos, drop{Drop: protocol.Drop{Item: l.Item, N: 1, Owner: owner}}, now)
		}
	}
}

func (z *Zone) put(at Vec, d drop, now time.Time) {
	for range 20 {
		if p := around(at, 1.3); z.Map.Landable(p) {
			at = p
			break
		}
	}
	c := &z.game.Combat
	z.lastDrop++
	d.ID, d.X, d.Y = z.lastDrop, at.X, at.Y
	d.free, d.gone = now.Add(time.Duration(c.LootOwner*float64(time.Second))), now.Add(time.Duration(c.LootStay*float64(time.Second)))
	z.drops[d.ID] = &d
	z.broadcast(0, "drop", d.wire())
}

func (z *Zone) sweepDrops(now time.Time) {
	for id, d := range z.drops {
		if now.After(d.gone) {
			delete(z.drops, id)
			z.broadcast(0, "drop_gone", protocol.Despawn{ID: id})
		}
	}
}

// Pickup walks to a drop and takes it.
func (z *Zone) Pickup(id, dropID int64) {
	z.act(id, func(p *Player) {
		if z.drops[dropID] != nil && p.air == 0 {
			z.cancelSlam(p)
			p.target, p.queued, p.errand = 0, "", errand{kind: "drop", id: dropID}
		}
	})
}

func (z *Zone) collect(p *Player, d *drop, now time.Time) {
	if d.Owner != 0 && d.Owner != p.Info.ID && now.Before(d.free) {
		p.notice("That belongs to someone else for now.")
		return
	}
	if d.Item != "" && !p.Own.add(&z.game.Content, d.Item, d.N) {
		p.notice("Your bag is full.")
		return
	}
	p.Own.Gold += d.Gold
	delete(z.drops, d.ID)
	z.broadcast(0, "drop_gone", protocol.Despawn{ID: d.ID})
	p.sendBag()
	p.Out.Send("got", d.wire())
}
