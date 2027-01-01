extends Node
## This trial runs alone, without the game's server. Requests the interface would send to the server are answered
## here by the server's own rules and numbers (data/game.json), for one player. Nothing of it reaches his account.

const SAVE := "user://trial.json"
const START := {"level": 12, "xp": 0, "points": 0, "gold": 8000, "gear": {"weapon": "pole_1"}, "forge": 0, "spent": {},
	"items": [["potion_hp", 5], ["potion_mp", 5], ["star_iron", 40]], "active": {}, "done": []}

var world: World
var session: Session
var hud: Hud
var game := {}
var own := {}
var hp := 0.0
var mp := 0.0
var buffs := {}  ## skill or item -> end in ms
var reach := 2.2
var _trading := 0
var match_on := false         ## in a match he has the match's things, and nothing of it is written to his save
var home := {}                ## what he owns in the city, kept aside until he is back
var keep := OS.get_cmdline_user_args().is_empty()
var file := SAVE


func enter_match() -> void:
	if match_on:
		return
	_store()
	home = own.duplicate(true)
	match_on = true
	buffs.clear()


func leave_match() -> void:
	if match_on:
		match_on = false
		buffs.clear()


func begin() -> Session:
	game = JSON.parse_string(FileAccess.get_file_as_string("res://data/game.json"))
	own = START.duplicate(true)
	var bag := []
	for i in 36:
		bag.append({})
	for i in own.items.size():
		bag[i] = {"item": own.items[i][0], "n": own.items[i][1]}
	own.bag = bag
	if match_on:
		pass                                       # everyone starts a match the same
	elif not home.is_empty():
		own = home
		home = {}
	elif keep and FileAccess.file_exists(file):
		var old: Variant = JSON.parse_string(FileAccess.get_file_as_string(file))
		if old is Dictionary and old.has("bag") and old.bag.size() == 36:
			own = old
	var s := _stats()
	hp = s.max_hp
	mp = s.max_mp
	s.hp = hp
	s.mp = mp
	session = Session.new({"self_id": 1, "catalog": game.catalog, "stats": s, "bag": _bag(), "quests": {"active": own.active, "done": own.done}}, {"class": "monkey_king"})
	return session


func _bag() -> Dictionary:
	return {"gold": own.gold, "slots": own.bag, "gear": own.gear, "forge": own.forge}


func _next(level: int) -> int:
	return int(float(game.combat.xp_base) * pow(level, float(game.combat.xp_power)))


func _stats() -> Dictionary:
	var c: Dictionary = game.combat
	var k: Dictionary = game["class"]
	var a := {}
	for n: String in k.attributes:
		a[n] = int(k.attributes[n]) + int(own.spent.get(n, 0))
	var up := float(own.level) - 1.0
	var s := {"level": own.level, "xp": own.xp, "next_xp": _next(own.level), "points": own.points, "attributes": a,
		"max_hp": int(k.hp + a.vitality * c.hp_per_vitality + up * k.level_hp), "max_mp": int(k.mp + a.spirit * c.mp_per_spirit + up * k.level_mp)}
	var attack: float = k.attack + a[k.power] * c.attack_per_power + up * c.level_attack
	var defense: float = k.defense + a.vitality * c.defense_per_vitality + a.agility * c.defense_per_agility
	var crit: float = minf(c.crit_max, a.agility * c.crit_per_agility)
	var quick := 1.0
	reach = k.range
	for g: String in own.gear.values():
		var i: Dictionary = game.catalog.items.get(g, {})
		s.max_hp += int(i.get("hp", 0))
		s.max_mp += int(i.get("mp", 0))
		attack += float(i.get("attack", 0))
		defense += float(i.get("defense", 0))
		crit += float(i.get("crit", 0))
		quick += float(i.get("speed", 0))
		reach += float(i.get("reach", 0))
	attack *= 1.0 + float(game.catalog.forge.attack) * float(own.forge)
	for b: String in buffs:
		var i: Dictionary = game.catalog.skills.get(b, game.catalog.items.get(b, {}))
		attack *= 1.0 + float(i.get("attack", 0))
		defense *= 1.0 + float(i.get("defense", 0))
		crit += float(i.get("crit", 0))
		quick += float(i.get("speed", 0))
		reach += float(i.get("reach", 0))
	s.merge({"attack": int(attack), "defense": int(defense), "crit": crit, "speed": float(k.move_speed) * quick})
	return s


func refit() -> void:
	var s := _stats()
	hp = minf(hp, s.max_hp)
	mp = minf(mp, s.max_mp)
	s.hp = int(hp)
	s.mp = int(mp)
	var me := world.me().info
	me.hp = s.hp
	me.max_hp = s.max_hp
	me.level = s.level
	session.receive("stats", s)
	_store()


