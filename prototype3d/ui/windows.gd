class_name Windows
extends Control
## Every window of the game: character, bag, skills, quests, guild, shop, talk, map and system.

const GEAR := [["helmet", "Head"], ["necklace", "Neck"], ["weapon", "Weapon"], ["armor", "Body"], ["ring", "Ring"], ["boots", "Feet"]]
const START := {"character": Vector2(24, 190), "inventory": Vector2(1390, 270), "skills": Vector2(700, 230), "quest": Vector2(620, 200), "guild": Vector2(680, 220), "party": Vector2(680, 420), "system": Vector2(760, 300), "shop": Vector2(330, 190), "talk": Vector2(640, 260), "keys": Vector2(560, 60), "map": Vector2(320, 90)}

var hud: Hud
var session: Session
var shop_id := 0  ## merchant being visited

var _win := {}
var _goods: Array = []
var _tempers := false  ## the merchant is a smith
var _talker := {}
var _bag: Array[Slot] = []
var _gold: Label
var _invite := {}
var _map: MapView
var _map_note: Label
var _guild_name: LineEdit
var _party_invite := {}
var _party_name: LineEdit


func setup(h: Hud) -> void:
	hud = h
	session = h.session
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(PRESET_FULL_RECT)
	for w: Array in [["character", "Character", 400], ["inventory", "Inventory", 0], ["skills", "Skills", 560], ["quest", "Quests", 640], ["guild", "Guild", 560], ["party", "Party", 460], ["system", "System", 400], ["shop", "Shop", 500], ["talk", "", 480], ["keys", "Keys", 800], ["map", hud.world.map.name, 0]]:
		var win := Win.make(w[1], w[2])
		_win[w[0]] = win
		win.position = START[w[0]]
		add_child(win)
	_build_bag()
	_build_map()
	session.changed.connect(_on_changed)


func has(name: String) -> bool:
	return _win.has(name)


func any_open() -> bool:
	return _win.values().any(func(w: Win) -> bool: return w.visible)


func toggle(name: String) -> void:
	if _win[name].visible:
		_win[name].shut()
		return
	show_window(name)


func show_window(name: String) -> void:
	_fill(name)
	_win[name].open()
	if name == "guild":
		Net.send("guild", {"action": "info"})
	elif name == "party":
		Net.send("party", {"action": "info"})


func is_open(name: String) -> bool:
	return _win[name].visible


func close_top() -> bool:
	for i in range(get_child_count() - 1, -1, -1):
		if get_child(i) is Win and get_child(i).visible:
			get_child(i).shut()
			return true
	return false


func trading() -> bool:
	return _win.shop.visible


func _fill(name: String) -> void:
	match name:
		"character": _character()
		"inventory": _show_bag()
		"skills": _skills()
		"quest": _quests()
		"guild": _guild()
		"party": _party()
		"system": _system()
		"keys": _keys()
		"shop": _shop()
		"talk": _talk()


func _on_changed(what: String) -> void:
	for pair: Array in [["stats", "character"], ["bag", "character"], ["bag", "inventory"], ["stats", "skills"], ["quests", "quest"], ["quests", "talk"], ["guild_info", "guild"], ["party", "party"]]:
		if pair[0] == what and _win[pair[1]].visible:
			_fill(pair[1])
	if what == "bag" and _tempers and _win.shop.visible:
		_fill("shop")


func _process(_delta: float) -> void:
	# walking away ends a visit
	if _win.shop.visible or _win.talk.visible:
		var a: Actor = hud.world.actors.get(shop_id if _win.shop.visible else int(_talker.get("id", 0)))
		if a == null or (hud.world.me() and a.tile.distance_to(hud.world.me().tile) > 6.5):
			_win.shop.shut()
			_win.talk.shut()
	if _map and _win.map.visible:
		var t := _map.to_tile(_map.get_local_mouse_position())
		var inside := t.x >= 0 and t.y >= 0 and t.x < float(hud.world.map.width) and t.y < float(hud.world.map.height)
		_map_note.text = "Click to walk there" + ("   (%d, %d)" % [int(t.x), int(t.y)] if inside else "") + "          Gold: quest     Blue: shop     Red: beasts"


