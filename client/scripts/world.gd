class_name World
extends Node2D
## Draws the map the server sent and every actor on it, and turns clicks into requests.

const STRIP := 64.0
const HOLD_REPEAT := 0.2
const CENTER := Vector2(0, -70)  ## the camera looks at the chest, not the feet

var map := {}
var actors := {}  ## id -> Actor
var self_id := 0
var ground := {}  ## painted ground of this map

var _camera := Camera2D.new()
var _sorted := Node2D.new()
var _marker := Node2D.new()
var _hold := 0.0
var _air := Node2D.new()  ## numbers and projectiles, above everything
var _chunks := {}  ## path -> {"rect", "sprite"}
var target_id := 0  ## monster this player is fighting
var _hover: Actor
var _trees: Array[Sprite2D] = []


func setup(data: Dictionary) -> void:
	map = data.map
	self_id = int(data.self_id)
	_build_ground()
	_marker.modulate.a = 0.0
	_marker.draw.connect(_draw_marker)
	add_child(_marker)
	_sorted.y_sort_enabled = true
	add_child(_sorted)
	_build_objects()
	for e: Dictionary in data.entities:
		spawn(e)
	add_child(_air)
	add_child(_camera)
	_camera.position = me().position + CENTER
	_camera.make_current()


func me() -> Actor:
	return actors.get(self_id)


func spawn(entity: Dictionary) -> void:
	var id := int(entity.id)
	despawn(id)
	var actor := Actor.new()
	actor.setup(entity, id == self_id)
	actors[id] = actor
	_sorted.add_child(actor)


func despawn(id: int) -> void:
	if id == target_id:
		target_id = 0
	if actors.has(id):
		if _hover == actors[id]:
			_hover = null
		actors[id].queue_free()
		actors.erase(id)


func move(data: Dictionary) -> void:
	var actor: Actor = actors.get(int(data.id))
	if actor:
		actor.follow(data.path, data.speed)


func attack(data: Dictionary) -> void:
	var from: Actor = actors.get(int(data.id))
	var to: Actor = actors.get(int(data.target))
	if from == null or to == null:
		return
	var delay := from.swing(to, float(data.ms))
	if from.info["class"] == "mage":
		get_tree().create_timer(delay).timeout.connect(func() -> void:
			if is_instance_valid(from) and is_instance_valid(to):
				_bolt(from, to, data))
	else:
		get_tree().create_timer(delay).timeout.connect(_land.bind(to, data))


func _bolt(from: Actor, to: Actor, data: Dictionary) -> void:
	var orb := Bolt.new()
	_air.add_child(orb)
	orb.fly(from.chest() + Vector2(0, -60), to, _land.bind(to, data))


func _land(to: Actor, data: Dictionary) -> void:
	if not is_instance_valid(to):
		return
	if to.is_alive():
		to.set_health(int(data.hp))
		to.struck()
		if int(data.hp) <= 0:
			to.fall()
	var mine: bool = int(data.target) == self_id
	float_text(to.position + Vector2(randf_range(-18, 18), -190), str(int(data.damage)), Color("ff6a5a") if mine else Color("ffd84a") if data.has("crit") else Color.WHITE, 30 if data.has("crit") else 20)


func float_text(at: Vector2, text: String, color: Color, size := 18) -> void:
	var l := UiSkin.label(text, size, color)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_constant_override("outline_size", 9)
	l.add_theme_color_override("font_outline_color", Color(0.08, 0.02, 0.02, 0.95))
	l.size = Vector2(400, 60)
	l.position = at - Vector2(200, 30)
	l.pivot_offset = Vector2(200, 30)
	l.scale = Vector2.ONE * 1.5
	_air.add_child(l)
	var t := l.create_tween()
	t.tween_property(l, "scale", Vector2.ONE, 0.14)
	t.parallel().tween_property(l, "position:y", l.position.y - 90, 1.0).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	t.parallel().tween_property(l, "modulate:a", 0.0, 0.4).set_delay(0.6)
	t.tween_callback(l.queue_free)


## The death notice arrives with the killing blow; the fall waits for the blow to land.
func die(id: int) -> void:
	if id == target_id:
		target_id = 0
	get_tree().create_timer(1.2).timeout.connect(func() -> void:
		var a: Actor = actors.get(id)
		if a and a.is_alive() and a.get_meta("dead", false):
			a.fall())
	if actors.has(id):
		actors[id].set_meta("dead", true)


func health(data: Dictionary) -> void:
	var a: Actor = actors.get(int(data.id))
	if a:
		a.set_health(int(data.hp), int(data.max_hp), int(data.level))


func level_up(data: Dictionary) -> void:
	health(data)
	var a: Actor = actors.get(int(data.id))
	if a:
		float_text(a.position + Vector2(0, -250), "LEVEL UP!", Color("ffe07a"), 28)
		var ring := Bolt.new()
		_air.add_child(ring)
		ring.burst(a)


func actor_at(point: Vector2) -> Actor:
	var best: Actor
	for a: Actor in actors.values():
		if a.is_monster() and a.is_alive() and not a.has_meta("dead") and a.contains(point) and (best == null or a.position.y > best.position.y):
			best = a
	return best


func request_attack(actor: Actor) -> void:
	target_id = int(actor.info.id)
	Net.send("attack", {"id": target_id})


func _build_ground() -> void:
	ground = Sprites.read_json("res://assets/world/%s.json" % map.id)
	var origin := Vector2(ground.origin[0], ground.origin[1])
	for c: Array in ground.chunks:
		var s := Sprite2D.new()
		s.centered = false
		s.position = Vector2(c[0], c[1]) * float(ground.chunk) - origin
		add_child(s)
		_chunks["res://assets/world/%s/%d_%d.webp" % [map.id, c[0], c[1]]] = s
	_stream(true)


