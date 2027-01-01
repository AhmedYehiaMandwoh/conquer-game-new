class_name MapView
extends Control
## The painted map with everyone on it: the small one follows the player, the big one shows all.

var world: World
var zoom := 1.0
var whole := false  ## show the entire map instead of following
var _goal := Vector2.INF  ## where the player was sent, in tiles
var _tex: Texture2D
var _step := 16.0
var _origin := Vector2.ZERO

signal clicked(tile: Vector2)


func setup(w: World) -> void:
	world = w
	clip_contents = true
	_tex = load("res://assets/world/%s/minimap.png" % w.map.id)
	_step = float(w.ground.minimap_step)
	_origin = Vector2(w.ground.origin[0], w.ground.origin[1])


func _scale() -> float:
	return minf(size.x / _tex.get_width(), size.y / _tex.get_height()) if whole else zoom * _step / 16.0


func _corner() -> Vector2:
	if whole:
		return (size - _tex.get_size() * _scale()) / 2.0
	return size / 2.0 - (Iso.to_screen(world.me().tile) + _origin) / _step * _scale()


func to_view(tile: Vector2) -> Vector2:
	return _corner() + (Iso.to_screen(tile) + _origin) / _step * _scale()


func to_tile(at: Vector2) -> Vector2:
	return Iso.to_tile((at - _corner()) / _scale() * _step - _origin)


func _process(_delta: float) -> void:
	if is_visible_in_tree():
		if _goal != Vector2.INF and world.me() and world.me().tile.distance_to(_goal) < 1.0:
			_goal = Vector2.INF
		queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var tile := to_tile(event.position)
		if whole:
			_goal = tile
		clicked.emit(tile)
		accept_event()


func _dot(at: Vector2, r: float, c: Color) -> void:
	draw_circle(at, r + 1.6, Color(0.03, 0.02, 0.03, 0.85), true, -1.0, true)
	draw_circle(at, r, c, true, -1.0, true)


func _draw() -> void:
	if world == null or world.me() == null:
		return
	draw_rect(Rect2(Vector2.ZERO, size), Color("141a12"))
	draw_texture_rect(_tex, Rect2(_corner(), _tex.get_size() * _scale()), false)
	var font := get_theme_default_font()
	var r := 5.5 if whole else 4.0
	for a: Actor in world.actors.values():
		if a == world.me() or (a.is_monster() and not a.is_alive()):
			continue
		var at := to_view(a.tile)
		if a.is_npc():
			var job: String = a.info.npc.role
			_dot(at, r if job != "talk" else r * 0.7, Color("ffd23a") if job == "quest" else Color("5ad0ff") if job == "shop" else Color("ff9a4a") if job == "trial" else Color("e8dcc0"))
			if whole and a.info.npc.title != "" and job != "talk":
				draw_string_outline(font, at + Vector2(-100, -10), a.info.name, HORIZONTAL_ALIGNMENT_CENTER, 200, 14, 5, Color(0.04, 0.02, 0.03))
				draw_string(font, at + Vector2(-100, -10), a.info.name, HORIZONTAL_ALIGNMENT_CENTER, 200, 14, Color("ffe9b0"))
		else:
			_dot(at, r * (1.5 if a.info.get("boss", false) else 0.75 if a.is_monster() else 1.0), Color("ff4a30") if a.is_monster() else Color("8fd8ff"))
	if _goal != Vector2.INF and whole:
		var g := to_view(_goal)
		var t := fmod(Time.get_ticks_msec() * 0.002, 1.0)
		draw_arc(g, 4.0 + 12.0 * t, 0, TAU, 24, Color(1, 0.85, 0.4, 1.0 - t), 2.5, true)
		draw_dashed_line(to_view(world.me().tile), g, Color(1, 0.9, 0.6, 0.6), 2.0, 7.0)
	var me := world.me()
	var dir := Vector2.from_angle(me.heading_on_screen())
	draw_set_transform(to_view(me.tile), dir.angle() + PI / 2.0)
	var arrow := PackedVector2Array([Vector2(0, -11), Vector2(7, 8), Vector2(0, 4), Vector2(-7, 8)])
	draw_colored_polygon(arrow, Color("6fd0ff"))
	arrow.append(arrow[0])
	draw_polyline(arrow, Color(0.03, 0.03, 0.08), 2.0, true)