func _line(parent: Control, left: String, right: String, tone := Color.WHITE) -> void:
	var row := HBoxContainer.new()
	var l := UiSkin.label(left, 10.5)
	l.size_flags_horizontal = SIZE_EXPAND_FILL
	row.add_child(l)
	row.add_child(UiSkin.label(right, 10.5, tone))
	parent.add_child(row)


# ---------------------------------------------------------------- character
func _character() -> void:
	var w: Win = _win.character
	w.clear()
	var s := session.stats
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	w.body.add_child(row)
	var sides := [VBoxContainer.new(), VBoxContainer.new()]
	var stage := Panel.new()
	stage.add_theme_stylebox_override("panel", UiSkin.nine("glass", 8))
	stage.custom_minimum_size = Vector2(208, 228)
	stage.clip_contents = true
	stage.add_child(hud.world.doll(Vector2i(208, 228)))
	row.add_child(sides[0])
	row.add_child(stage)
	row.add_child(sides[1])
	for i in GEAR.size():
		var slot := Slot.make(hud, "gear", i, 66)
		slot.gear = GEAR[i][0]
		slot.hint = GEAR[i][1]
		var worn: String = session.bag.gear.get(slot.gear, "")
		if worn != "":
			slot.show_item(worn)
		sides[i / 3].add_theme_constant_override("separation", 14)
		sides[i / 3].add_child(slot)
	if not Net.match_on:
		w.body.add_child(UiSkin.label("Hero", 11.5, UiSkin.GOLD))
		var men := HFlowContainer.new()
		men.name = "Heroes"
		w.body.add_child(men)
		for who: String in Hero.there():
			var b := UiSkin.button(Hero.WHO[who].name, func() -> void: pass)
			b.name = who
			b.action_mode = BaseButton.ACTION_MODE_BUTTON_PRESS
			b.custom_minimum_size = Vector2(0, 32)
			b.add_theme_font_size_override("font_size", 13)
			b.modulate.a = 1.0 if Hero.who == who else 0.4
			b.pressed.connect(func() -> void:
				if hud.world.scene.change_hero(who):
					Net.bag_changed())
			men.add_child(b)
	w.body.add_child(UiSkin.label("Clothes", 11.5, UiSkin.GOLD))
	var rack := HFlowContainer.new()                 # a click takes a piece off, another puts it back
	rack.name = "Rack"
	w.body.add_child(rack)
	for k: String in Hero.WEAR:
		var b := UiSkin.button(Hero.WEAR[k][0], func() -> void: pass)
		b.name = k
		b.action_mode = BaseButton.ACTION_MODE_BUTTON_PRESS      # the window may redraw before the finger leaves the mouse
		b.custom_minimum_size = Vector2(0, 32)
		b.add_theme_font_size_override("font_size", 13)
		b.modulate.a = 1.0 if Hero.shows(k) else 0.4
		b.disabled = Hero.who != "monkey" or Hero.level(Hero.WEAR[k][1]) < int(Hero.WEAR[k][2])      # he has to have it first
		b.pressed.connect(func() -> void:
			Hero.dress(k, Hero.off.has(k))
			b.modulate.a = 1.0 if Hero.shows(k) else 0.4)
		rack.add_child(b)
	if Prize.has():
		var b := UiSkin.button(Prize.NAME, func() -> void: pass)
		b.name = "Won"
		b.action_mode = BaseButton.ACTION_MODE_BUTTON_PRESS
		b.custom_minimum_size = Vector2(0, 32)
		b.add_theme_font_size_override("font_size", 13)
		b.modulate.a = 1.0 if Prize.worn() else 0.4
		b.pressed.connect(func() -> void:
			Prize.wear(not Prize.worn())
			b.modulate.a = 1.0 if Prize.worn() else 0.4)
		rack.add_child(b)
	w.body.add_child(UiSkin.label("Attributes   %d free points" % int(s.points), 11.5, UiSkin.GOLD))
	for k: String in ["strength", "agility", "vitality", "spirit"]:
		var line := HBoxContainer.new()
		var l := UiSkin.label(k.capitalize(), 10.5)
		l.size_flags_horizontal = SIZE_EXPAND_FILL
		line.add_child(l)
		line.add_child(UiSkin.label(str(int(s.attributes[k])) + "  ", 10.5, Color.WHITE))
		var add := UiSkin.icon("plus", "Add a point", func() -> void: Net.send("spend", {"attribute": k}), 28)
		add.disabled = int(s.points) <= 0
		add.modulate.a = 0.35 if add.disabled else 1.0
		line.add_child(add)
		w.body.add_child(line)
	_line(w.body, "Attack", str(int(s.attack)), Color("ffb070"))
	_line(w.body, "Defense", str(int(s.defense)), Color("9fd0ff"))
	_line(w.body, "Critical", "%d%%" % roundi(s.crit * 100), Color("ffe07a"))
	_line(w.body, "Speed", "%.1f" % float(s.speed), Color("b8f0c0"))


