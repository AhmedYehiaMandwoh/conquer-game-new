class_name WarHouses
extends Node3D
## The houses of Bellfall after the war: doors that open and close, windows that break, stairs one walks up,
## and the yards, carts and barricades about them. war.gd owns one of these.

const A := "res://assets/war/"
const REACH := 2.4           ## how near a door is worked from
const SWING := 1.75          ## radians a leaf turns
const LEAP := 0.62           ## seconds a leap through a window takes

var war: Node3D              ## war.gd
var doors := []              ## {at, out, leaves, shut, busy, inv, size}
var windows := []            ## {at, n, wide, tall, state, node, body}
var spots := []              ## houses as [inverse transform, half width, half depth], where no grass grows
var leaping := -1.0
var may_leap := true
var _from := Vector3.ZERO
var _to := Vector3.ZERO
var _pane: Dictionary
var _mats := {}
var _glass: StandardMaterial3D
var _break: AudioStreamPlayer3D
var _creak: AudioStreamPlayer3D


func build() -> void:
	_glass = StandardMaterial3D.new()
	_glass.albedo_color = Color(0.72, 0.83, 0.82, 0.26)
	_glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_glass.cull_mode = BaseMaterial3D.CULL_DISABLED
	_glass.roughness = 0.05
	_glass.metallic_specular = 0.8
	_break = _voice("glass")
	_creak = _voice("door")
	var kinds := {}
	for k: String in war.war.kinds:
		kinds[k] = _load("house_" + k)
	for q: Array in war.war.homes:
		_house(kinds[q[0]], war.war.kinds[q[0]], Transform3D(Basis(Vector3.UP, q[4]), Vector3(q[1], q[2], q[3])), doors.size())
	_things()
	print("WAR houses %d, doors %d, windows %d" % [war.war.homes.size(), doors.size(), windows.size()])


func _voice(file: String) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = load(A + file + ".wav")
	p.bus = "Effects"
	p.unit_size = 12.0
	p.max_distance = 70.0                          ## a broken window is heard by whoever is near
	add_child(p)
	return p


func mat(name_: String) -> Material:
	var key := name_.trim_prefix("x_").trim_suffix("~")
	if key == "glass":
		return _glass
	if _mats.has(key):
		return _mats[key]
	var p: Dictionary = war.spec.get(key, {})
	if key in ["bronze", "paving"] or p.get("type", "") in ["leafy", "water"]:
		return war.mat(key)
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/war_ruin.gdshader")
	m.set_shader_parameter("noise_tex", war.noise)
	if p.get("type", "") == "photo":
		m.set_shader_parameter("is_photo", true)
		m.set_shader_parameter("diff", load("res://assets/tex/%s_diff_1k.jpg" % p.tex))
		m.set_shader_parameter("nor", load("res://assets/tex/%s_nor_gl_1k.jpg" % p.tex))
		m.set_shader_parameter("tint", Color(p.tint))
		m.set_shader_parameter("size", p.scale)
		m.set_shader_parameter("mixk", p.mix)
		m.set_shader_parameter("bright", p.bright)
		m.set_shader_parameter("bump", p.bump)
		m.set_shader_parameter("rough", p.rough if p.rough != null else 0.75)
	else:
		m.set_shader_parameter("tint", Color(p.get("color", "808080")))
		m.set_shader_parameter("rough", p.get("rough", 0.6))
		m.set_shader_parameter("metal", p.get("metal", 0.0))
		m.set_shader_parameter("emit", p.get("emit", 0.0))
	m.set_shader_parameter("bricks", key == "plaster")
	m.set_shader_parameter("torn", key.begins_with("cloth_"))
	_mats[key] = m
	return m