func _store() -> void:
	if keep and not match_on and not own.is_empty():
		var f := FileAccess.open(file, FileAccess.WRITE)
		f.store_string(JSON.stringify(own))


func bag_changed() -> void:
	session.receive("bag", _bag())
	refit()


func say(text: String) -> void:
	hud.say("system", text)


func add(item: String, n: int) -> bool:
	var most := maxi(1, int(game.catalog.items[item].get("stack", 1)))
	var bag: Array = own.bag.duplicate(true)
	for fresh in [false, true]:
		for i in bag.size():
			var have := int(bag[i].get("n", 0))
			if n > 0 and ((not fresh and have > 0 and bag[i].item == item) or (fresh and have == 0)):
				var k := mini(n, most - have)
				if k > 0:
					bag[i] = {"item": item, "n": have + k}
					n -= k
	if n > 0:
		return false
	own.bag = bag
	return true


func take(at: int, n: int) -> void:
	own.bag[at].n = int(own.bag[at].n) - n
	if int(own.bag[at].n) <= 0:
		own.bag[at] = {}


func _trader(id: int) -> Dictionary:
	var a: Actor = world.actors.get(id)
	if a == null or a.info.npc.role != "shop" or a.tile.distance_to(world.me().tile) > 6.5:
		say("The merchant is too far away.")
		return {}
	return a.info.npc


func send(kind: String, d: Variant = {}) -> void:
	var items: Dictionary = game.catalog.items
	match kind:
		"chat": hud.say(d.channel, d.text, world.me().info.name)
		"talk":
			var a: Actor = world.actors.get(int(d.id))
			if a and a.tile.distance_to(world.me().tile) <= 6.0:
				hud.windows.dialog({"id": d.id, "shop": a.info.npc.get("shop"), "forge": a.info.npc.get("forge", false), "lines": a.info.npc.get("lines", [])})
			elif a:
				say("Go closer to %s." % a.info.name)
		"swap":
			var b: Array = own.bag
			var from := int(d.from)
			var to := int(d.to)
			var x: Dictionary = b[from]
			if from == to or x.is_empty():
				return
			var most := int(items[x.item].get("stack", 1))
			if b[to].get("item", "") == x.item and most > 1:
				var k := mini(int(x.n), most - int(b[to].n))
				b[to].n = int(b[to].n) + k
				take(from, k)
			else:
				b[from] = b[to]
				b[to] = x
			bag_changed()
		"use": _use(int(d.slot))
		"unequip":
			if own.gear.has(d.gear):
				if add(own.gear[d.gear], 1):
					own.gear.erase(d.gear)
					bag_changed()
				else:
					say("Your bag is full.")
		"discard":
			own.bag[int(d.slot)] = {}
			bag_changed()
		"buy":
			var n := _trader(int(d.npc))
			if n.is_empty() or d.item not in n.shop:
				return
			var cost := int(items[d.item].price) * int(d.n)
			if int(own.gold) < cost:
				say("You do not have enough gold.")
				Sound.play("error", 0.0, -8.0)
			elif not add(d.item, int(d.n)):
				say("Your bag is full.")
			else:
				own.gold = int(own.gold) - cost
				Sound.any("coin")
				say("Bought %s%s for %d gold." % [items[d.item].name, " x%d" % int(d.n) if int(d.n) > 1 else "", cost])
				bag_changed()
		"sell":
			var x: Dictionary = own.bag[int(d.slot)]
			if x.is_empty() or _trader(int(d.npc)).is_empty():
				return
			var n := mini(int(d.n), int(x.n))
			var gold := int(items[x.item].price) * int(game.combat.sell_percent) / 100 * n
			say("Sold %s for %d gold." % [items[x.item].name, gold])
			take(int(d.slot), n)
			own.gold = int(own.gold) + gold
			Sound.any("coin")
			bag_changed()
		"temper": _temper(int(d.npc))
		"spend":
			if int(own.points) > 0:
				own.points = int(own.points) - 1
				own.spent[d.attribute] = int(own.spent.get(d.attribute, 0)) + 1
				refit()
		"cast": _cast(d.skill)
		"quest_accept":
			own.active[d.id] = 0
			_quests()
		"quest_finish":
			for q: Dictionary in game.catalog.quests:
				if q.id == d.id and int(own.active.get(q.id, 0)) >= int(q.count):
					own.active.erase(q.id)
					own.done.append(q.id)
					own.gold = int(own.gold) + int(q.gold)
					for i: String in q.items:
						add(i, 1)
					_quests()
					bag_changed()
		"guild", "party":
			if d.action != "info":
				say("Guilds and parties need the game's server. This trial is played alone.")


func _quests() -> void:
	session.receive("quests", {"active": own.active, "done": own.done})
	_store()


