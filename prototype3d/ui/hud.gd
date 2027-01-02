class_name Hud
extends Control
## In-game overlay. It only shows values that came from the server.

signal leave_requested

const STATS := {"attack": "Attack", "defense": "Defense", "hp": "Health", "mp": "Mana"}
const MENU := [["character", "Character (C)"], ["skills", "Skills (K)"], ["inventory", "Inventory (I)"], ["quest", "Quest (Q)"], ["guild", "Guild (G)"], ["party", "Party (P)"], ["system", "System (Esc)"]]
const MENU_W := 72.0  ## one menu button, and the step between two of them
const MENU_EDGE := 10.0  ## clear of the window's right edge, so the last one is not clipped

var world: World
var session: Session
var windows: Windows
var bar_locked := false

var _title := UiSkin.label("", 12.5, UiSkin.GOLD)
var _hp: TextureProgressBar
var _mp: TextureProgressBar
var _thin: TextureProgressBar
var _level := UiSkin.label("", 9)
var _points := UiSkin.label("", 9)
var _buffs := HBoxContainer.new()
var _party: Control
var _party_title := UiSkin.label("", 9, UiSkin.GOLD)
var _party_rows := VBoxContainer.new()
var _target: Control
var _target_name := UiSkin.label("", 11)
var _target_hp: TextureProgressBar
var _target_face: TextureRect
var _target_model := ""
var _where := UiSkin.label("", 9.5)
var _mini: MapView
var _sound: Button
var _bar: Array[Slot] = []
var _potions: Array[Slot] = []
var _lock: Button
var _menu_text := {}  ## window -> its caption, which names the key
var menu: Array[Button] = []  ## the bottom-right row, for the tour that checks it fits
var _xp: Control
var _chat_log := RichTextLabel.new()
var _chat_in := LineEdit.new()
var _tabs := {}
var _channel := "world"
var _lines: Array[Dictionary] = []
var _grave: Control
var _breath: Control
var _last_quests := {}


func setup(w: World, s: Session) -> void:
	world = w
	session = s
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build_portrait()
	_build_party()
	_build_target()
	_build_minimap()
	_build_bar()
	_build_menu()
	_build_chat()
	_build_xp()
	windows = Windows.new()
	windows.setup(self)
	add_child(windows)
	session.changed.connect(_on_changed)
	world.defeated.connect(func(a: Actor) -> void: say("system", "Defeated %s!" % a.info.name))
	_last_quests = session.quests.active.duplicate()
	for what in ["stats", "bag"]:
		_on_changed(what)
	Keys.changed.connect(show_keys)
	show_keys()
	say("system", "Welcome to %s, %s." % [w.map.name, w.me().info.name])


## Every caption on the screen that names a key.
func show_keys() -> void:
	for i in _bar.size():
		_bar[i].caption = Keys.short("slot_%d" % (i + 1))
		_bar[i].queue_redraw()
	for i in _potions.size():
		_potions[i].caption = Keys.short("potion_%d" % (i + 1))
		_potions[i].queue_redraw()
	for k: String in _menu_text:
		var t := "%s (%s)" % [k.capitalize(), Keys.short(k) if k != "system" else "Esc"]
		_menu_text[k][0].text = t
		_menu_text[k][1].tooltip_text = t


func bar_slot(i: int) -> Slot:
	return _bar[i]


func typing() -> bool:
	return _chat_in.has_focus() or get_viewport().gui_get_focus_owner() is LineEdit


func _pin(c: Control, preset: LayoutPreset, x: float, y: float, w: float, h: float) -> void:
	c.set_anchors_preset(preset)
	c.offset_left = x
	c.offset_top = y
	c.offset_right = x + w
	c.offset_bottom = y + h
	add_child(c)


func _put(parent: Control, c: Control, x: float, y: float, w := 0.0, h := 0.0) -> void:
	c.position = Vector2(x, y)
	if w > 0.0:
		c.size = Vector2(w, h)
	parent.add_child(c)


func _plate(style: StyleBox) -> Panel:
	var p := Panel.new()
	p.add_theme_stylebox_override("panel", style)
	return p


# ---------------------------------------------------------------- top left
var _face: TextureRect


func show_wear() -> void:
	_face.texture = load("res://assets/ui/face_%s.png" % Hero.picture())


## A long name keeps its first five letters here.
static func brief(n: String) -> String:
	return n.strip_edges().left(5).strip_edges()


