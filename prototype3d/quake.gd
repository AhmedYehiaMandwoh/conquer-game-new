class_name Quake
extends Node3D
## The ground breaks where a great blow lands: clefts with fire in them, slabs that jut up and sink again, stones, dust, a flash and a boom.
## Looks and sound only. Quake.strike(parent, place, how far it reaches in metres).

const STAYS := 5.0             ## s the broken ground is seen


static func strike(parent: Node3D, at: Vector3, wide: float, noise := true) -> Quake:
	var q := Quake.new()
	q.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	parent.add_child(q)
	q.global_position = at
	q._break(wide, noise)
	return q


func _break(wide: float, noise: bool) -> void:
	var up := Vector3.UP
	var hit := _floor(global_position)
	if not hit.is_empty():
		global_position = hit.position
		up = hit.normal
	var d := Decal.new()
	d.texture_albedo = load("res://assets/quake/crack.png")
	d.texture_emission = load("res://assets/quake/ember.png")
	d.size = Vector3(wide * 2.0, 0.6, wide * 2.0)
	d.emission_energy = 7.0
	d.cull_mask = 1
	d.normal_fade = 0.85                               # only what lies flat is cracked, or it runs down every side like a curtain
	d.upper_fade = 0.1
	d.lower_fade = 0.1
	d.basis = Basis(Quaternion(Vector3.UP, up)) * Basis(Vector3.UP, randf() * TAU)
	add_child(d)
	d.scale = Vector3(0.35, 1, 0.35)
	var t := create_tween()
	t.tween_property(d, "scale", Vector3.ONE, 0.12).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_EXPO)
	var g := create_tween()
	g.tween_property(d, "emission_energy", 1.6, 0.9).set_ease(Tween.EASE_OUT)
	g.tween_property(d, "emission_energy", 0.0, 2.2)
	var a := create_tween()
	a.tween_interval(STAYS - 1.5)
	a.tween_property(d, "modulate:a", 0.0, 1.5)
	a.tween_callback(queue_free)
	_slabs(wide)
	_stones(wide)
	_dust(wide)
	var l := OmniLight3D.new()
	l.light_color = Color(1.0, 0.62, 0.3)
	l.omni_range = wide * 2.0
	l.light_energy = 6.0
	l.position.y = 0.9
	add_child(l)
	var f := create_tween()
	f.tween_property(l, "light_energy", 0.0, 0.55).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	f.tween_callback(l.queue_free)
	if noise:
		var s := AudioStreamPlayer3D.new()
		s.stream = load("res://assets/quake/quake.wav")
		s.bus = "Effects"
		s.unit_size = 14.0
		s.pitch_scale = clampf(5.0 / wide, 0.8, 1.15) * randf_range(0.96, 1.04)
		add_child(s)
		s.play()


func _floor(at: Vector3) -> Dictionary:
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3(0, 0.8, 0), at + Vector3(0, -1.2, 0), 1))


func _rock(seed_: int) -> ArrayMesh:
	var r := RandomNumberGenerator.new()
	r.seed = seed_
	var b := SphereMesh.new()
	b.radial_segments = 6
	b.rings = 2
	var s := SurfaceTool.new()
	s.begin(Mesh.PRIMITIVE_TRIANGLES)
	s.set_smooth_group(-1)
	var far := {}
	for v in b.get_faces():
		var k := Vector3i(v * 1000.0)
		if not far.has(k):
			far[k] = v * r.randf_range(0.7, 1.25)
		s.add_vertex(far[k])
	s.generate_normals()
	return s.commit()


func _stone() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.36, 0.34, 0.32)
	m.roughness = 0.95
	return m