# ---------------------------------------------------------------- bag
func _build_bag() -> void:
	var w: Win = _win.inventory
	var grid := GridContainer.new()
	grid.columns = 6
	grid.add_theme_constant_override("h_separation", 5)
	grid.add_theme_constant_override("v_separation", 5)
	w.body.add_child(grid)
	for i in session.bag.slots.size():
		var s := Slot.make(hud, "bag", i, 66)
		grid.add_child(s)
		_bag.append(s)
	var row := HBoxContainer.new()
	row.add_child(UiSkin.picture(load("res://assets/ui/items/gold.png"), Vector2(34, 34)))
	_gold = UiSkin.label("", 12, UiSkin.GOLD)
	row.add_child(_gold)
	w.body.add_child(row)


func _show_bag() -> void:
	for i in _bag.size():
		var s: Dictionary = session.bag.slots[i]
		_bag[i].show_item(s.get("item", ""), int(s.get("n", 0)))
	_gold.text = "%d Gold" % int(session.bag.gold)


# ---------------------------------------------------------------- skills
func _skills() -> void:
	var w: Win = _win.skills
	w.clear()
	w.body.add_child(UiSkin.label("Drag a skill onto the bar. Its key is the one on that square; change keys under System, Keys.", 9.5, Color("cbb98f")))
	for k in session.skills():
		var s := session.skill(k)
		var known := int(session.stats.level) >= int(s.level)
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 14)
		var slot := Slot.make(hud, "skill", 0, 62)
		slot.show_skill(k)
		row.add_child(slot)
		var text := VBoxContainer.new()
		text.add_theme_constant_override("separation", 0)
		text.size_flags_horizontal = SIZE_EXPAND_FILL
		text.add_child(UiSkin.label(s.name + ("" if known else "   (level %d)" % int(s.level)), 11, UiSkin.GOLD if known else Color("9a8c7c")))
		text.add_child(UiSkin.wrapped(s.text, 9, 380, UiSkin.PALE if known else Color("9a8c7c")))
		row.add_child(text)
		row.add_child(UiSkin.label("%d MP" % int(s.mp), 10, Color("8fc0ff")))
		w.body.add_child(row)


# ---------------------------------------------------------------- quests
func _quests() -> void:
	var w: Win = _win.quest
	w.clear()
	for q: Dictionary in session.catalog.quests:
		var state := session.quest_state(q)
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 12)
		var text := VBoxContainer.new()
		text.add_theme_constant_override("separation", 0)
		text.size_flags_horizontal = SIZE_EXPAND_FILL
		var dim := state in ["locked", "done"]
		text.add_child(UiSkin.label("%s   Lv.%d" % [q.name, int(q.level)], 11, Color("9a8c7c") if dim else UiSkin.GOLD))
		if state in ["active", "ready"]:
			text.add_child(UiSkin.wrapped(q.text, 9, 430))
		row.add_child(text)
		var n := int(session.quests.active.get(q.id, 0))
		var note: String = {"done": "Finished", "locked": "Later", "open": "Ask Elder Shen", "active": "%d / %d" % [n, int(q.count)], "ready": "Return to Elder Shen"}[state]
		row.add_child(UiSkin.label(note, 10, Color("8fe08a") if state in ["ready", "done"] else Color.WHITE))
		w.body.add_child(row)