func _build_portrait() -> void:
	var name_plate := _plate(UiSkin.nine("plate", 16))
	_pin(name_plate, PRESET_TOP_LEFT, 84, 14, 270, 58)
	var plate := _plate(UiSkin.nine("plate", 16))
	_pin(plate, PRESET_TOP_LEFT, 84, 50, 322, 86)
	_put(name_plate, _title, 60, 5)
	_title.resized.connect(func() -> void: name_plate.size.x = maxf(270.0, _title.size.x + 76.0))
	_hp = UiSkin.bar("red")
	_put(plate, _hp, 48, 8, 268, 26)
	_mp = UiSkin.bar("blue")
	_put(plate, _mp, 48, 37, 268, 26)
	_thin = UiSkin.bar("gold")
	_put(plate, _thin, 48, 66, 268, 11)
	_face = Sprites.portrait(Hero.picture(), 110)
	add_to_group("hero")                                   # it changes with him
	_pin(_face, PRESET_TOP_LEFT, 21, 18, 110, 110)
	_pin(UiSkin.picture(UiSkin.tex("ring"), Vector2(150, 150)), PRESET_TOP_LEFT, 1, -2, 150, 150)
	for b: Array in [[_level, 12, "Level"], [_points, 98, "Free attribute points"]]:
		var badge := UiSkin.picture(UiSkin.tex("badge"), Vector2(38, 38))
		badge.mouse_filter = Control.MOUSE_FILTER_PASS
		badge.tooltip_text = b[2]
		_pin(badge, PRESET_TOP_LEFT, b[1], 104, 38, 38)
		var l: Label = b[0]
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		l.set_anchors_preset(PRESET_FULL_RECT)
		badge.add_child(l)
	_buffs.add_theme_constant_override("separation", 5)
	_pin(_buffs, PRESET_TOP_LEFT, 138, 142, 260, 32)


## The bar over the skills appears while running costs breath.
func breath(data: Dictionary) -> void:
	if _breath == null:
		_breath = Control.new()
		_breath.mouse_filter = MOUSE_FILTER_IGNORE
		_breath.draw.connect(func() -> void:
			var full := Rect2(Vector2.ZERO, _breath.size)
			_breath.draw_rect(full.grow(2.0), Color(0.05, 0.03, 0.02, 0.85))
			var tone := Color("c8553a") if _breath.get_meta("spent", false) else Color("e0b94e")
			_breath.draw_rect(Rect2(full.position, Vector2(full.size.x * float(_breath.get_meta("part", 1.0)), full.size.y)), tone))
		_pin(_breath, PRESET_CENTER_BOTTOM, -90, -112, 180, 6)
	_breath.set_meta("part", float(data.value) / maxf(1.0, float(data.max)))
	_breath.set_meta("spent", data.get("spent", false))
	_breath.visible = int(data.value) < int(data.max)
	_breath.queue_redraw()


## The party stands under the buffs, in the space the portrait column leaves free.
func _build_party() -> void:
	var plate := _plate(UiSkin.nine("plate", 16))
	_pin(plate, PRESET_TOP_LEFT, 138, 178, 260, 128)
	plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	plate.visible = false
	_party = plate
	_put(plate, _party_title, 12, 2)
	_party_rows.add_theme_constant_override("separation", 1)
	_put(plate, _party_rows, 12, 22, 236, 100)


func _show_party() -> void:
	if _party == null:
		return
	for c in _party_rows.get_children():
		c.queue_free()
	var members: Array = session.party.get("members", [])
	_party.visible = not members.is_empty()
	_party_title.text = "Party   %d / %d" % [members.size(), int(session.party.get("max", 5))]
	for m: Dictionary in members:
		var row := HBoxContainer.new()
		var lead := bool(m.get("leader", false))
		var who := UiSkin.label(("Leader  " if lead else "") + String(m.get("name", "")), 9.5, UiSkin.GOLD if lead else UiSkin.PALE)
		who.size_flags_horizontal = SIZE_EXPAND_FILL
		who.clip_text = true
		row.add_child(who)
		row.add_child(UiSkin.label("Lv.%d" % int(m.get("level", 1)), 9, Color(0.72, 0.69, 0.62)))
		_party_rows.add_child(row)


