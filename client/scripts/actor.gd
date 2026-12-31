class_name Actor
extends Node2D
## A character in the world. It replays routes computed by the server.

const HOLD := 0.16  ## the last pose of a blow waits this long for the next one, which the network may delay
const CATCH_UP := 10.0  ## how quickly small corrections are blended in
const TURN_SPEED := 14.0  ## radians per second
const STRIDE := 5.2  ## tiles per second at which feet do not slide, for models without measured strides
const TOWN_STRIDE := 0.9  ## the same for the short steps of townsfolk
const GAITS: Array[String] = ["walk", "brisk", "run"]  ## slow to fast; all start on the same foot
const EASE := 13.0  ## how quickly a change of speed is absorbed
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
var _look_in := 0.0  ## seconds until the next glance while standing still
var _slam_left := 0.0  ## seconds until the staff comes down
var _act_left := 0.0
var _flash := 0.0
var _bar_shown := 0.0  ## health as drawn, follows the real value smoothly
var _top := 0.0
var hovered := false:
	set(v):
		hovered = v
		_name_tag()

var _model := ""
var _flame: Flame
var world: Node  ## the world that drew him, for what a fall leaves on the ground
var _fallen := false  ## he is already down: a second notice must not restart the fall
var last_hit_by := 0  ## the player whose blow he last took, for the credit when he falls
var _air := 0.0  ## seconds left of a jump
var _air_time := 1.0
var _air_height := 0.0
var _stride := 0.0
var _mark: Sprite2D
var _was := Vector2.ZERO
var _act_time := 0.0
var _gait := "walk"
var _pace := 0.0  ## 0 walking .. 1 running, follows the gait smoothly
var _slip := Vector2.ZERO  ## speed still to be gained or lost after a change
var _seen := 0.0  ## speed on screen, tiles per second
var _drawn := Vector2.ZERO
var _combo := 0  ## which blow of the combo came last
var _swung := -100000
var reach := 0.0  ## how far his weapon reaches, as the server last said

signal stepped
signal landed


func setup(entity: Dictionary, is_self: bool) -> void:
	info = entity
	_bar_shown = float(entity.hp)
	for s: AnimatedSprite2D in [_shadow, _sprite]:
		s.centered = false
		add_child(s)
	_flame = Flame.new()
	_flame.source = _sprite
	add_child(_flame)
	dress(entity.get("helm", false))
	_shadow.transform = SHADOW
	_shadow.self_modulate = Color(0.02, 0.03, 0.08, 0.42)
	var dark := ShaderMaterial.new()
	dark.shader = preload("res://assets/shadow.gdshader")
	_shadow.material = dark
	_label = UiSkin.label("", 11, Color("7fd0ff") if is_self else Color("ffb8a0") if is_monster() else Color.WHITE)
	if is_npc() and entity.npc.title != "":
		_label.add_theme_color_override("font_color", Color("ffd97a"))
		var name_ := UiSkin.label(entity.name, 11)
		name_.name = "Name"
		name_.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		name_.add_theme_constant_override("outline_size", 6)
		name_.size = Vector2(300, 25)
		name_.position = Vector2(-150, -_top - 36)
		name_.z_index = 10
		add_child(name_)
	var label := _label
	_name_tag()
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_constant_override("outline_size", 6)
	label.add_theme_constant_override("line_spacing", -4)
	label.add_theme_color_override("font_outline_color", Color(0.05, 0.03, 0.06, 0.9))
	label.size = Vector2(300, 50)
	label.position = Vector2(-150, -_top - 62)
	label.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM if not is_npc() or entity.npc.title == "" else VERTICAL_ALIGNMENT_TOP
	label.z_index = 10
	add_child(label)
	tile = Vector2(entity.x, entity.y)
	_was = tile
	if is_npc():
		_heading = Iso.angle(Vector2(entity.npc.face[0], entity.npc.face[1]))
		_angle = _heading
		if entity.npc.role == "shop":
			mark("coin")
	_drawn = tile
	if entity.get("air_ms", 0) > 0 and entity.has("path"):
		leap(tile, Vector2(entity.path[-1][0], entity.path[-1][1]), entity.air_ms / 1000.0, entity.get("height", 0))
	elif entity.has("path"):
		follow(entity.path, entity.speed, entity.get("gait", "walk"))
	_sprite.play("idle_0")
	_sprite.frame = randi() % maxi(1, _sprite.sprite_frames.get_frame_count("idle_0"))  # a crowd should not breathe in step
	_show()