# ---------------------------------------------------------------- talk
func dialog(data: Dictionary) -> void:
	_talker = data
	var a: Actor = hud.world.actors.get(int(data.id))
	if a == null:
		return
	a.face(hud.world.me().tile)
	Sound.play("whisper", 0.0, -6.0)
	if data.get("shop"):
		shop_id = int(data.id)
		_goods = data.shop
		_tempers = data.get("forge", false)
		_win.talk.shut()
		show_window("shop")
		show_window("inventory")
		return
	_win.shop.shut()
	show_window("talk")


func _talk() -> void:
	var w: Win = _win.talk
	w.clear()
	var a: Actor = hud.world.actors.get(int(_talker.get("id", 0)))
	if a == null:
		return
	w.retitle("")
	var text := Says.speak(w, a, [] if a.info.npc.role == "quest" and session.catalog.quests.any(func(q: Dictionary) -> bool: return session.quest_state(q) not in ["done", "locked"]) else _talker.get("lines", []))
	if a.info.npc.role == "quest":
		for q: Dictionary in session.catalog.quests:
			var state := session.quest_state(q)
			if state in ["done", "locked"]:
				continue
			text.add_child(UiSkin.label(q.name, 11.5, UiSkin.GOLD))
			text.add_child(Says.spoken(q.done if state == "ready" else q.text, 340, 11))
			var prize := HBoxContainer.new()
			prize.add_child(UiSkin.label("Reward:  %d EXP   %d Gold" % [int(q.xp), int(q.gold)], 10, Color("cbe0a0")))
			for i: String in q.items if q.items else []:
				var s := Slot.make(hud, "show", 0, 52)
				s.show_item(i)
				prize.add_child(s)
			text.add_child(prize)
			var foe := String(q.monster).replace("_", " ").capitalize()
			match state:
				"open": text.add_child(UiSkin.button("Accept", func() -> void: Net.send("quest_accept", {"id": q.id})))
				"ready": text.add_child(UiSkin.button("Finish", func() -> void: Net.send("quest_finish", {"id": q.id})))
				"active": text.add_child(UiSkin.label("%s: %d / %d" % [foe, int(session.quests.active[q.id]), int(q.count)], 11, Color("ffb070")))
			return
	text.add_child(UiSkin.button("Farewell", w.shut))


# ---------------------------------------------------------------- shop
func _shop() -> void:
	var w: Win = _win.shop
	w.clear()
	var keeper: Actor = hud.world.actors.get(shop_id)
	if keeper:
		w.retitle("")
		Says.greet(w, keeper, not w.visible)
	if _tempers:
		_temper(w)
	var scroll := ScrollContainer.new()
	var fit := _goods.filter(func(n: String) -> bool: return not session.item(n).get("classes") or session.kind in session.item(n).classes)
	scroll.custom_minimum_size = Vector2(520, minf(560, fit.size() * 71))
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	w.body.add_child(scroll)
	var list := VBoxContainer.new()
	list.size_flags_horizontal = SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 6)
	scroll.add_child(list)
	for name: String in fit:
		var i := session.item(name)
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 12)
		var s := Slot.make(hud, "shop", 0, 64)
		s.show_item(name)
		row.add_child(s)
		var text := VBoxContainer.new()
		text.size_flags_horizontal = SIZE_EXPAND_FILL
		text.add_theme_constant_override("separation", 0)
		text.add_child(UiSkin.label(i.name, 11, UiSkin.GOLD))
		text.add_child(UiSkin.label("%d Gold" % int(i.price) + ("   Level %d" % int(i.level) if int(i.level) > 1 else ""), 9.5, Color("ff8a70") if int(i.level) > int(session.stats.level) else UiSkin.PALE))
		row.add_child(text)
		for n: int in [1, 10] if i.slot in ["potion", "food"] else [1]:
			var b := UiSkin.button("Buy" if n == 1 else "x10", func() -> void: buy(name, n))
			b.focus_mode = FOCUS_NONE
			row.add_child(b)
		list.add_child(row)
	w.body.add_child(UiSkin.label("Right-click something in your bag to sell it.", 9.5, Color("cbb98f")))


