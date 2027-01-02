class_name WarCliff
extends Node3D
## The three steps of the waterfall: a face of stacked rock over the whole drop of the land, boulders at its foot and on its lip,
## foam and spray where the water strikes, and its roar. Our own shapes, reckoned here from the land itself. war.gd owns one.

const STEP := 0.22             ## metres between two points of the face
const REACH := 17.0            ## so far to each side of the water, where the land still drops

var war: Node3D
var faces := 0                 ## for the check
var stones: Array[StaticBody3D] = []
var fronts := []               ## of each fall: {mid, along, out, wide, ends}
var parts: Array[Node3D] = []     ## all that is seen
var _stone: ShaderMaterial
var _n := FastNoiseLite.new()
var _r := RandomNumberGenerator.new()


func build() -> void:
	_r.seed = 21
	_n.seed = 8
	_n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_n.frequency = 1.0
	_n.fractal_octaves = 3
	_stone = ShaderMaterial.new()
	_stone.shader = load("res://shaders/war_cliff.gdshader")
	_stone.set_shader_parameter("stone_tex", load("res://assets/tex/castle_wall_slates_diff_1k.jpg"))
	_stone.set_shader_parameter("stone_nor", load("res://assets/tex/castle_wall_slates_nor_gl_1k.jpg"))
	_stone.set_shader_parameter("noise_tex", war.noise)
	var t := Time.get_ticks_msec()
	for q: Array in war.war.falls:
		_fall(q)
	print("WAR cliffs in %d ms" % (Time.get_ticks_msec() - t))


static func _v(q: Array) -> Vector3:
	return Vector3(q[0], q[1], q[2])


func _hash(a: float, b: float, c: float) -> float:
	return fposmod(sin(a * 127.1 + b * 311.7 + c * 74.7) * 43758.5453, 1.0)


func _fall(q: Array) -> void:
	var a := _v(q[0])
	var b := _v(q[24 * 9])
	var along := Vector3(b.x - a.x, 0, b.z - a.z)
	var wide := along.length()
	along = along.normalized()
	var mid := (a + b) / 2.0
	var foot := _v(q[12 * 9 + 8])
	var out := along.cross(Vector3.UP)
	if out.dot(foot - mid) < 0.0:
		out = -out
	mid.y = 0.0
	var ends := [0.0, 0.0]                             # as far as the land drops here
	for k in 2:
		var s := wide / 2.0
		while s < wide / 2.0 + REACH:
			var p := mid + along * s * (1.0 if k else -1.0)
			if war.high_at(p.x - out.x * 1.7, p.z - out.z * 1.7) - war.high_at(p.x + out.x * 1.7, p.z + out.z * 1.7) < 1.5:
				break
			s += 0.5
		ends[k] = s + 0.8
	_face(mid, along, out, wide, ends)
	fronts.append({"mid": mid, "along": along, "out": out, "wide": wide, "ends": ends})
	_boulders(mid, along, out, wide, ends, foot.y)
	_foam(mid, along, out, wide, foot.y)
	_mist(mid, along, out, wide, foot.y, a.y - foot.y)
	_roar(mid + out * 1.4 + Vector3(0, foot.y + 1.0, 0), a.y - foot.y)


## Blocks laid on one another, each a little before or behind its neighbours, rounded where they meet.
func _blocks(s: float, y: float) -> float:
	var warp := _n.get_noise_2d(s * 0.16, y * 0.16) * 1.6
	var tall := 1.05
	var row := (y + warp) / tall
	var out := 0.0
	var sum := 0.0
	for i in 2:
		for j in 2:
			var r := floorf(row - 0.5) + i
			var long := 1.5 + 1.1 * _hash(r, 3.0, 1.0)
			var c := (s + warp * 0.5) / long + _hash(r, 1.0, 5.0)
			var k := floorf(c - 0.5) + j
			var near := 1.0 - smoothstep(0.42, 0.56, absf(row - r - 0.5))
			var side := 1.0 - smoothstep(0.44, 0.55, absf(c - k - 0.5))
			out += near * side * _hash(r, k, 2.0)
			sum += near * side
	return out / maxf(sum, 0.001) * clampf(sum * 1.6, 0.35, 1.0)      # the joints lie deeper