## route[0] is the server's current position; any difference is smoothed away.
func follow(route: Array, speed: float, gait := "walk") -> void:
	var points: Array[Vector2] = []
	for p: Array in route:
		points.append(Vector2(p[0], p[1]))
	_error = tile + _error - points[0]
	if _error.length() > 2.0:
		_error = Vector2.ZERO
	tile = points.pop_front()
	_path = points
	_speed = speed
	_gait = gait
	# start, speed up and slow down over a few steps instead of at once
	_slip = (_path[0] - tile).normalized() * (minf(_seen, 8.0) - speed) if is_walking() and gait != "jump" else Vector2.ZERO


## Chooses the model; a warrior's helmet is a model of its own.
func dress(helm: bool) -> void:
	info.helm = helm
	_model = info.monster if is_monster() else info.npc.model if is_npc() else Sprites.model(info["class"], int(info.appearance), helm, reach)
	for s: AnimatedSprite2D in [_shadow, _sprite]:
		var anim := s.animation
		s.sprite_frames = Sprites.character(_model)
		s.offset = -Sprites.anchor(_model)
		if s.sprite_frames.has_animation(anim):
			s.play(anim)
	_top = Sprites.tall(_model) * 97.0 + 34.0 if Sprites.tall(_model) > 0.0 else 205.0 * Sprites.scale_of(_model)
	_flame.model = _model
	# the server names the classes whose weapon burns, and in what colour: no class is special here
	var glow: Variant = Sprites.flame(String(info.get("class", "")))
	_flame.burning = glow != null
	if glow != null:
		_flame.tint = glow


func model() -> String:
	return _model


## Shows a sign above the head: "quest", "ask", "coin" or nothing.
func mark(kind: String) -> void:
	if _mark == null:
		_mark = Sprite2D.new()
		_mark.z_index = 11
		add_child(_mark)
	_mark.visible = kind != ""
	if kind != "":
		_mark.texture = load("res://assets/ui/skin/g_%s.png" % kind)
		_mark.position = Vector2(0, -_top - (100 if kind != "coin" else 84))


func is_npc() -> bool:
	return info.has("npc")


func is_player() -> bool:
	return not is_monster() and not is_npc()


func is_flying() -> bool:
	return _air > 0.0


## Leaps in an arc; the server already decided where it ends.
func leap(from: Vector2, to: Vector2, seconds: float, high := 0.0) -> void:
	follow([[from.x, from.y], [to.x, to.y]], maxf(0.1, from.distance_to(to)) / maxf(0.05, seconds), "jump")
	_air = seconds
	_air_time = maxf(0.05, seconds)
	_air_height = high if high > 0.0 else 46.0 + from.distance_to(to) * 13.0
	_act = ""


func face(at: Vector2) -> void:
	if at.distance_to(tile) > 0.05:
		_heading = Iso.angle(at - tile)


## Direction the sprite looks, as an angle in screen space.
func heading_on_screen() -> float:
	return atan2(cos(_angle) * 0.5, -sin(_angle))


func height() -> float:
	var u := clampf(1.0 - _air / _air_time, 0.0, 1.0)
	return _air_height * 4.0 * u * (1.0 - u) if _air > 0.0 else 0.0


func is_monster() -> bool:
	return info.has("monster")


func is_alive() -> bool:
	return int(info.hp) > 0


func _name_tag() -> void:
	if is_npc() and info.npc.title == "":
		_label.visible = hovered  # ordinary townsfolk stay anonymous until pointed at
	if is_monster() and info.monster == "training_dummy":
		_label.text = "\n" + info.name
		_label.add_theme_color_override("font_color", Color("f3dca0"))
		return
	if is_npc():
		_label.text = info.npc.title if info.npc.title != "" else info.name
	else:
		_label.text = "%s%s\nLv.%d" % ["[%s] " % info.guild if info.get("guild", "") != "" else "", info.name, int(info.level)]


func set_guild(name: String) -> void:
	info.guild = name
	_name_tag()


func set_health(hp: int, max_hp := 0, level := 0) -> void:
	info.hp = hp
	if max_hp > 0:
		info.max_hp = max_hp
	if level > 0:
		info.level = level
		_name_tag()
	# however the death arrived — a blow, a run of blows, a health update, a death notice — he falls
	if hp <= 0 and not _fallen and not is_npc():
		fall()
	elif hp > 0:
		if _fallen:
			_act = ""  # back on his feet: the death pose goes with the fall
		_fallen = false  # healed or brought back with the same id: he can fall and bleed again


## Plays a one-shot animation, squeezed to fit the time available.
func _perform(kind: String, limit := INF, fill := false) -> float:
	var frames := _sprite.sprite_frames
	if not frames.has_animation(kind + "_0"):
		return 0.0
	var length := frames.get_frame_count(kind + "_0") / frames.get_animation_speed(kind + "_0")
	_act = "attack" if kind.begins_with("attack") else kind
	_act_left = limit if fill else minf(length, limit)
	_act_time = 0.0
	_sprite.speed_scale = length / _act_left
	_sprite.play("%s_%d" % [kind, Iso.row(_angle)])
	_sprite.set_frame_and_progress(0, 0.0)
	return _act_left


