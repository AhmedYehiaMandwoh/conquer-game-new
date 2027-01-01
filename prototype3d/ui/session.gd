class_name Session
extends RefCounted
## What the server told us about our own character.

signal changed(what: String)

var id := 0
var kind := ""  ## class
var catalog := {}
var stats := {}
var bag := {}
var quests := {}
var guild := {"name": "", "leader": false, "members": []}
var party := {"id": "", "max": 5, "leader": false, "members": []}
var cool := {}  ## skill or "potion" -> [end, length] in ms
var buffs := {}  ## skill or item -> end in ms


func _init(data: Dictionary, own: Dictionary) -> void:
	id = int(data.self_id)
	kind = own["class"]
	catalog = data.catalog
	stats = data.stats
	bag = data.bag
	set_quests(data.quests)


func item(name: String) -> Dictionary:
	return catalog.items.get(name, {})


func skill(name: String) -> Dictionary:
	return catalog.skills.get(name, {})


## This class's skills in the order they are learned.
func skills() -> Array:
	var list: Array = catalog.skills.keys().filter(func(k: String) -> bool: return catalog.skills[k]["class"] == kind)
	var order := ["strike", "blast", "leap", "sweep", "buff", "heal"]
	list.sort_custom(func(a: String, b: String) -> bool:
		var x: Dictionary = catalog.skills[a]
		var y: Dictionary = catalog.skills[b]
		if int(x.level) != int(y.level):
			return int(x.level) < int(y.level)
		if x.kind != y.kind:
			return order.find(x.kind) < order.find(y.kind)
		return a < b)
	return list


func amount(name: String) -> int:
	var n := 0
	for s: Dictionary in bag.slots:
		if name != "" and s.get("item", "") == name:      # an empty square is {}
			n += int(s.n)
	return n


func find(name: String) -> int:
	for i in bag.slots.size():
		if bag.slots[i].get("item", "") == name:
			return i
	return -1


## The strongest potion carried that restores "heal_hp" or "heal_mp".
func potion(what: String) -> String:
	var best := ""
	for s: Dictionary in bag.slots:
		var i := item(s.get("item", ""))
		if i.has(what) and int(i.level) <= int(stats.level) and (best == "" or float(i[what]) > float(item(best)[what])):
			best = s.item
	return best


func set_quests(q: Dictionary) -> void:
	quests = {"active": q.active if q.get("active") else {}, "done": q.done if q.get("done") else []}


## "ready", "active", "open", "locked" or "done"
func quest_state(q: Dictionary) -> String:
	if q.id in quests.done:
		return "done"
	if quests.active.has(q.id):
		return "ready" if int(quests.active[q.id]) >= int(q.count) else "active"
	var i: int = catalog.quests.find(q)
	if int(stats.level) >= int(q.level) and (i == 0 or catalog.quests[i - 1].id in quests.done):
		return "open"
	return "locked"


func quest_mark() -> String:
	var mark := ""
	for q: Dictionary in catalog.quests:
		match quest_state(q):
			"ready": return "ask"
			"open": mark = "quest"
	return mark


func cooldown(name: String) -> float:
	if not cool.has(name):
		return 0.0
	return clampf(float(cool[name][0] - Time.get_ticks_msec()) / float(cool[name][1]), 0.0, 1.0)


func receive(what: String, data: Variant) -> void:
	match what:
		"stats": stats = data
		"bag": bag = data
		"quests": set_quests(data)
		"guild_info": guild = data
		"party": party = data
		"cooldown": cool[data.skill] = [Time.get_ticks_msec() + int(data.ms), maxi(1, int(data.ms))]
		"buffs":
			buffs.clear()
			for b: Dictionary in data:
				var key := String(b.get("skill", ""))
				if key == "":
					key = String(b.get("item", ""))
				buffs[key] = Time.get_ticks_msec() + int(b.ms)
	changed.emit(what)