## Mesh, material and shape of every piece; panes come apart from the rest.
func _load(file: String) -> Dictionary:
	var root: Node = load(A + file + ".glb").instantiate()
	var out := {"parts": [], "panes": {}}
	for q: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var n: String = q.mesh.surface_get_material(0).resource_name.trim_prefix("x_")
		if q.name.begins_with("pane"):
			var i := int(q.name.trim_prefix("pane").get_slice("_", 0))
			if not out.panes.has(i):
				out.panes[i] = []
			out.panes[i].append([q.mesh, mat(n)])
			continue
		var s: ConcavePolygonShape3D = null
		if not n.ends_with("~") and not n.begins_with("cloth_") and n not in ["stone2", "glass", "gold", "lantern", "ember", "blue"]:
			s = q.mesh.create_trimesh_shape()
			s.backface_collision = true
		# what is too small to see from afar is not drawn there
		var far := 45.0 if n.ends_with("~") else 130.0 if n in ["lantern", "gold", "red", "wood", "stone2"] else 0.0
		out.parts.append([q.mesh, mat(n), s, far])
	root.free()
	return out


func _house(got: Dictionary, k: Dictionary, at: Transform3D, seed_: int) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 3
	body.collision_mask = 0
	for p: Array in got.parts:
		_fade(_show(p[0], p[1], at), p[3])
		if p[2]:
			var c := CollisionShape3D.new()
			c.shape = p[2]
			body.add_child(c)
	body.transform = at
	add_child(body)
	spots.append([at.affine_inverse(), k.size[0] / 2.0 + 0.4, k.size[1] / 2.0 + 0.4])
	for i in k.windows.size():
		var w: Dictionary = k.windows[i]
		var along := Vector3.RIGHT if w.along == "x" else Vector3.BACK
		var n := Vector3.BACK if w.along == "x" else Vector3.RIGHT
		var here := at * Transform3D(Basis(), _v(w.at))
		var one := {"at": here.origin, "n": at.basis * n, "along": at.basis * along, "wide": w.wide, "tall": w.tall, "state": w.state, "nodes": [], "body": null}
		if w.state != "open":
			for p: Array in got.panes.get(i, []):
				one.nodes.append(_fade(_show(p[0], p[1], here), 110.0))
			one.body = _solid(Vector3(w.wide, w.tall, 0.08) if w.along == "x" else Vector3(0.08, w.tall, w.wide), here, 1)
		windows.append(one)
	var r := RandomNumberGenerator.new()
	r.seed = seed_ + 5
	for d: Dictionary in k.doors:
		var one := {"at": at * _v(d.at), "inv": at.affine_inverse(), "basis": at.basis, "local": _v(d.at), "wide": d.wide, "out": d.out, "leaves": [], "shut": true, "busy": false}
		var half: float = d.wide / 2.0
		for side: float in [-1.0, 1.0]:
			var hinge := Node3D.new()
			hinge.transform = at * Transform3D(Basis(Vector3.UP, 0.0 if side < 0 else PI), _v(d.at) + Vector3(side * half, 0.02, 0))
			add_child(hinge)
			for p: Array in _load_door():
				var o := MeshInstance3D.new()
				o.mesh = p[0]
				o.material_override = p[1]
				o.scale = Vector3(half - 0.01, d.tall / 2.72, 1)
				_fade(o, 130.0)
				hinge.add_child(o)
			var b := _solid(Vector3(half - 0.02, d.tall, 0.09), Transform3D(Basis(), Vector3(half / 2.0, d.tall / 2.0, 0)), 3, hinge)
			one.leaves.append({"hinge": hinge, "rest": hinge.transform.basis, "side": side, "body": b})
		doors.append(one)
		if r.randf() < 0.35:
			_turn(one, 1.0)
			one.shut = false
	# a slope over the steps of the stair, and one before each door
	if k.stair:
		var s: Array = k.stair
		_slope([Vector3(s[0], 0.26, s[1] + 0.32), Vector3(s[0], 3.76, s[2] + 0.28), Vector3(s[0], 3.76, s[2] - 0.5)], 1.3, at)
	for z: float in [k.size[1] / 2.0, -k.size[1] / 2.0]:
		var e := signf(z)
		var x: float = 0.0 if e > 0 else k.back[0]
		var out := at * Vector3(x, 0, z + e * 2.2)      # down to the land before it, however low that lies
		var drop := clampf(war.high_at(out.x, out.z) - at.origin.y, -2.5, 0.2)
		_slope([Vector3(x, drop - 0.05, z + e * maxf(1.5, 0.5 - drop * 1.4)), Vector3(x, 0.255, z + e * 0.35), Vector3(x, 0.255, z - e * 0.3)], 1.9 if e > 0 else 1.4, at)


