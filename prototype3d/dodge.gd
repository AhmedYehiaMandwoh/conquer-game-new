class_name Dodge
extends Node
## There is no blocking in this game. He gets out of the way: a quick slip to the left or right, a roll forwards or backwards, a dive
## when he runs, up to three of them in one go. Most of a move no blow can touch him.
## Our own: whoever slips away at the very last moment takes the wind of the blow with him, and his next blow lets it loose.
## Another: to strike while rolling brings him up with a sweep all round. Numbers: data/dodge.json. Until the server decides a fight,
## struck() stands in for it.

var main: Node3D
var say: Dictionary               ## the numbers
var on := ""                      ## the move he is in the middle of
var t := 0.0
var length := 0.0
var way := Vector3.ZERO
var turned := 0.0                 ## where he looks meanwhile
var count := 0
var tired := 0.0
var wind := 0.0                   ## seconds the borrowed wind still holds
var after := false                ## he strikes as he comes up
var escaped := 0                  ## for the check
var wounds := 0
var _next := Vector2.INF


func _init() -> void:
	say = JSON.parse_string(FileAccess.get_file_as_string("res://data/dodge.json"))


## The keys he holds: x to the right, y ahead.
func press(keys: Vector2, running: bool) -> void:
	if on != "":
		if t > length * say.link_from and count < int(say.chain):
			_next = keys
		return
	if tired > 0.0 or main.hero == null or main.high or not main.me.is_on_floor():
		return
	if main.busy() and not (main._act.begins_with("attack") or main._act in ["jab", "sweep"]):
		return                                     # in the water, on a rope, in the middle of a leap: no
	count = 0
	_go(keys, running)


func _go(keys: Vector2, running: bool) -> void:
	var again := count > 0
	var fwd := Vector3(sin(main.yaw), 0, cos(main.yaw))
	var right := Vector3(-fwd.z, 0, fwd.x)
	if main.stance:
		main.set_stance(0)
		if main.stance:
			return                                 # no room above him
	count += 1
	_next = Vector2.INF
	after = false
	if absf(keys.x) > absf(keys.y) + 0.1 and not again:
		on = "slipr" if keys.x > 0.0 else "slipl"
		way = right * signf(keys.x)
		turned = main.yaw
	elif keys.y > 0.1 or absf(keys.x) > 0.1:       # the second to one side is a roll that way
		on = "dive" if running and not again else "roll"
		way = (fwd * keys.y + right * keys.x).normalized()
		turned = atan2(way.x, way.z)
	else:
		on = "rollback"
		way = -fwd
		turned = main.yaw
	t = 0.0
	length = main.anim.get_animation(on).length
	main.path.clear()
	main._blow += 1                                # the blow he was in the middle of does not land
	main._act = on
	main.anim.speed_scale = 1.0
	if main.anim.current_animation == on:
		main.anim.seek(0.0)
	main.anim.play(on, 0.05)
	Sound.any("swing", 0.0, -11.0)
	if on in ["roll", "rollback", "dive"]:
		Sound.play("step_grass", 0.0, -5.0)


## How fast he goes now; main moves him.
func step(dt: float) -> Vector3:
	tired = maxf(0.0, tired - dt)
	wind = maxf(0.0, wind - dt)
	if wind > 0.0 and main.hero:
		main.hero.fight = maxf(main.hero.fight, 1.0)
	if on == "":
		return Vector3.ZERO
	if main._act != on and not (main._act == "" and t > length * 0.8):                            # something else took hold of him
		_end()
		return Vector3.ZERO
	t += dt
	main.face = lerp_angle(main.face, turned, 1.0 - exp(-dt * 24.0))
	if _next != Vector2.INF and t > length * say.link_at:
		_go(_next, false)
	elif t >= length:
		var up := after
		main._act = ""
		_end()
		if up:
			main.rising()
		return Vector3.ZERO
	return way * float(say.moves[on]) / length * (1.55 - 1.1 * t / length)


func _end() -> void:
	on = ""
	after = false
	tired = say.rest_s * (1.0 if count >= int(say.chain) else 0.25)
	count = 0


func safe() -> bool:
	return on != "" and t >= length * say.safe_from and t <= length * say.safe_to


## Somebody's blow reaches him. True if it hurt.
func struck(n: float, from: Vector3) -> bool:
	if safe():
		escaped += 1
		if t <= say.last_moment_s:
			_borrow(from)
		return false
	wounds += 1
	if main.has_method("wound"):
		main.wound(n)
	return true


func _borrow(_from: Vector3) -> void:
	wind = say.wind_s
	Sound.play("buff", 0.0, -4.0)
	gust(1.5, 16)
	main.shake(0.5)