## Looks around once. The art ships the frames or it does not: without them this does nothing.
func look() -> void:
	if _act == "" and is_alive() and not is_walking() and _sprite.sprite_frames.has_animation("look_0"):
		_perform("look")


## Swings at a target. Returns the seconds until the blow lands.
func swing(target: Actor, ms: float) -> float:
	_path.clear()
	if target != self:
		_heading = Iso.angle(target.tile - tile)
		_angle = _heading
	# blows that follow each other form a combo: cut, spin, leaping strike. Each lasts until
	# the next one is due, so the fighter never freezes between them.
	var now := Time.get_ticks_msec()
	_combo = (_combo + 1) % 3 if now - _swung < ms * 1.7 else 0
	_swung = now
	var kind := "attack%d" % (_combo + 1) if _combo > 0 else "attack"
	if not _sprite.sprite_frames.has_animation(kind + "_0"):
		return _perform("attack", ms / 1000.0 * 0.95) * 0.45
	var lands := _perform(kind, ms / 1000.0 * 0.98, true) * Sprites.hit(_model, kind)
	_act_left += HOLD
	return lands


## How far his weapon reaches. A staff that has grown is drawn longer, so the atlas changes with it.
func set_reach(r: float) -> void:
	if is_equal_approx(r, reach):
		return
	var was := _model
	reach = r
	dress(info.get("helm", false))
	if was != _model:
		_show()


## One sweep through everything in front. The atlas is the manifest: if it has no sweep of its own,
## the turn every staff already has stands in for it.
func cleave(seconds: float) -> float:
	_path.clear()
	var kind := "sweep" if _sprite.sprite_frames.has_animation("sweep_0") else "attack2"
	var length := _perform(kind, seconds, true)
	_combo = 1
	_swung = Time.get_ticks_msec()
	return length * 0.45


## The staff slam in two parts. The wind-up (rising onto the staff) fills the server's
## warning window, stretched to it; the drop starts early enough that its hit frame lands
## on the server's damage moment. Both paces come from the class manifest, and without the
## wind-up frames the whole warning plays the single slam animation as it did before.
func slam(seconds: float, damage_in := -1.0) -> void:
	_path.clear()
	var frames := _sprite.sprite_frames
	if not frames.has_animation("slam_0"):
		return
	var drop := frames.get_frame_count("slam_0") / frames.get_animation_speed("slam_0")
	if frames.has_animation("slam_windup_0") and damage_in >= 0.0:
		_perform("slam_windup", seconds, true)
		_slam_left = maxf(0.0, damage_in - Sprites.hit(_model, "slam") * drop)
		return
	_perform("slam", seconds, true)


## A full turn on the spot with the weapon out.
func spin(seconds: float) -> void:
	_path.clear()
	_perform("attack2", seconds, true)
	_combo = 1
	_swung = Time.get_ticks_msec()


func struck() -> void:
	if _fallen:
		return  # a hit on a body already down must not stand it up into the hit pose
	_flash = 1.0
	if _act == "" and not is_walking():
		_perform("hit")


func fall() -> void:
	if _fallen:
		return
	_fallen = true
	set_health(0)
	_path.clear()
	_act = ""
	_perform("death")
	_label.visible = false
	if world:
		world.died(self)  # the sound, and the credit when the blow was his
		world.bleed_soon(self)  # the mark is the world's, so a quick despawn cannot swallow it


## How long the fall animation runs, in seconds.
func death_seconds() -> float:
	var frames := _sprite.sprite_frames
	var name := "death_%d" % Iso.row(_angle)
	if frames == null or not frames.has_animation(name):
		return 1.0
	var speed := frames.get_animation_speed(name)
	return frames.get_frame_count(name) / (speed if speed > 0.0 else 1.0)


func contains(point: Vector2) -> bool:
	var half := Sprites.half(_model)
	return Rect2(position + Vector2(-half, -_top - height()), Vector2(half * 2.0, _top + 14)).has_point(point)


func chest() -> Vector2:
	return position + Vector2(0, -_top * 0.6 - height())