## The smith's offer to strengthen the weapon.
func _temper(w: Win) -> void:
	var f: Dictionary = session.catalog.forge
	var done := int(session.bag.get("forge", 0))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	var s := Slot.make(hud, "show", 0, 64)
	s.show_item(f.item, session.amount(f.item))
	row.add_child(s)
	var text := VBoxContainer.new()
	text.size_flags_horizontal = SIZE_EXPAND_FILL
	text.add_theme_constant_override("separation", 0)
	row.add_child(text)
	w.body.add_child(row)
	if done >= f.steps.size():
		text.add_child(UiSkin.label("Weapon tempered +%d" % done, 11, UiSkin.GOLD))
		text.add_child(UiSkin.label("It cannot get any better.", 9.5))
		return
	var step: Dictionary = f.steps[done]
	var able: bool = session.amount(f.item) >= int(step.n) and int(session.bag.gold) >= int(step.gold)
	text.add_child(UiSkin.label("Temper weapon to +%d   (+%d%% attack)" % [done + 1, roundi(f.attack * 100 * (done + 1))], 11, UiSkin.GOLD))
	text.add_child(UiSkin.label("%d / %d %s   %d Gold" % [session.amount(f.item), int(step.n), session.item(f.item).name, int(step.gold)], 9.5, UiSkin.PALE if able else Color("ff8a70")))
	var b := UiSkin.button("Temper", func() -> void: Net.send("temper", {"npc": shop_id}))
	b.focus_mode = FOCUS_NONE
	b.disabled = not able
	row.add_child(b)


func buy(item: String, n: int) -> void:
	Net.send("buy", {"npc": shop_id, "item": item, "n": n})


func sell(slot: int, n: int) -> void:
	Net.send("sell", {"npc": shop_id, "slot": slot, "n": n})


# ---------------------------------------------------------------- guild
func invited(data: Dictionary) -> void:
	_invite = data
	Sound.play("quest")
	hud.say("system", "%s invites you to join %s. Open the guild window (G) to answer." % [data.from, data.guild])
	show_window("guild")


## The party window: an invitation, the members, and what the leader may do.
func party_invited(data: Dictionary) -> void:
	_party_invite = data
	Sound.play("quest")
	hud.say("system", "%s invites you to join the party. Open the party window (P) to answer." % data.from)
	show_window("party")


func _party() -> void:
	var w: Win = _win.party
	# a name being typed must survive the list changing under it
	var typed := ""
	if _party_name != null and is_instance_valid(_party_name):
		typed = _party_name.text
	w.clear()
	var p := session.party
	var act := func(action: String, name := "") -> void: Net.send("party", {"action": action, "name": name})
	var most := int(p.get("max", 5))
	if String(p.get("id", "")) == "":
		if not _party_invite.is_empty():
			w.body.add_child(UiSkin.wrapped("%s invites you to join the party." % _party_invite.from, 11.5, 420, UiSkin.GOLD))
			var row := HBoxContainer.new()
			for a in ["accept", "decline"]:
				var b := UiSkin.button(a.capitalize(), func() -> void:
					_party_invite = {}
					act.call(a)
					_party.call_deferred())
				b.size_flags_horizontal = SIZE_EXPAND_FILL
				row.add_child(b)
			w.body.add_child(row)
		w.body.add_child(UiSkin.wrapped("A party takes up to %d players, and its leader starts the trial for all of them." % most, 10.5, 420))
		w.body.add_child(UiSkin.button("Create party", func() -> void: act.call("create")))
		return
	w.body.add_child(UiSkin.label("Party   %d / %d" % [p.members.size(), most], 13, UiSkin.GOLD))
	var list := VBoxContainer.new()
	w.body.add_child(list)
	for m: Dictionary in p.members:
		var row := HBoxContainer.new()
		var lead := bool(m.get("leader", false))
		var l := UiSkin.label("%s   Lv.%d%s" % [String(m.get("name", "")), int(m.get("level", 1)), "   Leader" if lead else ""], 10.5, UiSkin.GOLD if lead else UiSkin.PALE)
		l.size_flags_horizontal = SIZE_EXPAND_FILL
		row.add_child(l)
		if p.get("leader", false) and not lead:
			row.add_child(UiSkin.button("Lead", func() -> void: act.call("promote", m.name)))
			row.add_child(UiSkin.icon("close", "Remove from the party", func() -> void: act.call("kick", m.name), 28))
		list.add_child(row)
	if p.get("leader", false):
		var row := HBoxContainer.new()
		_party_name = LineEdit.new()
		_party_name.placeholder_text = "Player name"
		_party_name.text = typed
		_party_name.size_flags_horizontal = SIZE_EXPAND_FILL
		row.add_child(_party_name)
		row.add_child(UiSkin.button("Invite", func() -> void: act.call("invite", _party_name.text)))
		w.body.add_child(row)
	w.body.add_child(UiSkin.button("Leave party", func() -> void: act.call("leave")))