## What the borrowed wind adds to this blow; it is spent with it.
func spend() -> float:
	if wind <= 0.0:
		return 1.0
	wind = 0.0
	gust(say.wind_ring, 26)
	Sound.play("leap", 0.0, 0.0)
	return say.wind_power


## Feathers and a turning ring of air.
func gust(r: float, n: int) -> void:
	main._ring(r, Color(0.62, 0.86, 1.0))
	var p := CPUParticles3D.new()
	p.amount = n
	p.one_shot = true
	p.explosiveness = 0.9
	p.lifetime = 1.3
	p.mesh = _feather()
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = 0.45
	p.direction = Vector3.UP
	p.spread = 80.0
	p.initial_velocity_min = r * 0.9
	p.initial_velocity_max = r * 1.9
	p.tangential_accel_min = 5.0
	p.tangential_accel_max = 9.0
	p.damping_min = 2.0
	p.damping_max = 3.5
	p.gravity = Vector3(0, -1.6, 0)
	p.particle_flag_rotate_y = false
	p.angle_min = -180.0
	p.angle_max = 180.0
	p.angular_velocity_min = -240.0
	p.angular_velocity_max = 240.0
	p.scale_amount_min = 1.1
	p.scale_amount_max = 2.0
	var c := Curve.new()
	c.add_point(Vector2(0, 1))
	c.add_point(Vector2(0.7, 0.9))
	c.add_point(Vector2(1, 0))
	p.scale_amount_curve = c
	p.position = main.me.position + Vector3(0, 1.0, 0)
	main.add_child(p)
	p.emitting = true
	p.finished.connect(p.queue_free)


static var _plume: ArrayMesh

static func _feather() -> ArrayMesh:
	if _plume:
		return _plume
	var s := SurfaceTool.new()
	s.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side in [-1.0, 1.0]:
		for i in 6:
			var a := i / 6.0
			var b := (i + 1) / 6.0
			var wa := 0.035 * sin(PI * pow(a, 0.7))
			var wb := 0.035 * sin(PI * pow(b, 0.7))
			var bend := func(q: float) -> float: return 0.05 * q * q
			var pts := [Vector3(0, a * 0.24, bend.call(a)), Vector3(side * wa, a * 0.24 - 0.02, bend.call(a) + 0.008), Vector3(0, b * 0.24, bend.call(b)), Vector3(side * wb, b * 0.24 - 0.02, bend.call(b) + 0.008)]
			for k in [0, 1, 2, 2, 1, 3]:
				s.set_color(Color(0.93, 0.90, 0.82) if i % 2 == 0 else Color(0.50, 0.36, 0.22))
				s.add_vertex(pts[k])
	s.generate_normals()
	_plume = s.commit()
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.roughness = 0.9
	_plume.surface_set_material(0, m)
	return _plume


# ---------------------------------------------------------------- the training dummies answer
var _lean := {}        ## dummy -> [axis, tilt, spin]
var _busy := {}


## Sets a dummy as its tilt and its spin say.
func pose(a: Actor, axis: Vector3, tilt: float, spin := INF) -> void:
	var q: Array = _lean.get(a, [Vector3.RIGHT, 0.0, 0.0])
	_lean[a] = [axis if axis != Vector3.ZERO else q[0], tilt if tilt != INF else q[1], spin if spin != INF else q[2]]
	a.node.basis = Basis(_lean[a][0], _lean[a][1]) * Basis(Vector3.UP, _lean[a][2])


## Struck, it winds itself up, creaks, and lets its arm fly round. So he learns when to slip away.
func answer(a: Actor) -> void:
	var now := Time.get_ticks_msec() / 1000.0
	var d: Dictionary = say.dummy
	if now < float(_busy.get(a, 0.0)) or not a.is_alive():
		return
	_busy[a] = now + d.every_s
	var tw := a.node.create_tween()
	tw.tween_interval(d.wait_s)
	tw.tween_callback(Sound.any.bind("wood", 0.0, -8.0))
	tw.tween_method(func(v: float) -> void: pose(a, Vector3.ZERO, INF, v), 0.0, -1.3, d.warn_s).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.tween_callback(Sound.any.bind("swing", 0.0, -2.0))
	tw.tween_method(func(v: float) -> void: pose(a, Vector3.ZERO, INF, v), -1.3, 1.2, 0.12)
	tw.tween_callback(func() -> void:
		if a.is_alive() and a.node.position.distance_to(main.me.position) < float(d.reach):
			struck(d.hurts, a.node.position))
	tw.tween_method(func(v: float) -> void: pose(a, Vector3.ZERO, INF, v), 1.2, TAU, 0.45).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.tween_callback(func() -> void: pose(a, Vector3.ZERO, INF, 0.0))