## Plates of the ground tip up round the blow, hang a moment, and sink.
func _slabs(wide: float) -> void:
	var m := _stone()
	var n := int(7 + wide * 2.2)
	for i in n:
		var a := TAU * (i + randf_range(-0.3, 0.3)) / n
		var far := wide * randf_range(0.30, 0.68)
		var out := Vector3(cos(a), 0, sin(a))
		var at := _floor(global_position + out * far)
		if at.is_empty() or at.normal.y < 0.7:
			continue
		var o := MeshInstance3D.new()
		o.mesh = _rock(i * 7 + 1)
		o.material_override = m
		add_child(o)
		var big := randf_range(0.5, 1.0) * (0.45 + wide * 0.07)
		o.basis = Basis(Vector3.UP.cross(out).normalized(), randf_range(0.35, 0.8)) * Basis(Vector3.UP, randf() * TAU).scaled(Vector3(big, big * 0.55, big * 0.75))
		var high: Vector3 = at.position - global_position + Vector3(0, big * 0.06, 0)
		o.position = high - Vector3(0, big * 0.9, 0)
		var t := create_tween()
		t.tween_interval(far / wide * 0.10)
		t.tween_property(o, "position", high, 0.09).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_BACK)
		t.tween_interval(randf_range(1.6, 2.6))
		t.tween_property(o, "position", high - Vector3(0, big, 0), 0.9).set_ease(Tween.EASE_IN)
		t.tween_callback(o.queue_free)


func _stones(wide: float) -> void:
	for i in 2:
		var p := CPUParticles3D.new()
		p.amount = int([14.0, 26.0][i] * (0.6 + wide * 0.12))
		p.one_shot = true
		p.explosiveness = 1.0
		p.lifetime = 1.3
		p.mesh = _rock(90 + i)
		p.material_override = _stone()
		p.emission_shape = CPUParticles3D.EMISSION_SHAPE_RING
		p.emission_ring_axis = Vector3.UP
		p.emission_ring_radius = wide * 0.45
		p.emission_ring_inner_radius = 0.2
		p.emission_ring_height = 0.1
		p.direction = Vector3.UP
		p.spread = 38.0
		p.initial_velocity_min = 3.0
		p.initial_velocity_max = 5.0 + wide * 0.7
		p.gravity = Vector3(0, -15, 0)
		p.angular_velocity_min = -400.0
		p.angular_velocity_max = 400.0
		p.angle_max = 360.0
		p.scale_amount_min = [0.12, 0.04][i]
		p.scale_amount_max = [0.30, 0.11][i]
		add_child(p)
		p.emitting = true


func _dust(wide: float) -> void:
	var p := CPUParticles3D.new()
	p.amount = int(16 + wide * 6.0)
	p.one_shot = true
	p.explosiveness = 0.95
	p.lifetime = 1.5
	var q := QuadMesh.new()
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/dust.gdshader")
	m.set_shader_parameter("noise", load("res://assets/fire/noise.png"))
	q.material = m
	p.mesh = q
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_RING
	p.emission_ring_axis = Vector3.UP
	p.emission_ring_radius = wide * 0.5
	p.emission_ring_inner_radius = wide * 0.2
	p.emission_ring_height = 0.2
	p.direction = Vector3.UP
	p.spread = 70.0
	p.gravity = Vector3(0, 0.5, 0)
	p.initial_velocity_min = 0.6
	p.initial_velocity_max = 2.4
	p.radial_accel_min = 1.0
	p.radial_accel_max = 2.5
	p.damping_min = 1.0
	p.damping_max = 2.0
	p.scale_amount_min = 0.9
	p.scale_amount_max = 1.2 + wide * 0.25
	var s := Curve.new()
	s.add_point(Vector2(0, 0.35))
	s.add_point(Vector2(0.3, 0.8))
	s.add_point(Vector2(1, 1))
	p.scale_amount_curve = s
	var g := Gradient.new()
	g.colors = PackedColorArray([Color(0, 1, 0), Color(1, 1, 0)])
	p.color_ramp = g
	var k := Gradient.new()
	k.colors = PackedColorArray([Color(1, 0, 0), Color(1, 1, 0)])
	p.color_initial_ramp = k
	add_child(p)
	p.emitting = true
