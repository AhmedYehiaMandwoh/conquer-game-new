class_name Actor
extends Node2D
## A character in the world. It replays routes computed by the server.

const CATCH_UP := 10.0  ## how quickly small corrections are blended in
const TURN_SPEED := 14.0  ## radians per second
const STRIDE := 5.2  ## tiles per second at which the running feet do not slide
const SHADOW := Transform2D(Vector2(1, 0), Vector2(-0.84, 0.285), Vector2.ZERO)  ## matches the sun baked into the ground

var tile := Vector2.ZERO
var info := {}

var _path: Array[Vector2] = []
var _speed := 4.0
var _angle := 0.0
var _heading := 0.0
var _error := Vector2.ZERO
var _sprite := AnimatedSprite2D.new()
var _shadow := AnimatedSprite2D.new()
var _label: Label
var _act := ""  ## one-shot animation that overrides walking and standing
var _act_left := 0.0
var _flash := 0.0
var _bar_shown := 0.0  ## health as drawn, follows the real value smoothly
var _top := 0.0
var hovered := false


func setup(entity: Dictionary, is_self: bool) -> void:
	info = entity
	var model: String = entity.monster if is_monster() else Sprites.model(entity["class"], int(entity.appearance))
	_top = 205.0 * Sprites.scale_of(model)
	_bar_shown = float(entity.hp)
	for s: AnimatedSprite2D in [_shadow, _sprite]:
		s.sprite_frames = Sprites.character(model)
		s.centered = false
		s.offset = -Sprites.anchor(model)
		add_child(s)
	_shadow.transform = SHADOW
	_shadow.self_modulate = Color(0.02, 0.03, 0.08, 0.42)
	var dark := ShaderMaterial.new()
	dark.shader = preload("res://assets/shadow.gdshader")
	_shadow.material = dark
	_label = UiSkin.label("", 11, Color("7fd0ff") if is_self else Color("ffb8a0") if is_monster() else Color.WHITE)
	var label := _label
	_name_tag()
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_constant_override("outline_size", 6)
	label.add_theme_constant_override("line_spacing", -4)
	label.add_theme_color_override("font_outline_color", Color(0.05, 0.03, 0.06, 0.9))
	label.size = Vector2(300, 50)
	label.position = Vector2(-150, -_top - 62)
	label.z_index = 10
	add_child(label)
	tile = Vector2(entity.x, entity.y)
	if entity.has("path"):
		follow(entity.path, entity.speed)
	_sprite.play("idle_0")
	_sprite.frame = randi() % 10  # a crowd should not breathe in step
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


func is_monster() -> bool:
	return info.has("monster")


func is_alive() -> bool:
	return int(info.hp) > 0


func _name_tag() -> void:
	_label.text = "%s\nLv.%d" % [info.name, int(info.level)]


func set_health(hp: int, max_hp := 0, level := 0) -> void:
	info.hp = hp
	if max_hp > 0:
		info.max_hp = max_hp
	if level > 0:
		info.level = level
		_name_tag()


## Plays a one-shot animation, squeezed to fit the time available.
func _perform(kind: String, limit := INF) -> float:
	var frames := _sprite.sprite_frames
	if not frames.has_animation(kind + "_0"):
		return 0.0
	var length := frames.get_frame_count(kind + "_0") / frames.get_animation_speed(kind + "_0")
	_act = kind
	_act_left = minf(length, limit)
	_sprite.speed_scale = length / _act_left
	_sprite.play("%s_%d" % [kind, Iso.row(_angle)])
	_sprite.set_frame_and_progress(0, 0.0)
	return _act_left


## Swings at a target. Returns the seconds until the blow lands.
func swing(target: Actor, ms: float) -> float:
	_path.clear()
	if target != self:
		_heading = Iso.angle(target.tile - tile)
		_angle = _heading
	return _perform("attack", ms / 1000.0 * 0.95) * 0.45


func struck() -> void:
	_flash = 1.0
	if _act == "" and not is_walking():
		_perform("hit")


func fall() -> void:
	set_health(0)
	_path.clear()
	_act = ""
	_perform("death")
	_label.visible = false


func contains(point: Vector2) -> bool:
	return Rect2(position + Vector2(-46, -_top), Vector2(92, _top + 14)).has_point(point)


func chest() -> Vector2:
	return position + Vector2(0, -_top * 0.6)


func _draw() -> void:
	if not is_alive():
		return
	if hovered:
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.5))
		draw_arc(Vector2.ZERO, 46.0, 0, TAU, 40, Color("ff5a3c") if is_monster() else Color("8fd8ff"), 4.0, true)
		draw_set_transform(Vector2.ZERO)
	var hurt: bool = int(info.hp) < int(info.max_hp)
	if hurt or hovered:
		var at := Vector2(-44, -_top - 8)
		draw_rect(Rect2(at - Vector2.ONE * 2, Vector2(92, 11)), Color(0.05, 0.02, 0.03, 0.85))
		draw_rect(Rect2(at, Vector2(88.0 * clampf(_bar_shown / float(info.max_hp), 0, 1), 7)), Color("d8402e") if is_monster() else Color("4fc04a"))


func is_walking() -> bool:
	return not _path.is_empty()


func _process(delta: float) -> void:
	var left := _speed * delta
	while left > 0.0 and is_walking():
		var to := _path[0] - tile
		if to.length() > 0.001:
			_heading = Iso.angle(to)
		if to.length() <= left:
			left -= to.length()
			tile = _path.pop_front()
		else:
			tile += to.normalized() * left
			left = 0.0
	_error *= exp(-CATCH_UP * delta)
	_bar_shown = lerpf(_bar_shown, float(info.hp), 1.0 - exp(-12.0 * delta))
	_flash = move_toward(_flash, 0.0, delta * 5.0)
	_sprite.self_modulate = Color.WHITE.lerp(Color(2.2, 1.5, 1.4), _flash) if is_alive() else Color.WHITE
	if _act != "" and is_alive():
		_act_left -= delta
		if _act_left <= 0.0 or (is_walking() and _act != "attack"):
			_act = ""
	queue_redraw()
	_angle = rotate_toward(_angle, _heading, TURN_SPEED * delta)
	_show()


func _show() -> void:
	position = Iso.to_screen(tile + _error)
	if _act != "":
		_shadow.animation = _sprite.animation
		_shadow.frame = _sprite.frame
		return
	var kind := "walk" if is_walking() else "idle"
	_sprite.speed_scale = _speed / STRIDE if is_walking() else 1.0
	var anim := "%s_%d" % [kind, Iso.row(_angle)]
	if _sprite.animation != anim:
		# turning keeps the stride going instead of restarting it
		var same := String(_sprite.animation).begins_with(kind)
		var at := [_sprite.frame, _sprite.frame_progress]
		_sprite.play(anim)
		if same:
			_sprite.set_frame_and_progress(at[0], at[1])
	_shadow.animation = _sprite.animation
	_shadow.frame = _sprite.frame