var _door := []
func _load_door() -> Array:
	if _door.is_empty():
		_door = _load("door").parts
	return _door


func _v(q: Array) -> Vector3:
	return Vector3(q[0], q[1], q[2])


func _show(m: Mesh, s: Material, at: Transform3D) -> MeshInstance3D:
	var o := MeshInstance3D.new()
	o.mesh = m
	o.material_override = s
	o.transform = at
	o.lod_bias = 2.0
	add_child(o)
	return o


func _fade(o: MeshInstance3D, far: float) -> MeshInstance3D:
	o.visibility_range_end = far
	if far > 0.0 and far < 60.0:
		o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return o


func _solid(size: Vector3, at: Transform3D, layer: int, under: Node3D = self) -> StaticBody3D:
	var b := StaticBody3D.new()
	b.collision_layer = layer
	b.collision_mask = 0
	var c := CollisionShape3D.new()
	c.shape = BoxShape3D.new()
	c.shape.size = size
	b.add_child(c)
	b.transform = at
	under.add_child(b)
	return b


func _slope(line: Array, wide: float, at: Transform3D) -> void:
	var w: Array[Vector3] = []
	for p: Vector3 in line:
		w.append(at * p)
	war._ramp(w, wide)


func _things() -> void:
	var by := {}
	for q: Array in war.war.things:
		var t := Transform3D(Basis(Vector3(q[4], q[7], q[10]), Vector3(q[5], q[8], q[11]), Vector3(q[6], q[9], q[12])), Vector3(q[1], q[2], q[3]))
		if not by.has(q[0]):
			by[q[0]] = []
		by[q[0]].append(t)
	for n: String in by:
		if n == "rope1":                             # climb.gd twists these itself, strand by strand
			continue
		var got := _load("thing_" + n)
		for t: Transform3D in by[n]:
			var body: StaticBody3D = null
			for p: Array in got.parts:
				var o := _show(p[0], p[1], t)
				var big: float = p[0].get_aabb().size.length()
				_fade(o, 60.0 if big < 4.0 else p[3])
				if p[2] and not n.begins_with("arrows") and n != "stool" and n != "jar" and not n.begins_with("line_over") and not n.begins_with("hang") and not n.begins_with("rope1"):
					if body == null:
						body = StaticBody3D.new()
						body.collision_layer = 3 if big > 4.0 else 1
						body.collision_mask = 0
						body.transform = t.orthonormalized()
						add_child(body)
					var c := CollisionShape3D.new()
					var s := t.basis.get_scale()
					if s.is_equal_approx(Vector3.ONE):
						c.shape = p[2]
					else:                            # a body may not be scaled: its faces are
						var f: PackedVector3Array = p[2].get_faces()
						for i in f.size():
							f[i] *= s
						c.shape = ConcavePolygonShape3D.new()
						c.shape.set_faces(f)
						c.shape.backface_collision = true
					body.add_child(c)


## Is this spot under a house's own floor?
func inside(x: float, z: float) -> bool:
	for s: Array in spots:
		var p: Vector3 = s[0] * Vector3(x, 0, z)
		if absf(p.x) < s[1] and absf(p.z) < s[2]:
			return true
	return false