## Keeps only the ground near the camera in memory.
func _stream(now := false) -> void:
	var middle := me().position if me() else Iso.to_screen(Vector2(map.spawn.x, map.spawn.y))
	var size := Vector2.ONE * float(ground.chunk)
	var near := get_viewport_rect().size / 2.0
	for path: String in _chunks:
		var s: Sprite2D = _chunks[path]
		var gap := ((s.position + size / 2.0 - middle).abs() - size / 2.0 - near)
		var far := maxf(gap.x, gap.y)
		if s.texture:
			if far > 1400.0:
				s.texture = null
		elif far <= 0.0 or now and far < 100.0:
			s.texture = load(path)  # visible already: do not wait
		elif far < 700.0:
			match ResourceLoader.load_threaded_get_status(path):
				ResourceLoader.THREAD_LOAD_LOADED: s.texture = ResourceLoader.load_threaded_get(path)
				ResourceLoader.THREAD_LOAD_INVALID_RESOURCE: ResourceLoader.load_threaded_request(path)


func _build_objects() -> void:
	var meta := Sprites.read_json("res://assets/world/objects.json")
	for o: Dictionary in map.objects + ground.scenery:
		var info: Dictionary = meta[o.type]
		var tex: Texture2D = load("res://assets/world/%s.png" % o.type)
		var anchor := Vector2(info.anchor[0], info.anchor[1])
		var at := Iso.to_screen(Vector2(o.x, o.y))
		if maxf(info.footprint[0], info.footprint[1]) <= 1.0:
			var s := _piece(tex, Rect2(Vector2.ZERO, tex.get_size()), at, anchor, 0.0)
			if tex.get_height() > 300:
				_trees.append(s)
			continue
		# wide things are cut into strips, each sorted by the ground line below it,
		# so people pass correctly in front of and behind long or large shapes
		var x := 0.0
		while x < tex.get_width():
			var w := minf(STRIP, tex.get_width() - x)
			_piece(tex, Rect2(x, 0, w, tex.get_height()), at, anchor, _ground_line(x + w / 2.0 - anchor.x, info.footprint))
			x += w


## Middle of a footprint (in pixels below its centre) at a horizontal offset.
func _ground_line(x: float, foot: Array) -> float:
	var w := float(foot[0])
	var h := float(foot[1])
	var reach := (w + h) * 32.0
	x = clampf(x, -reach, reach)
	var left := (h - w) * 16.0
	var front := minf(left + (x + reach) / 2.0, -left + (reach - x) / 2.0)
	var back := maxf(left - (x + reach) / 2.0, -left - (reach - x) / 2.0)
	return (front + back) / 2.0


func _piece(tex: Texture2D, region: Rect2, at: Vector2, anchor: Vector2, line: float) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex
	s.centered = false
	s.region_enabled = true
	s.region_rect = region
	s.position = at + Vector2(0, line)
	s.offset = Vector2(region.position.x - anchor.x, -anchor.y - line)
	_sorted.add_child(s)
	return s


## Trees turn see-through while they cover this player or someone close by.
func _part_trees(delta: float) -> void:
	var close: Array[Actor] = []
	for a: Actor in actors.values():
		if a == me() or (a.is_alive() and a.tile.distance_to(me().tile) < 9.0):
			close.append(a)
	for s in _trees:
		if absf(s.position.x - me().position.x) > 1500.0:
			continue
		var crown := Rect2(s.position + s.offset, s.region_rect.size).grow(-30)
		var covers := close.any(func(a: Actor) -> bool: return a.position.y < s.position.y and crown.has_point(a.chest()))
		s.self_modulate.a = move_toward(s.self_modulate.a, 0.3 if covers else 1.0, delta * 3.0)


func _draw_marker() -> void:
	var t := 1.0 - _marker.modulate.a
	_marker.draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.5))
	for k: float in [1.0, 0.55]:
		_marker.draw_arc(Vector2.ZERO, (34.0 - 16.0 * t) * k, 0, TAU, 40, Color("ffe08a"), 3.0, true)
	for i in 4:
		var d := Vector2.from_angle(i * PI / 2.0 + t * 1.5)
		_marker.draw_line(d * (46.0 - 18.0 * t), d * (34.0 - 16.0 * t), Color("fff4c8"), 4.0, true)


func request_move(tile: Vector2) -> void:
	target_id = 0
	Net.send("move", {"x": tile.x, "y": tile.y})
	_marker.position = Iso.to_screen(tile)
	_marker.modulate.a = 1.0


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		var at: Vector2 = make_input_local(event).position
		var foe := actor_at(at)
		if foe:
			request_attack(foe)
			return
		_hold = HOLD_REPEAT
		request_move(Iso.to_tile(at))


func _process(delta: float) -> void:
	# keep walking toward the cursor while the button is held
	if _hold > 0.0:
		if Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
			_hold -= delta
			if _hold <= 0.0:
				_hold = HOLD_REPEAT
				request_move(Iso.to_tile(get_global_mouse_position()))
		else:
			_hold = 0.0
	_marker.modulate.a = move_toward(_marker.modulate.a, 0.0, delta * 1.6)
	_marker.queue_redraw()
	var over := actor_at(get_global_mouse_position())
	if over != _hover:
		if _hover:
			_hover.hovered = false
		_hover = over
		if _hover:
			_hover.hovered = true
	Input.set_default_cursor_shape(Input.CURSOR_CROSS if _hover else Input.CURSOR_ARROW)
	_stream()
	if me():
		_part_trees(delta)
		_camera.position = me().position + CENTER