func _show_buffs() -> void:
	for c in _buffs.get_children():
		c.queue_free()
	for b: String in session.buffs:
		var skill: bool = session.catalog.skills.has(b)
		var frame := UiSkin.picture(Slot.picture("res://assets/ui/%s/%s.png" % ["skills" if skill else "items", b]), Vector2(30, 30))
		frame.mouse_filter = Control.MOUSE_FILTER_PASS
		frame.tooltip_text = String((session.skill(b) if skill else session.item(b)).get("name", b))
		frame.set_meta("buff", b)
		var left := UiSkin.label("", 7)
		left.position = Vector2(2, 13)
		frame.add_child(left)
		_buffs.add_child(frame)


# ---------------------------------------------------------------- top centre
func _build_target() -> void:
	_target = Control.new()
	_target.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pin(_target, PRESET_CENTER_TOP, -140, 14, 280, 90)
	var plate := _plate(UiSkin.nine("plate", 16))
	_put(_target, plate, 44, 12, 232, 60)
	_put(plate, _target_name, 38, 4)
	_target_hp = UiSkin.bar("red", 8.5)
	_put(plate, _target_hp, 36, 34, 188, 19)
	_target.visible = false


func _show_target() -> void:
	var a: Actor = world.actors.get(world.target_id)
	_target.visible = a != null and a.is_alive()
	if not _target.visible:
		return
	_target_name.text = "%s Lv.%d" % [a.info.name, int(a.info.level)]
	UiSkin.fill(_target_hp, float(a.info.hp), float(a.info.max_hp), "%d / %d" % [int(a.info.hp), int(a.info.max_hp)])
	if _target_model != a.model():
		_target_model = a.model()
		if _target_face:
			_target_face.queue_free()
		_target_face = Sprites.portrait(_target_model, 72)
		_put(_target, _target_face, 6, 4)
		var ring: Control = _target.get_node_or_null("Ring")
		if ring:
			ring.queue_free()
			ring.name = "Old"
		ring = UiSkin.picture(UiSkin.tex("ring_small"), Vector2(92, 92))
		ring.name = "Ring"
		_put(_target, ring, -4, -6)


# ---------------------------------------------------------------- top right
func _build_minimap() -> void:
	var frame := _plate(UiSkin.nine("panel", 34))
	_pin(frame, PRESET_TOP_RIGHT, -292, 14, 280, 240)
	var name_ := UiSkin.label(world.map.name, 11.5, UiSkin.GOLD)
	_put(frame, name_, 14, 7)
	_put(frame, UiSkin.icon("close", "Hide the map", func() -> void: _hide_map(frame), 28), 240, 11)
	_mini = MapView.new()
	_mini.setup(world)
	_mini.tooltip_text = "Click to open the large map (M)"
	_mini.clicked.connect(func(_t: Vector2) -> void: windows.toggle("map"))
	_put(frame, _mini, 12, 44, 224, 152)
	_put(frame, UiSkin.icon("zoom_in", "Zoom in", func() -> void: _mini.zoom = minf(3.0, _mini.zoom * 1.35), 30), 239, 46)
	_put(frame, UiSkin.icon("zoom_out", "Zoom out", func() -> void: _mini.zoom = maxf(0.55, _mini.zoom / 1.35), 30), 239, 80)
	_put(frame, _where, 14, 201)
	_put(frame, UiSkin.icon("map", "Large map (M)", func() -> void: windows.toggle("map"), 28), 176, 201)
	_sound = UiSkin.icon("mute" if Sound.muted else "sound", "Sound on or off", _toggle_sound, 28)
	_put(frame, _sound, 208, 201)
	_put(frame, UiSkin.icon("system", "System (Esc)", func() -> void: windows.toggle("system"), 28), 240, 201)


func _hide_map(frame: Control) -> void:
	frame.visible = false
	var back := UiSkin.icon("map", "Show the map", func() -> void: pass, 40)
	_pin(back, PRESET_TOP_RIGHT, -56, 16, 40, 40)
	back.pressed.connect(func() -> void:
		frame.visible = true
		back.queue_free())


func _toggle_sound() -> void:
	Sound.toggle()
	show_sound()


func show_sound() -> void:
	_sound.icon = UiSkin.tex("g_mute" if Sound.muted else "g_sound")