func _face(mid: Vector3, along: Vector3, out: Vector3, wide: float, ends: Array) -> void:
	var v := PackedVector3Array()
	var c := PackedColorArray()
	var f := PackedInt32Array()
	var cols := ceili((ends[0] + ends[1]) / STEP) + 1
	var rows := 52
	for i in cols:
		var s := lerpf(-ends[0], ends[1], i / (cols - 1.0))
		var p := mid + along * s
		var hi := -99.0
		for d: float in [0.9, 1.5]:
			hi = maxf(hi, war.high_at(p.x - out.x * d, p.z - out.z * d))
		var lo := 99.0
		for d: float in [1.3, 1.9, 2.6]:
			lo = minf(lo, war.high_at(p.x + out.x * d, p.z + out.z * d))
		var edge := minf(s + ends[0], ends[1] - s)
		var taper := smoothstep(0.0, 2.2, edge)            # it sinks into the hill at both ends
		var wet := 1.0 - smoothstep(wide / 2.0 - 0.3, wide / 2.0 + 2.4, absf(s))
		var crown := (0.10 + 0.55 * maxf(0.0, _n.get_noise_2d(s * 0.35, 40.0)) * (1.0 - wet)) * taper - 0.5 * (1.0 - taper)
		for j in rows:
			var y: float
			var far: float
			if j < 7:                                     # over the lip
				var t := j / 7.0
				y = hi + crown + 0.10 * _n.get_noise_2d(s * 0.9, t * 2.0) - (0.75 * (1.0 - t) * (1.0 - t))
				far = lerpf(-3.2, 0.15, t)
				if far < -0.4:                            # behind the lip it lies on the land, and goes under it at last
					var g := -99.0
					for e: float in [-0.5, 0.0, 0.5]:
						g = maxf(g, war.high_at(p.x + out.x * (far + e), p.z + out.z * (far + e)))
					y = minf(y + 0.5, g + 0.14 * taper + 0.08 * _n.get_noise_2d(s * 0.9, far) - (0.5 if j == 0 else 0.0))
				far += 0.45 * _blocks(s, hi) * t * (1.0 - wet * 0.8)
			else:
				var t := (j - 7) / float(rows - 8)
				y = lerpf(hi + crown - 0.06, lo - 0.8, t)
				var bulge := 0.25 + 0.75 * t                # a foot wider than its head
				far = 0.15 + bulge * (0.55 if wet > 0.5 else lerpf(1.0, 0.55, wet)) + _blocks(s, y) * lerpf(1.55, 0.3, wet) * minf(1.0, 0.45 + t * 3.0)
				far += _n.get_noise_2d(s * 1.3, y * 1.3) * 0.16
			far = lerpf(-0.6, far, taper)
			v.append(p + out * far + along * _n.get_noise_2d(s * 0.8 + 90.0, y * 0.8) * 0.18 + Vector3(0, y, 0))
			c.append(Color(wet, clampf((hi + 0.2 - y) / maxf(hi - lo, 0.5), 0.0, 1.0), 0, 1))
			if i and j:
				var k := i * rows + j
				f.append_array(PackedInt32Array([k - rows - 1, k - 1, k, k - rows - 1, k, k - rows]))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in v.size():
		st.set_color(c[i])
		st.add_vertex(v[i])
	for i in f:
		st.add_index(i)
	st.generate_normals()
	var turned := along.cross(Vector3.DOWN).dot(out) < 0.0      # its front must be the side he sees
	if turned:
		st.generate_normals(true)
	var m := st.commit()
	parts.append(war._show(m, _stone))
	var shape: ConcavePolygonShape3D = m.create_trimesh_shape()
	shape.backface_collision = true
	stones.append(war._body(shape, 3))
	faces += 1