func _guild() -> void:
	var w: Win = _win.guild
	w.clear()
	var g := session.guild
	var act := func(action: String, name := "") -> void: Net.send("guild", {"action": action, "name": name})
	if g.name == "":
		if not _invite.is_empty():
			w.body.add_child(UiSkin.wrapped("%s invites you to join %s." % [_invite.from, _invite.guild], 11.5, 500, UiSkin.GOLD))
			var row := HBoxContainer.new()
			for a in ["accept", "decline"]:
				var b := UiSkin.button(a.capitalize(), func() -> void:
					_invite = {}
					act.call(a)
					_guild.call_deferred())
				b.size_flags_horizontal = SIZE_EXPAND_FILL
				row.add_child(b)
			w.body.add_child(row)
		w.body.add_child(UiSkin.wrapped("Found a guild for %d gold from level %d, or wait for an invitation." % [int(session.catalog.rules.guild_cost), int(session.catalog.rules.guild_level)], 10.5, 500))
		_guild_name = LineEdit.new()
		_guild_name.placeholder_text = "Guild name"
		_guild_name.max_length = 20
		w.body.add_child(_guild_name)
		w.body.add_child(UiSkin.button("Found guild", func() -> void: act.call("create", _guild_name.text)))
		return
	w.body.add_child(UiSkin.label("%s   %d members" % [g.name, g.members.size()], 13, UiSkin.GOLD))
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(500, 260)
	w.body.add_child(scroll)
	var list := VBoxContainer.new()
	list.size_flags_horizontal = SIZE_EXPAND_FILL
	scroll.add_child(list)
	for m: Dictionary in g.members:
		var row := HBoxContainer.new()
		var l := UiSkin.label("%s   Lv.%d %s%s" % [m.name, int(m.level), String(m["class"]).capitalize(), "   Leader" if m.leader else ""], 10.5, Color("9fe8a0") if m.online else Color("9a8c7c"))
		l.size_flags_horizontal = SIZE_EXPAND_FILL
		row.add_child(l)
		if g.leader and not m.leader:
			row.add_child(UiSkin.icon("close", "Remove", func() -> void: act.call("kick", m.name), 28))
		list.add_child(row)
	if g.leader:
		var row := HBoxContainer.new()
		_guild_name = LineEdit.new()
		_guild_name.placeholder_text = "Player name"
		_guild_name.size_flags_horizontal = SIZE_EXPAND_FILL
		row.add_child(_guild_name)
		row.add_child(UiSkin.button("Invite", func() -> void: act.call("invite", _guild_name.text)))
		w.body.add_child(row)
	w.body.add_child(UiSkin.button("Leave guild", func() -> void: act.call("leave")))


# ---------------------------------------------------------------- map
func _build_map() -> void:
	_map = MapView.new()
	_map.whole = true
	_map.setup(hud.world)
	_map.custom_minimum_size = Vector2(1220, 640)
	_map.mouse_default_cursor_shape = CURSOR_CROSS
	_map.clicked.connect(func(tile: Vector2) -> void:
		Sound.play("click", 0.0, -6.0)
		hud.world.request_move(tile))
	_win.map.body.add_child(_map)
	_map_note = UiSkin.label("", 10)
	_win.map.body.add_child(_map_note)