# ---------------------------------------------------------------- bottom
func _build_bar() -> void:
	var frame := _plate(UiSkin.nine("plate", 16))
	_pin(frame, PRESET_CENTER_BOTTOM, -334, -94, 668, 66)
	for side in 2:
		var curl := UiSkin.picture(UiSkin.tex("curl"), Vector2(70, 80))
		curl.flip_h = side == 1
		_pin(curl, PRESET_CENTER_BOTTOM, -396 if side == 0 else 326, -104, 70, 80)
	var saved := _load_bar()
	for i in 10:
		var s := Slot.make(self, "bar", i, 51)
		s.caption = str(i + 1)
		_put(frame, s, 8 + i * 53, 7)
		_bar.append(s)
		var entry: String = saved[i] if i < saved.size() else ""
		if entry.begins_with("skill:") and session.catalog.skills.has(entry.substr(6)):
			s.show_skill(entry.substr(6))
		elif entry.begins_with("item:") and session.catalog.items.has(entry.substr(5)):
			s.show_item(entry.substr(5), session.amount(entry.substr(5)))
	_put(frame, UiSkin.icon("plus", "Choose skills for the bar (K)", func() -> void: windows.toggle("skills"), 25), 539, 7)
	_lock = UiSkin.icon("lock" if bar_locked else "unlock", "Lock the bar", _toggle_lock, 25)
	_put(frame, _lock, 539, 33)
	for i in 2:
		var s := Slot.make(self, "bar", 10 + i, 48)
		s.caption = ["F1", "F2"][i]
		_put(frame, s, 568 + i * 49, 8)
		_potions.append(s)


func _toggle_lock() -> void:
	bar_locked = not bar_locked
	_lock.icon = UiSkin.tex("g_lock" if bar_locked else "g_unlock")
	_save_bar()


func _bar_path() -> String:
	return "user://bar_%d.cfg" % session.id


func _load_bar() -> Array:
	var cfg := ConfigFile.new()
	if cfg.load(_bar_path()) == OK:
		bar_locked = cfg.get_value("bar", "locked", false)
		return cfg.get_value("bar", "slots", [])
	return session.skills().map(func(k: String) -> String: return "skill:" + k)


func _save_bar() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("bar", "slots", _bar.map(func(s: Slot) -> String: return "" if s.what == "" else ("skill:" if s.skill else "item:") + s.what))
	cfg.set_value("bar", "locked", bar_locked)
	cfg.save(_bar_path())


func _build_menu() -> void:
	# the row is laid out from its own width, so a longer menu cannot hang off the window
	var row := MENU.size() * MENU_W
	for i in MENU.size():
		var x := -(row + MENU_EDGE) + i * MENU_W
		var b := Button.new()
		b.focus_mode = Control.FOCUS_NONE
		b.flat = true
		var art := "res://assets/ui/items/menu_%s.png" % MENU[i][0]
		if ResourceLoader.exists(art):
			b.icon = load(art)
			b.expand_icon = true
			b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		else:
			b.text = String(MENU[i][0]).capitalize()  # an entry whose art is not rendered yet
		for s in ["normal", "hover", "pressed", "focus"]:
			b.add_theme_stylebox_override(s, StyleBoxEmpty.new())
		b.tooltip_text = MENU[i][1]
		b.pressed.connect(func() -> void: windows.toggle(MENU[i][0]))
		Sound.dress(b)
		_pin(b, PRESET_BOTTOM_RIGHT, x, -92, MENU_W, 44)
		menu.append(b)
		b.mouse_entered.connect(func() -> void: b.modulate = Color(1.35, 1.3, 1.1))
		b.mouse_exited.connect(func() -> void: b.modulate = Color.WHITE)
		var l := UiSkin.label(MENU[i][1], 7.2)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_pin(l, PRESET_BOTTOM_RIGHT, x - 6.0, -50, MENU_W + 12.0, 18)
		_menu_text[MENU[i][0]] = [l, b]