## One boulder: a ball with flat sides struck off it, then weathered.
func _boulder(i: int) -> ArrayMesh:
	var cuts := []
	for j in 13:
		cuts.append([Vector3(_r.randfn(), _r.randfn() * 0.8, _r.randfn()).normalized(), _r.randf_range(0.72, 1.0)])
	var n := 30
	var m := 18
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in m + 1:
		for k in n + 1:
			var a := TAU * (k % n) / n
			var e := PI * (float(j) / m - 0.5)
			var d := Vector3(cos(a) * cos(e), sin(e), sin(a) * cos(e))
			var far := 1.12
			for c: Array in cuts:
				var w: float = d.dot(c[0])
				if w > 0.05:
					far = minf(far, c[1] / w)
			var at := d * (far + 0.07 * _n.get_noise_3d(d.x * 1.6 + i * 9.0, d.y * 1.6, d.z * 1.6) + 0.035 * _n.get_noise_3d(d.x * 6.0, d.y * 6.0 + i * 5.0, d.z * 6.0))
			st.set_smooth_group(0)
			st.add_vertex(at * Vector3(1.0, 0.78, 1.0))
	for j in m:
		for k in n:
			var q := j * (n + 1) + k
			for e: int in [q, q + 1, q + n + 2, q, q + n + 2, q + n + 1]:
				st.add_index(e)
	st.generate_normals()
	return st.commit()


func _boulders(mid: Vector3, along: Vector3, out: Vector3, wide: float, ends: Array, pool: float) -> void:
	var kinds := []
	var hulls := []
	for i in 4:
		kinds.append(_boulder(i))
		hulls.append(kinds[i].create_convex_shape(true, false).points)
	var spots := []                                    # {along, out, size}: a heap at each side of the water, fewer further off
	for side: float in [-1.0, 1.0]:
		for i in 7:
			spots.append([side * (wide / 2.0 - 1.0 + i * 0.75 + _r.randf() * 0.5), 1.9 + _r.randf() * (2.6 - i * 0.2), 1.25 - i * 0.10 + _r.randf() * 0.35])
		var s := wide / 2.0 + 5.0
		while s < ends[1 if side > 0.0 else 0] - 1.0:
			spots.append([side * s, 1.9 + _r.randf() * 0.9, 0.45 + _r.randf() * 0.65])
			s += 1.2 + _r.randf() * 1.6
	for i in 5:                                        # and some the water breaks on
		spots.append([(_r.randf() - 0.5) * wide * 0.75, 1.7 + _r.randf() * 0.8, 0.5 + _r.randf() * 0.4])
	for q: Array in spots:
		var p: Vector3 = mid + along * q[0] + out * q[1]
		var size: float = q[2]
		var y: float = war.high_at(p.x, p.z)
		if y < pool - 1.0:
			y = maxf(y, pool - size * 0.55)
		var t := Transform3D(Basis(Vector3(_r.randfn(0, 0.25), 1, _r.randfn(0, 0.25)).normalized(), _r.randf() * TAU).scaled(Vector3(size * _r.randf_range(0.9, 1.3), size, size)), Vector3(p.x, y + size * 0.12, p.z))
		var kind: int = _r.randi() % 4
		var o: MeshInstance3D = war._show(kinds[kind], _stone, t)
		o.set_instance_shader_parameter("loose", 1.0 - smoothstep(wide / 2.0, wide / 2.0 + 3.0, absf(q[0])))
		o.visibility_range_end = 160.0
		parts.append(o)
		var hull := ConvexPolygonShape3D.new()
		var pts := PackedVector3Array()
		for e: Vector3 in hulls[kind]:
			pts.append(t.basis * e)
		hull.points = pts
		stones.append(war._body(hull, 1, Transform3D(Basis(), t.origin)))