# ---------------------------------------------------------------- system
func _system() -> void:
	var w: Win = _win.system
	w.clear()
	for bus: String in Sound.levels:
		w.body.add_child(UiSkin.label({"Master": "Volume", "Music": "Wind, water, birds", "Effects": "Effects"}[bus], 10.5))
		var s := HSlider.new()
		s.max_value = 1.0
		s.step = 0.01
		s.value = Sound.levels[bus]
		s.custom_minimum_size.y = 26
		s.value_changed.connect(func(v: float) -> void: Sound.change(bus, v))
		if bus == "Effects":
			s.drag_ended.connect(func(_c: bool) -> void: Sound.any("clash"))
		w.body.add_child(s)
	w.body.add_child(UiSkin.button("Sound: off" if Sound.muted else "Sound: on", func() -> void:
		Sound.toggle()
		hud.show_sound()
		_system.call_deferred()))
	w.body.add_child(UiSkin.button("Keys", func() -> void:
		w.shut()
		show_window("keys")))
	w.body.add_child(UiSkin.button("Full screen or window", func() -> void:
		var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_MAXIMIZED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)))
	if Net.match_on:
		w.body.add_child(UiSkin.button("Return to the city", func() -> void:
			w.shut()
			Trip.go("city")))
	w.body.add_child(UiSkin.button("Leave the game", func() -> void: get_tree().quit()))


# ---------------------------------------------------------------- keys
var _asking := ""  ## the action whose new key is awaited


func _keys() -> void:
	var w: Win = _win.keys
	w.clear()
	w.body.add_child(UiSkin.label("Click a key, then press the one you want. Esc cancels.", 9.5, Color("cbb98f")))
	var two := HBoxContainer.new()
	two.add_theme_constant_override("separation", 30)
	w.body.add_child(two)
	for side: Array in [Keys.FIGHT, Keys.REST]:
		var col := VBoxContainer.new()
		col.add_theme_constant_override("separation", 3)
		col.size_flags_horizontal = SIZE_EXPAND_FILL
		two.add_child(col)
		for a: String in side:
			var row := HBoxContainer.new()
			row.add_theme_constant_override("separation", 8)
			var text: String = Keys.NAMES[a]
			if a.begins_with("slot_"):
				var s: Slot = hud.bar_slot(int(a.trim_prefix("slot_")) - 1)
				var pic := Slot.make(hud, "show", 0, 38)
				if s.skill:
					pic.show_skill(s.what)
					text = session.skill(s.what).name
				elif s.what != "":
					pic.show_item(s.what)
					text = session.item(s.what).name
				row.add_child(pic)
			var l := UiSkin.label(text, 9.5)
			l.size_flags_horizontal = SIZE_EXPAND_FILL
			row.add_child(l)
			var b := UiSkin.button("Press a key" if _asking == a else Keys.long(a), func() -> void:
				_asking = a
				_keys.call_deferred())
			b.custom_minimum_size = Vector2(150, 38)
			b.focus_mode = FOCUS_NONE
			b.add_theme_font_size_override("font_size", 16)
			row.add_child(b)
			col.add_child(row)
	w.body.add_child(UiSkin.button("Back to the first keys", func() -> void:
		Keys.reset()
		_asking = ""
		_keys.call_deferred()))


func _input(event: InputEvent) -> void:
	if _asking == "" or not _win.keys.visible:
		_asking = ""
		return
	var code := 0
	if event is InputEventKey and event.pressed and not event.echo:
		code = event.physical_keycode
	elif event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_MIDDLE, MOUSE_BUTTON_XBUTTON1, MOUSE_BUTTON_XBUTTON2]:
		code = -event.button_index
	if code == 0:
		return
	get_viewport().set_input_as_handled()
	if code != KEY_ESCAPE:
		var other := Keys.assign(_asking, code)
		if other != "":
			hud.say("system", "%s is now on %s." % [Keys.NAMES[other], Keys.long(other)])
	_asking = ""
	_keys()
