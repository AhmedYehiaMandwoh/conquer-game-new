class_name Hud
extends Control
## In-game overlay. It only shows values that came from the server.

signal leave_requested

var world: World

var _where := UiSkin.label("", 11)
var _dots: Control
var _map_rect := Rect2(8, 24, 120, 60)


func setup(w: World, data: Dictionary) -> void:
	world = w
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var info: Dictionary = w.me().info
	var frame := PanelContainer.new()
	frame.position = Vector2(8, 8)
	frame.custom_minimum_size.x = 190
	add_child(frame)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 3)
	frame.add_child(box)
	box.add_child(UiSkin.label("%s   Lv.%d %s" % [info.name, int(info.level), String(info["class"]).capitalize()], 12, Color("ffd97a")))
	box.add_child(_bar("HP", int(data.hp), Color("c23c34")))
	box.add_child(_bar("MP", int(data.mp), Color("2f6fc0")))

	var mini := Panel.new()
	mini.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	mini.offset_left = -144
	mini.offset_right = -8
	mini.offset_top = 8
	mini.offset_bottom = 112
	add_child(mini)
	var title := UiSkin.label(w.map.name, 12, Color("ffd97a"))
	title.position = Vector2(8, 4)
	mini.add_child(title)
	_dots = Control.new()
	_dots.set_anchors_preset(Control.PRESET_FULL_RECT)
	_dots.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_dots.draw.connect(_draw_map)
	mini.add_child(_dots)
	_where.position = Vector2(8, 84)
	mini.add_child(_where)

	var leave := UiSkin.button("Characters", leave_requested.emit)
	leave.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	leave.offset_left = -108
	leave.offset_right = -8
	leave.offset_top = -36
	leave.offset_bottom = -8
	leave.focus_mode = Control.FOCUS_NONE
	add_child(leave)


func _bar(caption: String, value: int, color: Color) -> ProgressBar:
	var b := ProgressBar.new()
	b.max_value = value
	b.value = value
	b.show_percentage = false
	b.custom_minimum_size.y = 14
	var fill := StyleBoxFlat.new()
	fill.bg_color = color
	b.add_theme_stylebox_override("fill", fill)
	var back := StyleBoxFlat.new()
	back.bg_color = Color("140e14")
	back.border_color = Color("6b4c28")
	back.set_border_width_all(1)
	b.add_theme_stylebox_override("background", back)
	var l := UiSkin.label("%s %d / %d" % [caption, value, value], 10, Color.WHITE)
	l.set_anchors_preset(Control.PRESET_FULL_RECT)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	b.add_child(l)
	return b


func _map_point(t: Vector2) -> Vector2:
	var w := float(world.map.width)
	var h := float(world.map.height)
	return _map_rect.position + Vector2((t.x - t.y + h) / (w + h), (t.x + t.y) / (w + h)) * _map_rect.size


func _draw_map() -> void:
	var w := float(world.map.width)
	var h := float(world.map.height)
	_dots.draw_colored_polygon(PackedVector2Array([_map_point(Vector2.ZERO), _map_point(Vector2(w, 0)), _map_point(Vector2(w, h)), _map_point(Vector2(0, h))]), Color("6f6a62"))
	for o: Dictionary in world.map.objects:
		var big: bool = String(o.type).begins_with("hall") or o.type == "pond"
		var c := Color("3aa0a0") if o.type == "pond" else Color("9a3a30") if big else Color("3f6835")
		_dots.draw_circle(_map_point(Vector2(o.x, o.y)), 5.0 if big else 1.2, c)
	for a: Actor in world.actors.values():
		_dots.draw_circle(_map_point(a.tile), 2.2, Color("6fc4ff") if a == world.me() else Color.WHITE)


func _process(_delta: float) -> void:
	if world and world.me():
		var t := world.me().tile
		_where.text = "(%d, %d)   Players: %d" % [int(t.x), int(t.y), world.actors.size()]
		_dots.queue_redraw()
