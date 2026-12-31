package world

import "twinrealms/server/internal/config"

// owe keeps something for a player whose bag was full.
func (b *Belongings) owe(item string, n int) {
	if b.Owed == nil {
		b.Owed = map[string]int{}
	}
	b.Owed[item] += n
}

// collectOwed moves what was kept into the bag as far as there is room.
func (b *Belongings) collectOwed(c *config.Content) (changed bool) {
	for item, n := range b.Owed {
		if _, known := c.Items[item]; !known || b.add(c, item, n) {
			delete(b.Owed, item)
			changed = true
		}
	}
	return
}

// spend removes n pieces from the bag, all or nothing.
func (b *Belongings) spend(item string, n int) bool {
	have := 0
	for _, s := range b.Bag {
		if s.Item == item {
			have += s.N
		}
	}
	if have < n {
		return false
	}
	for i, s := range b.Bag {
		if s.Item == item && n > 0 {
			k := min(n, s.N)
			b.take(i, k)
			n -= k
		}
	}
	return true
}

// Temper strengthens whatever weapon a player carries, for good. Only a smith can do it.
func (z *Zone) Temper(id, smith int64) {
	z.act(id, func(p *Player) {
		f := &z.game.Content.Forge
		n := z.trader(p, smith)
		if n == nil || !n.def.Forge {
			return
		}
		if p.Own.Forge >= len(f.Steps) {
			p.notice("Your weapon cannot be tempered any further.")
			return
		}
		step := f.Steps[p.Own.Forge]
		if p.Own.Gold < step.Gold {
			p.notice("You do not have enough gold.")
			return
		}
		if !p.Own.spend(f.Item, step.N) {
			p.notice("You need more " + z.game.Content.Items[f.Item].Name + ". The Co-Solo Trial by the portal pays with it.")
			return
		}
		p.Own.Gold -= step.Gold
		p.Own.Forge++
		p.sendBag()
		z.refit(p)
		p.Out.Send("tempered", map[string]int{"level": p.Own.Forge})
	})
}