func _build_xp() -> void:
	_xp = Control.new()
	_xp.set_anchors_preset(PRESET_BOTTOM_WIDE)
	_xp.offset_top = -24
	_xp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_xp)
	_xp.draw.connect(func() -> void:
		var room := Rect2(Vector2.ZERO, _xp.size)
		_xp.draw_style_box(UiSkin.nine("bar", 5), room)
		var top := float(session.stats.next_xp)
		var part := float(session.stats.xp) / top if top > 0.0 else 1.0
		var inner := room.grow(-3)
		_xp.draw_texture_rect(UiSkin.tex("fill_gold"), Rect2(inner.position, Vector2(inner.size.x * part, inner.size.y)), false)
		for i in range(1, 10):
			var x := inner.position.x + inner.size.x * i / 10.0
			_xp.draw_line(Vector2(x, 2), Vector2(x, room.size.y - 2), Color(0.10, 0.06, 0.03, 0.9), 3.0)
			_xp.draw_line(Vector2(x + 1.5, 2), Vector2(x + 1.5, room.size.y - 2), Color(0.85, 0.65, 0.3, 0.55), 1.0)
		var text := "EXP %d / %d (%.1f%%)" % [int(session.stats.xp), int(top), part * 100.0] if top > 0.0 else "EXP MAX"
		var font := get_theme_default_font()
		_xp.draw_string_outline(font, Vector2(0, 18), text, HORIZONTAL_ALIGNMENT_CENTER, room.size.x, 16, 6, Color(0.05, 0.03, 0.03))
		_xp.draw_string(font, Vector2(0, 18), text, HORIZONTAL_ALIGNMENT_CENTER, room.size.x, 16, Color("fff3d8")))


# ---------------------------------------------------------------- chat
func _build_chat() -> void:
	var tones := {"world": "f0dca8", "guild": "7fe08a", "system": "ff8a70", "party": "b9a2ff"}
	var x := 8.0
	for c: String in tones:
		var b := Button.new()
		b.text = c.capitalize()
		b.focus_mode = Control.FOCUS_NONE
		b.add_theme_font_size_override("font_size", 16)
		for s in ["font_color", "font_hover_color", "font_pressed_color"]:
			b.add_theme_color_override(s, Color(tones[c]))
		b.pressed.connect(_choose.bind(c))
		Sound.dress(b)
		var w := 84.0
		_pin(b, PRESET_BOTTOM_LEFT, x, -232, w, 30)
		x += w + 2.0
		_tabs[c] = b
	var body := _plate(UiSkin.nine("glass", 8))
	_pin(body, PRESET_BOTTOM_LEFT, 0, -204, 368, 142)
	body.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_chat_log.bbcode_enabled = true
	_chat_log.scroll_following = true
	_chat_log.add_theme_font_size_override("normal_font_size", 16)
	_chat_log.add_theme_constant_override("outline_size", 4)
	_chat_log.add_theme_color_override("font_outline_color", Color(0.03, 0.02, 0.03))
	_put(body, _chat_log, 10, 6, 350, 130)
	_chat_in.max_length = 160
	_chat_in.add_theme_font_size_override("font_size", 16)
	_pin(_chat_in, PRESET_BOTTOM_LEFT, 0, -62, 334, 34)
	_pin(UiSkin.icon("send", "Send", _send), PRESET_BOTTOM_LEFT, 335, -62, 34, 34)
	_chat_in.text_submitted.connect(func(_t: String) -> void: _send())
	_choose("world")


func _choose(channel: String) -> void:
	_channel = channel
	for c: String in _tabs:
		for s in ["normal", "hover", "pressed"]:
			_tabs[c].add_theme_stylebox_override(s, UiSkin.nine("tab_on" if c == channel else "tab", 12, 4))
	_chat_in.editable = channel != "system"
	_chat_in.placeholder_text = "" if channel == "system" else "Enter: talk to " + {"world": "everyone", "guild": "your guild", "party": "your party"}.get(channel, "everyone")
	_write()


func _send() -> void:
	var text := _chat_in.text.strip_edges()
	_chat_in.clear()
	_chat_in.release_focus()
	if text != "" and _channel != "system":
		Net.send("chat", {"channel": _channel, "text": text})


func say(channel: String, text: String, from := "") -> void:
	_lines.append({"channel": channel, "text": text, "from": from})
	if _lines.size() > 200:
		_lines.pop_front()
	_write()


## The world tab shows everything; the others only their own lines.
func _write() -> void:
	var out := PackedStringArray()
	for l in _lines:
		if _channel != "world" and l.channel != _channel:
			continue
		var tone: String = {"system": "ff7a5e", "guild": "7fe08a", "party": "b9a2ff"}.get(l.channel, "7fc8ff")
		var head := "[lb]%s[rb]" % String(l.channel).capitalize() + ((" " + _plain(l.from)) if l.from != "" else "")
		out.append("[color=#%s]%s:[/color] %s" % [tone, head, _plain(l.text)])
	_chat_log.text = "\n".join(out.slice(maxi(0, out.size() - 60)))