# ---------------------------------------------------------------- doors
func near_door() -> Dictionary:
	var best := {}
	var least := REACH
	for d: Dictionary in doors:
		var q: Vector3 = d.at - war.me.position
		if absf(q.y) < 1.5 and Vector2(q.x, q.z).length() < least:
			least = Vector2(q.x, q.z).length()
			best = d
	return best


func _turn(d: Dictionary, k: float) -> void:
	for l: Dictionary in d.leaves:
		l.hinge.transform.basis = l.rest * Basis(Vector3.UP, l.side * d.out * SWING * k)


func work(d: Dictionary) -> void:
	if d.busy or d.is_empty():
		return
	if not d.shut:                                 # it does not shut on him
		var p: Vector3 = d.inv * war.me.position - d.local
		if absf(p.x) < d.wide / 2.0 + 0.4 and p.z * d.out > -0.5 and p.z * d.out < d.wide / 2.0 + 0.4:
			return
	d.busy = true
	for l: Dictionary in d.leaves:
		l.body.collision_layer = 0
	_creak.global_position = d.at
	_creak.play()
	var tw := create_tween()
	tw.tween_method(func(k: float) -> void: _turn(d, k), 0.0 if d.shut else 1.0, 1.0 if d.shut else 0.0, 0.55).set_trans(Tween.TRANS_SINE)
	await tw.finished
	d.shut = not d.shut
	for l: Dictionary in d.leaves:
		l.body.collision_layer = 3
	d.busy = false


# ---------------------------------------------------------------- windows
## The window he faces, near enough to go through.
func window_ahead(far := 1.5) -> Dictionary:
	var best := {}
	var me: Vector3 = war.me.position
	for w: Dictionary in windows:
		var q: Vector3 = w.at - me
		var sill: float = w.at.y - w.tall / 2.0 - me.y
		var off := absf(q.dot(w.along))
		if sill < -0.3 or sill > 1.9 or off > w.wide / 2.0 or absf(q.dot(w.n)) > far:
			continue
		var d := Vector3(q.x, 0, q.z)
		if (w.n * signf(q.dot(w.n))).dot(Vector3(sin(war.face), 0, cos(war.face))) < 0.5:
			continue
		if best.is_empty() or d.length() < Vector3(best.at.x - me.x, 0, best.at.z - me.z).length():
			best = w
	return best


func smash(w: Dictionary, way: Vector3) -> void:
	if w.is_empty() or w.state == "open":
		return
	var was: String = w.state
	w.state = "open"
	for o: Node in w.nodes:
		o.queue_free()
	w.nodes.clear()
	if w.body:
		w.body.queue_free()
		w.body = null
	_break.global_position = w.at
	_break.play()
	_teeth(w)
	_fly(w, way, 70 if was == "whole" else 25, _glass, 0.09)
	_fly(w, way, 14, mat("red"), 0.16)


func _teeth(w: Dictionary) -> void:
	var r := RandomNumberGenerator.new()
	r.randomize()
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var a: float = w.wide / 2.0
	var b: float = w.tall / 2.0
	var rim: Array[Vector2] = []
	for i in 6:
		rim.append(Vector2(lerpf(-a, a, i / 6.0), -b))
	for i in 6:
		rim.append(Vector2(a, lerpf(-b, b, i / 6.0)))
	for i in 6:
		rim.append(Vector2(lerpf(a, -a, i / 6.0), b))
	for i in 6:
		rim.append(Vector2(-a, lerpf(b, -b, i / 6.0)))
	for i in rim.size():
		if r.randf() < 0.75:
			var p := rim[i]
			var q := rim[(i + 1) % rim.size()]
			for v: Vector2 in [p, q, (p + q) / 2.0 * (1.0 - r.randf_range(0.08, 0.28))]:
				st.set_normal(w.n)
				st.add_vertex(w.along * v.x + Vector3.UP * v.y)
	_show(st.commit(), _glass, Transform3D(Basis(), w.at))


