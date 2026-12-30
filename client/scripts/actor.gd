class_name Actor
extends Node2D
## A character in the world. It replays routes computed by the server.

const CATCH_UP := 10.0  ## how quickly small corrections are blended in

var tile := Vector2.ZERO
var info := {}

var _path: Array[Vector2] = []
var _speed := 4.0
var _dir := 0
var _error := Vector2.ZERO
var _sprite := AnimatedSprite2D.new()


func setup(entity: Dictionary, is_self: bool) -> void:
	info = entity
	_sprite.sprite_frames = Sprites.character(entity["class"], int(entity.appearance))
	_sprite.centered = false
	_sprite.offset = -Sprites.anchor()
	add_child(_sprite)
	var label := Label.new()
	label.text = "%s\nLv.%d" % [entity.name, int(entity.level)]
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", 10)
	label.add_theme_constant_override("outline_size", 4)
	label.add_theme_constant_override("line_spacing", -3)
	label.add_theme_color_override("font_outline_color", Color(0.05, 0.03, 0.06))
	label.add_theme_color_override("font_color", Color("6fc4ff") if is_self else Color.WHITE)
	label.size = Vector2(160, 28)
	label.position = Vector2(-80, -102)
	label.z_index = 10
	add_child(label)
	tile = Vector2(entity.x, entity.y)
	if entity.has("path"):
		follow(entity.path, entity.speed)
	_show()


## route[0] is the server's current position; any difference is smoothed away.
func follow(route: Array, speed: float) -> void:
	var points: Array[Vector2] = []
	for p: Array in route:
		points.append(Vector2(p[0], p[1]))
	_error = tile + _error - points[0]
	if _error.length() > 2.0:
		_error = Vector2.ZERO
	tile = points.pop_front()
	_path = points
	_speed = speed


func is_walking() -> bool:
	return not _path.is_empty()


func _draw() -> void:
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.5))
	draw_circle(Vector2.ZERO, 16.0, Color(0, 0, 0, 0.35))


func _process(delta: float) -> void:
	var left := _speed * delta
	while left > 0.0 and is_walking():
		var to := _path[0] - tile
		if to.length() > 0.001:
			_dir = Iso.facing(to)
		if to.length() <= left:
			left -= to.length()
			tile = _path.pop_front()
		else:
			tile += to.normalized() * left
			left = 0.0
	_error *= exp(-CATCH_UP * delta)
	_show()


func _show() -> void:
	position = Iso.to_screen(tile + _error)
	_sprite.play("%s_%d" % ["walk" if is_walking() else "idle", _dir])
