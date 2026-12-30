class_name Hud
extends Control
## In-game overlay. It only shows values that came from the server.

signal leave_requested

var world: World

var _where := UiSkin.label("", 11)
var _dots: Control
var _minimap: Texture2D
var _title: Label
var _hp: ProgressBar
var _mp: ProgressBar
var _xp: ProgressBar
var _stats := {}
var _sheet: PanelContainer
var _sheet_button: Button
var _grave: Control
var _target := PanelContainer.new()
var _target_name := UiSkin.label("", 13, Color("ffb8a0"))
var _target_hp: ProgressBar


func setup(w: World, data: Dictionary) -> void:
	world = w
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var info: Dictionary = w.me().info
	var frame := PanelContainer.new()
	frame.position = Vector2(16, 16)
	frame.custom_minimum_size.x = 420
	add_child(frame)
	frame.add_theme_stylebox_override("panel", UiSkin.box(Color(0.07, 0.045, 0.05, 0.88), Color("b98a3c"), 3, 10, 12))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	frame.add_child(row)
	var face := TextureRect.new()
	face.texture = load("res://assets/ui/face_%s.png" % Sprites.model(info["class"], int(info.appearance)))
	face.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	face.custom_minimum_size = Vector2(104, 104)
	row.add_child(face)
	var box := VBoxContainer.new()
	box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	box.add_theme_constant_override("separation", 6)
	row.add_child(box)
	_title = UiSkin.label("", 13, Color("ffd97a"))
	box.add_child(_title)
	_hp = _bar(Color("c23c34"))
	_mp = _bar(Color("2f6fc0"))
	box.add_child(_hp)
	box.add_child(_mp)

	_xp = _bar(Color("b8922e"))
	_xp.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	_xp.offset_top = -20
	_xp.offset_bottom = 0
	add_child(_xp)

	var mini := Panel.new()
	mini.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	mini.offset_left = -316
	mini.offset_right = -16
	mini.offset_top = 16
	mini.offset_bottom = 276
	add_child(mini)
	var title := UiSkin.label(w.map.name, 12, Color("ffd97a"))
	title.position = Vector2(14, 6)
	mini.add_child(title)
	_dots = Control.new()
	_dots.position = Vector2(8, 40)
	_dots.size = Vector2(284, 176)
	_dots.clip_contents = true
	_minimap = load("res://assets/world/%s/minimap.png" % w.map.id)
	_dots.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_dots.draw.connect(_draw_map)
	mini.add_child(_dots)
	_where.position = Vector2(14, 222)
	mini.add_child(_where)

	var leave := UiSkin.button("Characters", leave_requested.emit)
	leave.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	leave.offset_left = -216
	leave.offset_right = -16
	leave.offset_top = -80
	leave.offset_bottom = -30
	leave.focus_mode = Control.FOCUS_NONE
	add_child(leave)
	_build_sheet()

	_target.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_target.offset_left = -200
	_target.offset_right = 200
	_target.offset_top = 16
	_target.add_theme_stylebox_override("panel", UiSkin.box(Color(0.07, 0.045, 0.05, 0.88), Color("b98a3c"), 3, 10, 12))
	add_child(_target)
	var tb := VBoxContainer.new()
	_target.add_child(tb)
	_target_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tb.add_child(_target_name)
	_target_hp = _bar(Color("c23c34"))
	tb.add_child(_target_hp)
	show_stats(data.stats)


func _bar(color: Color) -> ProgressBar:
	var b := ProgressBar.new()
	b.show_percentage = false
	b.custom_minimum_size.y = 26
	b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_theme_stylebox_override("fill", UiSkin.box(color, color.lightened(0.25), 1, 4, 0))
	b.add_theme_stylebox_override("background", UiSkin.box(Color("140e14"), Color("6b4c28"), 1, 4, 0))
	var l := UiSkin.label("", 10, Color.WHITE)
	l.set_anchors_preset(Control.PRESET_FULL_RECT)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	b.add_child(l)
	return b


func _fill(b: ProgressBar, caption: String, value: int, top: int) -> void:
	b.max_value = maxi(top, 1)
	b.value = value
	b.get_child(0).text = "%s %d / %d" % [caption, value, top] if top > 0 else caption + " MAX"