static func _plain(text: String) -> String:
	return text.replace("[", "[lb]")


# ---------------------------------------------------------------- changes
func _on_changed(what: String) -> void:
	match what:
		"stats":
			var s := session.stats
			_title.text = "%s   Lv.%d" % [brief(world.me().info.name), int(s.level)]
			show_wear()
			UiSkin.fill(_mp, float(s.mp), float(s.max_mp), "MP %d / %d" % [int(s.mp), int(s.max_mp)])
			UiSkin.fill(_thin, float(s.xp), float(s.next_xp) if float(s.next_xp) > 0.0 else float(s.xp))
			_level.text = str(int(s.level))
			_points.text = "+%d" % int(s.points)
			_points.modulate = UiSkin.GOLD if int(s.points) > 0 else Color(1, 1, 1, 0.4)
			_xp.queue_redraw()
			world.refresh_marks()
			for b in _bar:
				b.queue_redraw()
		"bag":
			for b in _bar:
				if b.what != "" and not b.skill:
					b.show_item(b.what, session.amount(b.what))
			for i in 2:
				var best := session.potion(["heal_hp", "heal_mp"][i])
				_potions[i].show_item(best if best != "" else ["potion_hp", "potion_mp"][i], session.amount(best))
				_potions[i].queue_redraw()
		"quests":
			world.refresh_marks()
			for q: Dictionary in session.catalog.quests:
				var n := int(session.quests.active.get(q.id, 0))
				if n > int(_last_quests.get(q.id, 0)):
					say("system", "%s: %d / %d" % [q.name, n, int(q.count)])
					if n >= int(q.count):
						Sound.play("quest")
						say("system", "%s is complete. Return to Elder Shen." % q.name)
			_last_quests = session.quests.active.duplicate()
		"buffs": _show_buffs()
		"party": _show_party()


func _process(_delta: float) -> void:
	if world == null or world.me() == null:
		return
	_show_target()
	var me := world.me().info
	UiSkin.fill(_hp, float(me.hp), float(me.max_hp), "HP %d / %d" % [int(me.hp), int(me.max_hp)])
	var t := world.me().tile
	_where.text = "(%d, %d)  Players: %d" % [int(t.x), int(t.y), world.actors.values().filter(func(a: Actor) -> bool: return a.is_player()).size()]
	for b in _buffs.get_children():
		if b.has_meta("buff"):
			b.get_child(0).text = str(maxi(0, ceili((int(session.buffs.get(b.get_meta("buff"), 0)) - Time.get_ticks_msec()) / 1000.0)))


# ---------------------------------------------------------------- slots
func use_slot(s: Slot, many := false) -> void:
	match s.place:
		"bar", "skill":
			if s.skill:
				world.cast(s.what)
			else:
				var at := session.find(s.what)
				if at >= 0:
					_use(at)
				else:
					Sound.play("error", 0.0, -8.0)
		"bag":
			if windows.trading():
				windows.sell(s.index, s.count if many else 1)
			else:
				_use(s.index)
		"gear": Net.send("unequip", {"gear": s.gear})
		"shop": windows.buy(s.what, 10 if many else 1)


func _use(at: int) -> void:
	var it := session.item(session.bag.slots[at].item)
	if it.slot != "material":
		Sound.play("drink" if _verb(it) != "wear" else "equip", 0.0, -4.0)
	Net.send("use", {"slot": at})


func may_drop(from: Slot, to: Slot) -> bool:
	match to.place:
		"bar": return not bar_locked and to.index < 10 and (from.skill or from.place in ["bag", "bar"])
		"bag": return from.place in ["bag", "gear"]
		"gear": return from.place == "bag" and session.item(from.what).slot == to.gear
	return false


func dropped(from: Slot, to: Slot) -> void:
	Sound.play("pick", 0.0, -8.0)
	match to.place:
		"bar":
			var old := [to.what, to.skill]
			if from.skill:
				to.show_skill(from.what)
			else:
				to.show_item(from.what, session.amount(from.what))
			if from.place == "bar" and from != to and from.index < 10:
				if old[1]:
					from.show_skill(old[0])
				else:
					from.show_item(old[0], session.amount(old[0]))
			_save_bar()
		"bag":
			if from.place == "gear":
				Net.send("unequip", {"gear": from.gear})
			else:
				Net.send("swap", {"from": from.index, "to": to.index})
		"gear": Net.send("use", {"slot": from.index})