func _fly(w: Dictionary, way: Vector3, many: int, m: Material, size: float) -> void:
	var p := CPUParticles3D.new()
	var t := PrismMesh.new()
	t.size = Vector3(size, size * 1.5, 0.006 if m == _glass else 0.03)
	p.mesh = t
	p.material_override = m
	p.amount = many
	p.one_shot = true
	p.explosiveness = 0.95
	p.lifetime = 1.3
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = (w.along * w.wide / 2.0).abs() + Vector3.UP * w.tall / 2.0
	p.direction = way + Vector3(0, 0.25, 0)
	p.spread = 32.0
	p.initial_velocity_min = 1.5
	p.initial_velocity_max = 5.0
	p.angular_velocity_min = -500.0
	p.angular_velocity_max = 500.0
	p.angle_max = 360.0
	p.particle_flag_rotate_y = false
	p.scale_amount_min = 0.4
	p.scale_amount_max = 1.3
	p.gravity = Vector3(0, -11, 0)
	p.position = w.at
	add_child(p)
	p.emitting = true
	get_tree().create_timer(2.5).timeout.connect(p.queue_free)


## Where he would come out of it, or INF if something stands there.
func _room(w: Dictionary, way: Vector3, aside: float) -> Vector3:
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = CapsuleShape3D.new()
	q.shape.radius = 0.34
	q.shape.height = 2.0
	q.collision_mask = 1
	for far: float in [1.25, 0.85]:
		var p: Vector3 = w.at + w.along * aside + way * far
		p.y = w.at.y - w.tall / 2.0 - 0.3
		q.transform.origin = p + Vector3(0, 1.15, 0)
		if get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty():
			return p
	return Vector3.INF


## Is there a window to leap through, and room on its other side?
func can_leap() -> bool:
	var w := window_ahead()
	return not w.is_empty() and _room(w, w.n * signf((w.at - war.me.position).dot(w.n)), 0.0) != Vector3.INF


## Through the window he faces, glass and all. False if there is none, or no room beyond it.
func leap() -> bool:
	if leaping >= 0.0:
		return true
	if not may_leap:
		return false
	var w := window_ahead()
	if w.is_empty():
		return false
	var me: Vector3 = war.me.position
	var way: Vector3 = w.n * signf((w.at - me).dot(w.n))
	var aside := clampf((me - w.at).dot(w.along), -w.wide / 2.0 + 0.4, w.wide / 2.0 - 0.4)
	_from = me
	_to = _room(w, way, aside)
	if _to == Vector3.INF:
		return false
	_pane = w
	leaping = 0.0
	war.face = atan2(way.x, way.z)
	war.anim.play("jump", 0.1)
	return true


## One step of the leap; he dives flat through the opening and comes down on his feet.
func carry(dt: float) -> void:
	leaping += dt / LEAP
	var k := clampf(leaping, 0.0, 1.0)
	var mid: Vector3 = Vector3(_to.x, _pane.at.y - 1.1, _to.z) - _pane.n * (_to - _pane.at).dot(_pane.n)
	if k > 0.38:
		smash(_pane, (_to - _from).normalized())
	var at: Vector3 = _from.lerp(mid, k / 0.5) if k < 0.5 else mid.lerp(_to, (k - 0.5) / 0.5)
	at.y += sin(k * PI) * 0.12
	war.me.position = at
	var lean := sin(clampf(k * 1.1, 0.0, 1.0) * PI) * 1.25
	war.body.rotation = Vector3(lean, war.face, 0)
	war.body.position = Vector3(0, 1.1 - 1.1 * cos(lean), 0) - Vector3(sin(war.face), 0, cos(war.face)) * 1.1 * sin(lean)
	if leaping >= 1.0:
		leaping = -1.0
		war.body.position = Vector3.ZERO
		war.body.rotation = Vector3(0, war.face, 0)
		war.me.velocity = Vector3(sin(war.face), 0, cos(war.face)) * 4.0