func _use(at: int) -> void:
	var x: Dictionary = own.bag[at]
	if x.is_empty():
		return
	var name: String = x.item
	var i: Dictionary = game.catalog.items[name]
	if i.slot == "material":
		say("A smith can temper your weapon with this.")
		return
	if i.get("classes") and "monkey_king" not in i.classes:
		say("Your class cannot use %s." % i.name)
		return
	if int(own.level) < int(i.level):
		say("%s needs a higher level." % i.name)
		return
	if i.slot == "potion":
		if session.cooldown("potion") > 0.0:
			return
		var s := session.stats
		if (not i.has("heal_hp") or hp >= s.max_hp) and (not i.has("heal_mp") or mp >= s.max_mp):
			say("You do not need that now.")
			return
		hp = minf(s.max_hp, hp + float(i.get("heal_hp", 0)))
		mp = minf(s.max_mp, mp + float(i.get("heal_mp", 0)))
		take(at, 1)
		session.receive("cooldown", {"skill": "potion", "ms": float(game.combat.potion_cooldown_s) * 1000.0})
	elif i.has("duration_s"):
		for b: String in buffs.keys():
			if game.catalog.items.has(b) and game.catalog.items[b].slot == i.slot:
				buffs.erase(b)
		take(at, 1)
		_buff(name, float(i.duration_s))
	else:
		own.bag[at] = {"item": own.gear[i.slot], "n": 1} if own.gear.has(i.slot) else {}
		own.gear[i.slot] = name
	bag_changed()


func _buff(name: String, secs: float) -> void:
	buffs[name] = Time.get_ticks_msec() + int(secs * 1000.0)
	_show_buffs()


func _show_buffs() -> void:
	var list := []
	for b: String in buffs:
		list.append({"skill" if game.catalog.skills.has(b) else "item": b, "ms": buffs[b] - Time.get_ticks_msec()})
	session.receive("buffs", list)


func _temper(smith: int) -> void:
	var f: Dictionary = game.catalog.forge
	var n := _trader(smith)
	if n.is_empty() or not n.get("forge", false):
		return
	if int(own.forge) >= f.steps.size():
		say("Your weapon cannot be tempered any further.")
		return
	var step: Dictionary = f.steps[int(own.forge)]
	if int(own.gold) < int(step.gold):
		say("You do not have enough gold.")
		return
	if session.amount(f.item) < int(step.n):
		say("You need more %s." % game.catalog.items[f.item].name)
		return
	var need := int(step.n)
	while need > 0:
		var at := session.find(f.item)
		var k := mini(need, int(own.bag[at].n))
		take(at, k)
		need -= k
	own.gold = int(own.gold) - int(step.gold)
	own.forge = int(own.forge) + 1
	Sound.any("clash")
	say("Your weapon is tempered to +%d." % int(own.forge))
	bag_changed()


func _cast(name: String) -> void:
	var s: Dictionary = game.catalog.skills[name]
	if int(own.level) < int(s.level) or session.cooldown(name) > 0.0 or world.scene.busy():
		return
	if mp < float(s.mp):
		say("You do not have enough mana.")
		Sound.play("error", 0.0, -8.0)
		return
	mp -= float(s.mp)
	session.receive("cooldown", {"skill": name, "ms": float(s.cooldown_s) * 1000.0})
	if s.kind == "buff":
		_buff(name, float(s.duration_s))
	refit()
	world.scene.perform(name, s)


## What his blow does to a dummy, by the server's formula.
func blow(a: Actor, power: float) -> Array:
	var s := session.stats
	var c: Dictionary = game.combat
	var d := power * float(s.attack) * float(s.attack) / (float(s.attack) + float(game.dummy.defense)) * (1.0 + float(c.spread) * randf_range(-1.0, 1.0))
	var crit: bool = randf() < float(s.crit)
	if crit:
		d *= float(c.crit_multiplier)
	var n := maxi(1, roundi(d))
	a.info.hp = maxi(0, int(a.info.hp) - n)
	if not a.is_alive():
		world.defeated.emit(a)
		for q: Dictionary in game.catalog.quests:
			if own.active.has(q.id) and q.monster == "training_dummy":
				own.active[q.id] = mini(int(q.count), int(own.active[q.id]) + 1)
				_quests()
	return [n, crit]


var _tick := 0.0


func _process(dt: float) -> void:
	if session == null or hud == null:
		return
	_tick += dt
	if _tick < 0.5:
		return
	_tick = 0.0
	var ended := false
	for b: String in buffs.keys():
		if Time.get_ticks_msec() > int(buffs[b]):
			buffs.erase(b)
			ended = true
	if ended:
		_show_buffs()
	var s := session.stats
	if ended or hp < float(s.max_hp) or mp < float(s.max_mp):
		hp = minf(s.max_hp, hp + float(s.max_hp) * 0.02)
		mp = minf(s.max_mp, mp + float(s.max_mp) * 0.02)
		refit()
