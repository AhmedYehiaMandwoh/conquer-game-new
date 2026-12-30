class_name World
extends Node2D
## Draws the map the server sent and every actor on it, and turns clicks into requests.

const TILE_ROWS := {"grass": 0, "stone": 1, "paving": 2, "deck": 3, "water": 4}
const VARIANTS := 8
const HOLD_REPEAT := 0.2

var map := {}
var actors := {}  ## id -> Actor
var self_id := 0

var _camera := Camera2D.new()
var _sorted := Node2D.new()
var _marker := Sprite2D.new()
var _hold := 0.0


func setup(data: Dictionary) -> void:
	map = data.map
	self_id = int(data.self_id)
	_build_ground()
	_marker.texture = load("res://assets/ui/move_marker.png")
	_marker.visible = false
	add_child(_marker)
	_sorted.y_sort_enabled = true
	add_child(_sorted)
	_build_objects()
	for e: Dictionary in data.entities:
		spawn(e)
	add_child(_camera)
	_camera.position = me().position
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
	if actors.has(id):
		actors[id].queue_free()
		actors.erase(id)


func move(data: Dictionary) -> void:
	var actor: Actor = actors.get(int(data.id))
	if actor:
		actor.follow(data.path, data.speed)


func _build_ground() -> void:
	var tiles := TileSet.new()
	tiles.tile_shape = TileSet.TILE_SHAPE_ISOMETRIC
	tiles.tile_layout = TileSet.TILE_LAYOUT_DIAMOND_DOWN
	tiles.tile_size = Vector2i(64, 32)
	var atlas := TileSetAtlasSource.new()
	atlas.texture = load("res://assets/world/terrain.png")
	atlas.texture_region_size = Vector2i(64, 32)
	for row in TILE_ROWS.size():
		for i in VARIANTS:
			atlas.create_tile(Vector2i(i, row))
	var source := tiles.add_source(atlas)
	var layer := TileMapLayer.new()
	layer.tile_set = tiles
	layer.position = Iso.to_screen(Vector2(0.5, 0.5)) - layer.map_to_local(Vector2i.ZERO)
	for y in int(map.height):
		var row: String = map.tiles[y]
		for x in int(map.width):
			var kind: String = map.legend[row[x]].tile
			layer.set_cell(Vector2i(x, y), source, Vector2i(hash(Vector2i(x, y)) % VARIANTS, TILE_ROWS[kind]))
	add_child(layer)


func _build_objects() -> void:
	var meta := Sprites.read_json("res://assets/world/objects.json")
	var light := _light_texture()
	for o: Dictionary in map.objects:
		var info: Dictionary = meta[o.type]
		var s := Sprite2D.new()
		s.texture = load("res://assets/world/%s.png" % o.type)
		s.centered = false
		s.offset = -Vector2(info.anchor[0], info.anchor[1])
		s.position = Iso.to_screen(Vector2(o.x, o.y))
		_sorted.add_child(s)
		for g: Array in info.glow:
			var glow := Sprite2D.new()
			glow.texture = light
			glow.position = Vector2(g[0], g[1])
			glow.scale = Vector2.ONE * float(g[2]) / 32.0
			glow.modulate = Color(Color.html(g[3]), 0.45)
			glow.material = _additive()
			s.add_child(glow)


func _light_texture() -> Texture2D:
	var t := GradientTexture2D.new()
	t.gradient = Gradient.new()
	t.gradient.set_color(0, Color.WHITE)
	t.gradient.set_color(1, Color(1, 1, 1, 0))
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	return t


func _additive() -> CanvasItemMaterial:
	var m := CanvasItemMaterial.new()
	m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	return m


func request_move(tile: Vector2) -> void:
	Net.send("move", {"x": tile.x, "y": tile.y})
	_marker.position = Iso.to_screen(tile)
	_marker.modulate.a = 1.0
	_marker.visible = true


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		_hold = HOLD_REPEAT
		request_move(Iso.to_tile(make_input_local(event).position))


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
	_marker.modulate.a = move_toward(_marker.modulate.a, 0.0, delta * 1.2)
	if me():
		_camera.position = me().position.round() + Vector2(0, -24)