## Anything dragged out of the windows onto the world: a bag item falls to the ground, a bar entry is cleared.
func _can_drop_data(_at: Vector2, data: Variant) -> bool:
	return data is Dictionary and data.has("from") and data.from.place in ["bag", "bar"]


func _drop_data(_at: Vector2, data: Variant) -> void:
	if data.from.place == "bag":
		Net.send("discard", {"slot": data.from.index})
	elif not bar_locked and data.from.index < 10:
		data.from.show_item("", 0)
		_save_bar()


func _notification(what: int) -> void:
	# the world under the interface only catches drops, never ordinary clicks
	if what == NOTIFICATION_DRAG_BEGIN:
		mouse_filter = Control.MOUSE_FILTER_STOP
	elif what == NOTIFICATION_DRAG_END:
		mouse_filter = Control.MOUSE_FILTER_IGNORE


func describe_item(name: String, place := "") -> String:
	var i := session.item(name)
	var out: String = i.name
	if i.slot == "material":
		out += "\nMaterial"
	elif i.slot != "potion":
		out += "\n%s   Level %d" % [String(i.slot).capitalize(), int(i.level)]
	if i.get("classes"):
		out += "   %s only" % String(i.classes[0]).capitalize()
	for k: String in STATS:
		if i.has(k):
			out += "\n+%d %s" % [int(i[k]), STATS[k]]
	if i.has("crit"):
		out += "\n+%d%% Critical" % roundi(i.crit * 100)
	if i.has("speed"):
		out += "\n+%d%% Speed" % roundi(i.speed * 100)
	if i.has("haste"):
		out += "\n+%d%% Haste, half of it on skill cooldowns" % roundi(i.haste * 100)
	if i.has("regen_hp"):
		out += "\nMends %d health a second" % roundi(i.regen_hp)
	if i.has("regen_mp"):
		out += "\nMends %d mana a second" % roundi(i.regen_mp)
	if i.has("duration_s"):
		out += "\nLasts %d s, one at a time" % roundi(i.duration_s)
	if i.get("text", "") != "":
		out += "\n" + i.text
	var sale := int(i.price) * int(session.catalog.rules.sell_percent) / 100
	match place:
		"bag": out += "\nSells for %d gold" % sale + ("\nRight-click to sell, Shift for all" if windows.trading() else "" if i.slot == "material" else "\nRight-click to %s" % _verb(i))
		"gear": out += "\nRight-click to take off"
	return out


## What a right click does with an item.
func _verb(i: Dictionary) -> String:
	match String(i.get("slot", "")):
		"potion", "gourd": return "drink"
		"food": return "eat"
	return "wear"


func describe_skill(name: String) -> String:
	var s := session.skill(name)
	return "%s   Level %d\n%s\nMana %d   Cooldown %ss" % [s.name, int(s.level), s.text, int(s.mp), str(snappedf(s.cooldown_s, 0.1)).trim_suffix(".0")]


# ---------------------------------------------------------------- keys
## Called by the scene with an action from Keys; true when the interface took it.
func act(what: String) -> bool:
	if what.begins_with("slot_"):
		var s := _bar[int(what.trim_prefix("slot_")) - 1]
		if s.what != "":
			use_slot(s)
		return true
	if what.begins_with("potion_"):
		use_slot(_potions[int(what.trim_prefix("potion_")) - 1])
		return true
	if what == "chat":
		if _channel == "system":
			_choose("world")
		_chat_in.grab_focus()
		return true
	if windows.has(what):
		windows.toggle(what)
		return true
	return false


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE and _chat_in.has_focus():
		_chat_in.release_focus()
		get_viewport().set_input_as_handled()


# ---------------------------------------------------------------- falling
## Shown when this player falls; the server decides when returning is allowed.
func fallen() -> void:
	risen()
	await get_tree().create_timer(1.6).timeout
	if world == null or world.me() == null or world.me().is_alive():
		return
	_grave = Control.new()
	_grave.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_grave)
	var column := UiSkin.dialog(_grave, 420)
	var l := UiSkin.label("You have fallen", 20, Color("ff8a70"))
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(l)
	var back := UiSkin.button("Return to Twin City", func() -> void: Net.send("revive"))
	back.name = "Revive"
	column.add_child(back)


func risen() -> void:
	if _grave:
		_grave.queue_free()
		_grave = null