func _draw() -> void:
	if not is_alive():
		return
	var spot := (1.0 - 0.45 * minf(1.0, height() / 150.0)) * (1.0 if not is_monster() else Sprites.half(_model) / 46.0)
	draw_texture_rect(Flame.soft(), Rect2(Vector2(-40, -17) * spot, Vector2(80, 34) * spot), false, Color(0.02, 0.02, 0.05, 0.62 * spot))
	if hovered:
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.5))
		draw_arc(Vector2.ZERO, 46.0, 0, TAU, 40, Color("ff5a3c") if is_monster() else Color("ffd97a") if is_npc() else Color("8fd8ff"), 4.0, true)
		draw_set_transform(Vector2.ZERO)
	var hurt: bool = int(info.hp) < int(info.max_hp)
	if not is_npc() and (hurt or hovered):
		var at := Vector2(-44, -_top - 8 - height())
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
	_error = (_error + _slip * delta) * exp(-CATCH_UP * delta)
	_slip *= exp(-EASE * delta)
	_pace = move_toward(_pace, 1.0 if _gait == "run" else 0.0, delta * 4.5)
	if delta > 0.0:
		_seen = lerpf(_seen, (tile + _error).distance_to(_drawn) / delta, 1.0 - exp(-18.0 * delta))
	_drawn = tile + _error
	if _air > 0.0:
		_air -= delta
		if _air <= 0.0:
			landed.emit()
	elif is_walking():
		_stride += _speed * delta
		if _stride > 1.45:
			_stride = 0.0
			stepped.emit()
	_bar_shown = lerpf(_bar_shown, float(info.hp), 1.0 - exp(-12.0 * delta))
	_flash = move_toward(_flash, 0.0, delta * 5.0)
	_sprite.self_modulate = Color.WHITE.lerp(Color(2.2, 1.5, 1.4), _flash) if is_alive() else Color.WHITE
	if _slam_left > 0.0:
		_slam_left -= delta
		if _slam_left <= 0.0:
			_perform("slam")
	if _act == "" and is_alive() and not is_walking() and not is_npc():
		_look_in -= delta
		if _look_in <= 0.0:
			_look_in = randf_range(6.0, 14.0)
			look()
	if _act != "" and is_alive():
		_act_left -= delta
		_act_time += delta
		if _act_left <= 0.0 or (is_walking() and (_act != "attack" or _act_time > 0.2)):
			_act = ""
	queue_redraw()
	_angle = rotate_toward(_angle, _heading, TURN_SPEED * delta)
	_show()
	var up := height()
	var small := 1.0 - 0.4 * minf(1.0, up / 150.0)  # the higher, the smaller and fainter the shadow below
	_shadow.transform = Transform2D(SHADOW.x * small, SHADOW.y * small, Vector2.ZERO)
	_shadow.self_modulate.a = 0.42 * small * small
	_sprite.position.y = -up
	_label.position.y = -_top - 62 - up
	if _mark and _mark.visible and not String(_mark.texture.resource_path).ends_with("coin.png"):
		_mark.position.y = -_top - 96 + sin(Time.get_ticks_msec() * 0.004) * 5.0
	if is_alive():
		_flame.visible = true
		_flame.swinging = _act == "attack" and info["class"] not in ["mage", "archer"]
	else:
		_flame.visible = false


func _show() -> void:
	position = Iso.to_screen(tile + _error)
	if _air > 0.0 and _sprite.sprite_frames.has_animation("jump_0"):
		# the frame follows the airtime, not the clock: the first frames are the push off the ground,
		# the middle the top of the arc, the last the landing, however long the leap lasts
		var row := Iso.row(_angle)
		var name := "jump_%d" % row
		if _sprite.animation != name:
			_sprite.play(name)
		var frames := _sprite.sprite_frames.get_frame_count(name)
		_sprite.frame = mini(frames - 1, int(clampf(1.0 - _air / _air_time, 0.0, 1.0) * frames))
		_sprite.speed_scale = 0.0
		_shadow.animation = _sprite.animation
		_shadow.frame = _sprite.frame
		return
	if _act != "":
		_sprite.speed_scale = 1.0
		_shadow.animation = _sprite.animation
		_shadow.frame = _sprite.frame
		return
	var kind := "idle"
	_sprite.speed_scale = 1.0
	if is_walking():
		kind = GAITS[mini(int(_pace * 3.0), 2)] if _sprite.sprite_frames.has_animation("run_0") else "walk"
		var natural := Sprites.stride(_model, kind)
		if natural == 0.0:
			natural = TOWN_STRIDE if is_npc() else STRIDE
		_sprite.speed_scale = maxf(_seen, _speed * 0.25) / natural  # one step covers exactly the ground it crosses
	var anim := "%s_%d" % [kind, Iso.row(_angle)]
	if _sprite.animation != anim:
		# turning keeps the stride going instead of restarting it
		var was := String(_sprite.animation).get_slice("_", 0)
		var same := was == kind or (was in GAITS and kind in GAITS)
		var at := [_sprite.frame, _sprite.frame_progress]
		_sprite.play(anim)
		if same:
			_sprite.set_frame_and_progress(at[0], at[1])
	_shadow.animation = _sprite.animation
	_shadow.frame = _sprite.frame