func _foam(mid: Vector3, along: Vector3, out: Vector3, wide: float, pool: float) -> void:
	var q := PlaneMesh.new()
	q.size = Vector2(wide + 2.5, 5.0)
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/war_foam.gdshader")
	m.set_shader_parameter("noise_tex", war.noise)
	m.render_priority = 1
	var o: MeshInstance3D = war._show(q, m, Transform3D(Basis(along, Vector3.UP, along.cross(Vector3.UP)), mid + out * 3.2 + Vector3(0, pool + 0.05, 0)))
	m.set_shader_parameter("turn", 1.0 if along.cross(Vector3.UP).dot(out) > 0.0 else -1.0)
	war._flat(o)
	parts.append(o)


func _mist(mid: Vector3, along: Vector3, out: Vector3, wide: float, pool: float, high: float) -> void:
	var p := GPUParticles3D.new()
	p.amount = 26
	p.lifetime = 3.2
	p.preprocess = 3.0
	p.fixed_fps = 30
	p.visibility_aabb = AABB(Vector3(-wide, -2, -5), Vector3(wide * 2.0, 9, 10))
	p.visibility_range_end = 120.0
	war._flat(p)
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(wide * 0.46, 0.1, 0.5)
	m.direction = Vector3(0, 1.0, 0.8 if along.cross(Vector3.UP).dot(out) > 0.0 else -0.8)
	m.spread = 25.0
	m.initial_velocity_min = 0.35
	m.initial_velocity_max = 0.5 + high * 0.09
	m.gravity = Vector3(0, -0.05, 0)
	m.scale_min = 0.7
	m.scale_max = 1.2
	var big := Curve.new()
	big.max_value = 6.0
	big.add_point(Vector2(0, 1.0))
	big.add_point(Vector2(1, 2.2 + high * 0.25))
	var bt := CurveTexture.new()
	bt.curve = big
	m.scale_curve = bt
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.2, 1.0])
	g.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 0.34), Color(1, 1, 1, 0)])
	var gt := GradientTexture1D.new()
	gt.gradient = g
	m.color_ramp = gt
	p.process_material = m
	var q := QuadMesh.new()
	var s := ShaderMaterial.new()
	s.shader = load("res://shaders/war_smoke.gdshader")
	s.set_shader_parameter("noise_tex", war.noise)
	s.set_shader_parameter("deep", Color(0.62, 0.74, 0.78))
	s.set_shader_parameter("lit", Color(0.93, 0.97, 0.98))
	s.render_priority = 2
	q.material = s
	p.draw_pass_1 = q
	p.transform = Transform3D(Basis(along, Vector3.UP, along.cross(Vector3.UP)), mid + out * 1.9 + Vector3(0, pool + 0.1, 0))
	war.add_child(p)
	parts.append(p)


func _roar(at: Vector3, high: float) -> void:
	var s: AudioStreamWAV = load("res://assets/war/falls.wav")
	s.loop_mode = AudioStreamWAV.LOOP_FORWARD
	s.loop_end = int(s.get_length() * s.mix_rate)
	var o := AudioStreamPlayer3D.new()
	o.stream = s
	o.bus = "Effects"
	o.unit_size = 3.0 + high * 0.5
	o.max_distance = 60.0
	o.pitch_scale = 1.25 - high * 0.04                # the higher it falls, the deeper it sounds
	o.position = at
	o.autoplay = true
	war.add_child(o)


func _front(at: Vector3) -> Dictionary:
	for f: Dictionary in fronts:
		var d: Vector3 = at - f.mid
		var s := d.dot(f.along)
		if s > -f.ends[0] - 2.0 and s < f.ends[1] + 2.0 and absf(d.dot(f.out)) < 5.0:
			return f
	return {}


## He stands among these rocks.
func holds(at: Vector3) -> bool:
	return not _front(at).is_empty()


## And wants to go away from them, not up them: only then may he be lifted out of a cleft.
func away(at: Vector3, to: Vector3) -> bool:
	var f := _front(at)
	return not f.is_empty() and to.dot(f.out) > 0.3