func show_stats(s: Dictionary) -> void:
	_stats = s
	var info: Dictionary = world.me().info
	_title.text = "%s   Lv.%d %s" % [info.name, int(s.level), String(info["class"]).capitalize()]
	_fill(_hp, "HP", int(s.hp), int(s.max_hp))
	_fill(_mp, "MP", int(s.mp), int(s.max_mp))
	_fill(_xp, "EXP", int(s.xp), int(s.next_xp))
	_sheet_button.text = "Character (C)" + ("  +%d" % int(s.points) if int(s.points) > 0 else "")
	if _sheet.visible:
		_fill_sheet()


func _build_sheet() -> void:
	_sheet = PanelContainer.new()
	_sheet.position = Vector2(16, 190)
	_sheet.custom_minimum_size.x = 420
	_sheet.visible = false
	add_child(_sheet)
	_sheet_button = UiSkin.button("Character (C)", _toggle_sheet)
	_sheet_button.focus_mode = Control.FOCUS_NONE
	_sheet_button.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	_sheet_button.offset_left = -470
	_sheet_button.offset_right = -230
	_sheet_button.offset_top = -80
	_sheet_button.offset_bottom = -30
	add_child(_sheet_button)


func _toggle_sheet() -> void:
	_sheet.visible = not _sheet.visible
	if _sheet.visible:
		_fill_sheet()


func _fill_sheet() -> void:
	for c in _sheet.get_children():
		_sheet.remove_child(c)
		c.queue_free()
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	_sheet.add_child(box)
	box.add_child(UiSkin.label("Attributes   (%d free points)" % int(_stats.points), 13, Color("ffd97a")))
	for k: String in ["strength", "agility", "vitality", "spirit"]:
		var row := HBoxContainer.new()
		box.add_child(row)
		var l := UiSkin.label(k.capitalize(), 12)
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(l)
		row.add_child(UiSkin.label(str(int(_stats.attributes[k])) + "  ", 12, Color.WHITE))
		var add := UiSkin.button(" + ", func() -> void: Net.send("spend", {"attribute": k}))
		add.focus_mode = Control.FOCUS_NONE
		add.disabled = int(_stats.points) <= 0
		row.add_child(add)
	box.add_child(HSeparator.new())
	box.add_child(UiSkin.label("Attack %d     Defense %d     Critical %d%%" % [int(_stats.attack), int(_stats.defense), roundi(_stats.crit * 100)], 11))


func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_C:
		_toggle_sheet()


## Shown when this player falls; the server decides when returning is allowed.
func fallen() -> void:
	risen()
	await get_tree().create_timer(1.6).timeout
	if world == null or world.me() == null or world.me().is_alive():
		return
	_grave = Control.new()
	_grave.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_grave)
	var box := UiSkin.dialog(_grave, 420)
	var l := UiSkin.label("You have fallen", 20, Color("ff8a70"))
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(l)
	box.add_child(UiSkin.button("Return to Twin City", func() -> void: Net.send("revive")))


func risen() -> void:
	if _grave:
		_grave.queue_free()
		_grave = null


func _draw_target() -> void:
	var a: Actor = world.actors.get(world.target_id) if world else null
	_target.visible = a != null and a.is_alive()
	if _target.visible:
		_target_name.text = "%s   Lv.%d" % [a.info.name, int(a.info.level)]
		_fill(_target_hp, "", int(a.info.hp), int(a.info.max_hp))


func _draw_map() -> void:
	var step := float(world.ground.minimap_step)
	var origin := Vector2(world.ground.origin[0], world.ground.origin[1])
	var middle := _dots.size / 2.0
	var here := (Iso.to_screen(world.me().tile) + origin) / step
	_dots.draw_texture(_minimap, middle - here)
	for a: Actor in world.actors.values():
		var p := middle + (Iso.to_screen(a.tile) + origin) / step - here
		_dots.draw_circle(p, 5.0, Color(0, 0, 0, 0.7))
		_dots.draw_circle(p, 3.5, Color("6fc4ff") if a == world.me() else Color("ff5a3c") if a.is_monster() else Color("ffe9a0"))


func _process(_delta: float) -> void:
	_draw_target()
	if world and world.me():
		_fill(_hp, "HP", int(world.me().info.hp), int(world.me().info.max_hp))
		var t := world.me().tile
		_where.text = "(%d, %d)   Players: %d" % [int(t.x), int(t.y), world.actors.values().filter(func(a: Actor) -> bool: return not a.is_monster()).size()]
		_dots.queue_redraw()
