class_name WarCourt
extends Node3D
## The Chiming Court: a bowl of stone steps where the founders tuned the great bell before it was hung. A bronze fork as high as a
## tower stands in its middle, a broken gallery runs round it on pillars, and slabs of green stone hang under the gallery: whoever
## strikes one is heard far off, each in its own note. All reckoned here; no file holds its shape. war.gd owns one of these.
## The land under it, its trees and its roads come from tools/war_wider.py, which must agree about MID, LEVEL and the bowl.

const MID := Vector2(312, 126)
const LEVEL := 16.0              ## the land about it
const FLOOR := 10.0              ## the bottom of the bowl
const TIERS := 5
const RISE := 1.2
const TREAD := 3.0
const PIT := 12.0                ## the bottom's radius; the steps begin there
const HIGH := 22.6               ## the gallery's floor
const INNER := 28.2
const OUTER := 32.0
const BAYS := 24                 ## of the gallery, a pillar between each two
const FALLEN := [3, 10, 11, 20]  ## the bays that came down
const STAIRS := [67.5, 232.5]    ## degrees, where one walks up from outside
const WAYS := [22.5, 112.5, 202.5, 292.5]                ## the stairs into the bowl, each between two pillars
const ROPES := [142.5, 322.5]
const GONE := [[1, 2, 32, 58], [3, 4, 212, 232], [0, 1, 304, 324], [4, 4, 78, 92]]      ## steps the war broke: from, to, and the degrees between
const NOTES := [1.0, 1.125, 1.25, 1.5, 1.667, 2.0]          ## five tones and the octave: any two of them agree

var war: Node3D
var chimes := []                 ## {pivot, at, note, swing, speed, axis}
var rung := 0                    ## for the check
var fork_at := Vector3.ZERO
var _by := {}                    ## material -> SurfaceTool
var _solid := PackedVector3Array()
var _voice: AudioStreamPlayer3D
var _hum: AudioStreamPlayer3D
var _r := RandomNumberGenerator.new()


func build() -> void:
	var t := Time.get_ticks_msec()
	_r.seed = 9
	_bowl()
	_gallery()
	_fork()
	for k: String in _by:
		var s: SurfaceTool = _by[k]
		s.index()
		var o := MeshInstance3D.new()
		o.mesh = s.commit()
		o.material_override = war.houses.mat(k) if k != "bronze" else war.mats.bronze
		add_child(o)
	var c := ConcavePolygonShape3D.new()
	c.set_faces(_solid)
	c.backface_collision = true
	war._body(c, 3)
	_by.clear()
	_solid = PackedVector3Array()
	_chimes()
	_lamps()
	_voice = _sound("chime", 26.0, 150.0)
	_hum = _sound("fork", 34.0, 220.0)
	print("WAR court in %d ms" % (Time.get_ticks_msec() - t))


func _sound(file: String, near: float, far: float) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = load("res://assets/war/%s.wav" % file)
	p.bus = "Effects"
	p.unit_size = near
	p.max_distance = far
	p.max_polyphony = 6
	add_child(p)
	return p


## A place by its angle and its distance from the middle, counted as the land's own are.
static func at(deg: float, r: float, y := 0.0) -> Vector3:
	return Vector3(MID.x + r * cos(deg_to_rad(deg)), y, MID.y - r * sin(deg_to_rad(deg)))


static func _broken(tier: int, deg: float) -> bool:
	for g: Array in GONE:
		if tier >= g[0] and tier <= g[1] and deg > g[2] and deg < g[3]:
			return true
	return false


## The stone one would stand on at a place, or -99 where the court has none. The gallery is not counted.
func floor_at(x: float, z: float) -> float:
	var d := Vector2(x, z) - MID
	var r := d.length()
	if r > 35.0:
		return -99.0
	if r > PIT + TIERS * TREAD:
		return LEVEL + 0.06
	if r < PIT:
		return FLOOR + (0.6 if r < 3.6 else 0.06)
	var tier := int((r - PIT) / TREAD)
	return -99.0 if _broken(tier, fposmod(rad_to_deg(atan2(-d.y, d.x)), 360.0)) else FLOOR + RISE * (tier + 1) + 0.06


## Where things lie in it, besides what lies about on the land.
func nooks() -> Array[Vector3]:
	var out: Array[Vector3] = []
	for i in 12:
		out.append(at(12.0 + 30.0 * i, 13.9 + TREAD * (i % TIERS)) + Vector3(0, floor_at(at(12.0 + 30.0 * i, 13.9 + TREAD * (i % TIERS)).x, at(12.0 + 30.0 * i, 13.9 + TREAD * (i % TIERS)).z), 0))
	for i in BAYS:
		if i % 2 == 0 and i not in FALLEN:
			out.append(at(15.0 * i + 7.5, 30.1, HIGH + 0.06))
	return out.filter(func(p: Vector3) -> bool: return p.y > 0.0)


# ---------------------------------------------------------------- stone by stone
func _tool(m: String) -> SurfaceTool:
	if not _by.has(m):
		var s := SurfaceTool.new()
		s.begin(Mesh.PRIMITIVE_TRIANGLES)
		_by[m] = s
	return _by[m]


## Four corners in a ring, seen from where `out` points.
func _quad(m: String, a: Vector3, b: Vector3, c: Vector3, d: Vector3, out: Vector3, solid := true) -> void:
	var n := (c - a).cross(b - a)
	if n.length() < 1e-6:
		n = (d - a).cross(c - a)
	if n.length() < 1e-6:
		return
	n = n.normalized()
	if n.dot(out) < 0.0:
		n = -n
		var q := b
		b = d
		d = q
	var s := _tool(m)
	for p: Vector3 in [a, b, c, a, c, d]:
		s.set_normal(n)
		s.set_uv(Vector2(p.x + p.z, p.y))
		s.add_vertex(p)
		if solid:
			_solid.append(p)


## A box that may be turned any way, its upper edges worn off.
func _block(m: String, t: Transform3D, size: Vector3, worn := 0.05, solid := true) -> void:
	var h := size / 2.0
	var e := minf(worn, minf(h.x, minf(h.y, h.z)) * 0.6)
	var low := [Vector3(-h.x, -h.y, -h.z), Vector3(h.x, -h.y, -h.z), Vector3(h.x, -h.y, h.z), Vector3(-h.x, -h.y, h.z)]
	var mid := low.map(func(p: Vector3) -> Vector3: return Vector3(p.x, h.y - e, p.z))
	var top := low.map(func(p: Vector3) -> Vector3: return Vector3(p.x - signf(p.x) * e, h.y, p.z - signf(p.z) * e))
	for i in 4:
		var j := (i + 1) % 4
		var o: Vector3 = t.basis * ((low[i] + low[j]) / 2.0 + Vector3(0, h.y, 0))
		_quad(m, t * low[i], t * low[j], t * mid[j], t * mid[i], o, solid)
		_quad(m, t * mid[i], t * mid[j], t * top[j], t * top[i], o + t.basis.y, solid)
	_quad(m, t * top[0], t * top[1], t * top[2], t * top[3], t.basis.y, solid)
	_quad(m, t * low[0], t * low[1], t * low[2], t * low[3], -t.basis.y, solid)


## A piece of a ring: between two angles and two radii, round as the ring is, its inner upper edge worn off.
func _arc(m: String, d0: float, d1: float, r0: float, r1: float, low: float, high: float, under := false) -> void:
	var e := 0.07
	var g := rad_to_deg(0.018 / maxf(r0, 3.0))           # a joint between it and the next
	d0 += g
	d1 -= g
	var up := Vector3.UP * (high - low)
	var n := ceili((d1 - d0) / 5.0)
	for i in n:
		var p := lerpf(d0, d1, float(i) / n)
		var q := lerpf(d0, d1, float(i + 1) / n)
		var a := at(p, r0, low)
		var b := at(q, r0, low)
		var c := at(q, r1, low)
		var d := at(p, r1, low)
		var inn := (at(0, 0) - at((p + q) / 2.0, 1.0)).normalized()
		var a1 := at(p, r0 + e, high)
		var b1 := at(q, r0 + e, high)
		_quad(m, a, b, b + up - Vector3.UP * e, a + up - Vector3.UP * e, inn)
		_quad(m, a + up - Vector3.UP * e, b + up - Vector3.UP * e, b1, a1, inn + Vector3.UP)
		_quad(m, a1, b1, c + up, d + up, Vector3.UP)
		_quad(m, d, c, c + up, d + up, -inn)
		if i == 0:
			_quad(m, a, d, d + up, a1, a - b)
		if i == n - 1:
			_quad(m, b, c, c + up, b1, b - a)
		if under:
			_quad(m, a, b, c, d, Vector3.DOWN)


func _jitter(k: float) -> float:
	return _r.randf_range(-k, k)


func _turn(deg: float) -> Basis:
	return Basis(Vector3.UP, deg_to_rad(deg))            # its x axis points outward


func _bowl() -> void:
	for ring: Array in [[3.6, 6.4, 9], [6.4, 9.2, 15], [9.2, PIT, 21]]:      # the bottom, laid in rings
		for i: int in ring[2]:
			_arc("stone", 360.0 * i / ring[2], 360.0 * (i + 1) / ring[2], ring[0], ring[1], FLOOR - 0.7, FLOOR + 0.05 + _jitter(0.025))
	for i in 12:                                       # two low steps about the fork
		_arc("rock", 30.0 * i, 30.0 * (i + 1), 0.5, 3.6, FLOOR - 0.5, FLOOR + 0.3)
		_arc("rock", 30.0 * i + 8, 30.0 * (i + 1) + 8, 0.5, 2.7, FLOOR, FLOOR + 0.6)
	for tier in TIERS:
		var r := PIT + TREAD * tier
		var many := roundi(TAU * r / 3.1)
		for i in many:
			var d0 := 360.0 * i / many
			var d1 := 360.0 * (i + 1) / many
			if _broken(tier, (d0 + d1) / 2.0):
				if _r.randf() < 0.5:                     # a stone of it lies askew on the slope
					var p := at((d0 + d1) / 2.0, r + 1.4 + _jitter(0.8))
					p.y = war.high_at(p.x, p.z) + 0.22
					_block("stone", Transform3D(_turn(d0 + _jitter(50)) * Basis(Vector3.RIGHT, _jitter(0.3)) * Basis(Vector3.BACK, _jitter(0.35)), p), Vector3(_r.randf_range(0.9, 1.6), _r.randf_range(0.5, 0.9), _r.randf_range(0.9, 2.0)), 0.1)
				continue
			_arc("stone", d0, d1, r, r + TREAD + 0.02, FLOOR + RISE * tier - 0.75, FLOOR + RISE * (tier + 1) + 0.04 + _jitter(0.03))
	var far := PIT + TREAD * TIERS
	for ring: Array in [[far, far + 2.7, 44], [far + 2.7, far + 5.4, 50], [far + 5.4, 35.0, 54]]:     # the walk round its rim
		for i: int in ring[2]:
			_arc("stone", 360.0 * i / ring[2], 360.0 * (i + 1) / ring[2], ring[0], ring[1], LEVEL - 0.8, LEVEL + 0.04 + _jitter(0.02))
	for deg: float in WAYS:                            # four ways down, steps of a foot each
		for tier in TIERS:
			var r := PIT + TREAD * tier
			var y := FLOOR + RISE * tier + 0.04
			for s in 3:
				var h := 0.3 * (s + 1)
				_block("rock", Transform3D(_turn(deg), at(deg, r - 1.35 + 0.45 * s + 0.225 + (1.35 - 0.45 * (s + 1)) / 2.0, y + h / 2.0 - 0.15)), Vector3(1.35 - 0.45 * s, h + 0.3, 3.2 + _jitter(0.06)), 0.03)
			war._ramp([at(deg, r - 1.85, y + 0.02), at(deg, r - 1.3, y + 0.32), at(deg, r - 0.05, y + 1.22), at(deg, r + 0.3, y + 1.22)] as Array[Vector3], 3.1)


func _gallery() -> void:
	for i in BAYS:
		var deg := 15.0 * i
		var left: bool = i in FALLEN
		var right: bool = (i + BAYS - 1) % BAYS in FALLEN
		var tall := HIGH - 0.42 - LEVEL if not (left and right) else 2.1
		_pillar(at(deg, (INNER + OUTER) / 2.0, LEVEL), tall, left and right)
		if left:
			for k in 5:                                  # what came down lies below
				var p := at(deg + 7.5 + _jitter(5.5), 30.0 + _jitter(2.6), LEVEL + 0.3)
				_block("stone", Transform3D(_turn(deg + _jitter(60)) * Basis(Vector3.BACK, _jitter(0.5)), p), Vector3(_r.randf_range(0.8, 2.0), _r.randf_range(0.4, 0.8), _r.randf_range(0.8, 1.9)), 0.1)
			continue
		var d0 := deg
		var d1 := deg + 15.0
		if (i + 1) % BAYS in FALLEN:                     # the edge where it broke off
			d1 -= 2.5
		if right:
			d0 += 2.5
		for k in 3:
			var q0 := lerpf(d0, d1, k / 3.0)
			var q1 := lerpf(d0, d1, (k + 1) / 3.0)
			_arc("stone", q0, q1, INNER, OUTER, HIGH - 0.42, HIGH + 0.04 + _jitter(0.02), true)
		_arc("dark", d0, d1, INNER + 0.35, INNER + 0.75, HIGH - 0.78, HIGH - 0.42, true)
		_arc("dark", d0, d1, OUTER - 0.75, OUTER - 0.35, HIGH - 0.78, HIGH - 0.42, true)
		for side in 2:                                   # a rail as high as his hip, in pieces
			for k in 3:
				var mid := lerpf(d0, d1, (k + 0.5) / 3.0)
				var open := side == 1 and (STAIRS.any(func(a: float) -> bool: return absf(a - mid) < 3.4) or ROPES.any(func(a: float) -> bool: return absf(a - mid) < 3.4))
				if open or _r.randf() < (0.34 if side == 0 else 0.16):
					continue
				var r := INNER + 0.16 if side == 0 else OUTER - 0.16
				var long := deg_to_rad(d1 - d0) / 3.0 * r - 0.06
				_block("plaster", Transform3D(_turn(mid), at(mid, r, HIGH + 0.44)), Vector3(0.2, 0.84, long), 0.02)
				_block("red", Transform3D(_turn(mid), at(mid, r, HIGH + 0.91)), Vector3(0.34, 0.12, long + 0.04), 0.03)
	for deg: float in STAIRS:
		var foot := OUTER + 12.2
		for s in 22:
			var h := 0.3 * (s + 1)
			var thick := minf(h + 0.2, 1.1)
			_block("rock", Transform3D(_turn(deg), at(deg, foot - 0.555 * (s + 0.5), LEVEL + h - thick / 2.0)), Vector3(0.6, thick, 2.5), 0.03)
		for side: float in [-1.0, 1.0]:                  # two walls carry it
			var out := _turn(deg) * Vector3(0, 0, side * 1.3)
			for s in 11:
				var h := 0.6 * (s + 1)
				_block("plaster", Transform3D(_turn(deg), at(deg, foot - 1.11 * (s + 0.5), LEVEL + h / 2.0 - 0.1) + out), Vector3(1.11, h + 0.5, 0.22), 0.02)
		war._ramp([at(deg, foot + 0.55, LEVEL + 0.02), at(deg, foot, LEVEL + 0.32), at(deg, OUTER + 0.35, HIGH + 0.06), at(deg, OUTER - 0.4, HIGH + 0.06)] as Array[Vector3], 2.3)


func _pillar(foot: Vector3, tall: float, broken: bool) -> void:
	_block("rock", Transform3D(_turn(_jitter(4)), foot + Vector3(0, 0.25, 0)), Vector3(1.15, 0.6, 1.15), 0.08)
	var s := _tool("stone")
	var rings := [[0.0, 0.47], [0.5, 0.45], [0.62, 0.40], [tall * 0.55, 0.38], [tall - 0.55, 0.35], [tall - 0.35, 0.45], [tall, 0.50]] if not broken else [[0.0, 0.47], [0.5, 0.45], [0.62, 0.40], [tall, 0.38]]
	for i in rings.size():
		if i == rings.size() - 1:
			break
		for j in 14:
			var a := TAU * j / 14.0
			var b := TAU * (j + 1) / 14.0
			var q := []
			for v: Array in [[i, a], [i, b], [i + 1, b], [i + 1, a]]:
				var lean: float = 0.35 * sin(v[1] * 2.0 + 1.0) if broken and v[0] == rings.size() - 1 else 0.0
				q.append([foot + Vector3(cos(v[1]) * rings[v[0]][1], rings[v[0]][0] + lean, sin(v[1]) * rings[v[0]][1]), Vector3(cos(v[1]), 0, sin(v[1]))])
			for k: int in [0, 1, 2, 0, 2, 3]:
				s.set_normal(q[k][1])
				s.set_uv(Vector2(q[k][0].x + q[k][0].z, q[k][0].y))
				s.add_vertex(q[k][0])
				_solid.append(q[k][0])
	if broken:
		for j in 14:
			var a := TAU * j / 14.0
			var b := TAU * (j + 1) / 14.0
			_quad("rock", foot + Vector3(0, tall + 0.12, 0), foot + Vector3(cos(a) * 0.38, tall + 0.35 * sin(a * 2.0 + 1.0), sin(a) * 0.38), foot + Vector3(cos(b) * 0.38, tall + 0.35 * sin(b * 2.0 + 1.0), sin(b) * 0.38), foot + Vector3(0, tall + 0.12, 0), Vector3.UP)


## The great fork: a stem, and two prongs that bend out of it, a little out of true since the bell rolled by.
func _fork() -> void:
	fork_at = at(0, 0, FLOOR + 0.5)
	var t := Transform3D(Basis(Vector3.UP, 0.9) * Basis(Vector3.BACK, 0.055) * Basis.from_scale(Vector3.ONE * 1.25), fork_at)
	var s := _tool("bronze")
	for side: float in [-1.0, 1.0]:
		var line: Array[Vector3] = []
		for i in 9:                                      # out of the stem, round, and up
			var a := PI / 2.0 * i / 8.0
			line.append(Vector3(side * 1.7 * sin(a), 5.6 - 1.7 * cos(a), 0))
		line.append_array([Vector3(side * 1.7, 9.0, 0), Vector3(side * 1.68, 14.0, 0), Vector3(side * 1.66, 19.0, 0)])
		_tube(s, t, line, side)
	for q: Array in [[0.0, 0.95, 0.5, 0.80], [0.5, 0.80, 0.62, 0.46], [0.62, 0.46, 4.3, 0.42], [4.3, 0.42, 4.5, 0.10], [1.5, 0.46, 1.6, 0.60], [1.6, 0.60, 1.85, 0.60], [1.85, 0.60, 1.95, 0.46]]:
		for j in 18:
			var a := TAU * j / 18.0
			var b := TAU * (j + 1) / 18.0
			var p := [Vector3(cos(a) * q[1], q[0], sin(a) * q[1]), Vector3(cos(b) * q[1], q[0], sin(b) * q[1]), Vector3(cos(b) * q[3], q[2], sin(b) * q[3]), Vector3(cos(a) * q[3], q[2], sin(a) * q[3])]
			var slope := Vector3(0, (q[1] - q[3]) / maxf(q[2] - q[0], 0.01), 0)
			var n := [(Vector3(cos(a), 0, sin(a)) + slope).normalized(), (Vector3(cos(b), 0, sin(b)) + slope).normalized()]
			for k: int in [0, 1, 2, 0, 2, 3]:
				s.set_normal((t.basis * n[1 if k in [1, 2] else 0]).normalized())
				s.add_vertex(t * p[k])
				_solid.append(t * p[k])


## One prong: eight-sided, broader across than it is deep.
func _tube(s: SurfaceTool, t: Transform3D, line: Array[Vector3], _side: float) -> void:
	var rings := []
	for i in line.size():
		var d := (line[mini(i + 1, line.size() - 1)] - line[maxi(i - 1, 0)]).normalized()
		var across := Vector3.BACK
		var out := d.cross(across).normalized()
		var ring := []
		var k := 1.0 if i < line.size() - 1 else 0.9
		for c: Vector2 in [Vector2(-0.30, -0.44), Vector2(0.30, -0.44), Vector2(0.38, -0.34), Vector2(0.38, 0.34), Vector2(0.30, 0.44), Vector2(-0.30, 0.44), Vector2(-0.38, 0.34), Vector2(-0.38, -0.34)]:
			ring.append(t * (line[i] + (out * c.x + across * c.y) * k))
		rings.append([ring, t * line[i]])
	for i in rings.size() - 1:
		for j in 8:
			var a: Vector3 = rings[i][0][j]
			var b: Vector3 = rings[i][0][(j + 1) % 8]
			var c: Vector3 = rings[i + 1][0][(j + 1) % 8]
			var d: Vector3 = rings[i + 1][0][j]
			_quad("bronze", a, b, c, d, (a + b) / 2.0 - rings[i][1])
	var last: Array = rings[-1][0]
	for j in 8:
		_quad("bronze", rings[-1][1], last[j], last[(j + 1) % 8], rings[-1][1], t.basis.y)
	s.set_normal(Vector3.UP)


# ---------------------------------------------------------------- what rings
func _chimes() -> void:
	var jade := StandardMaterial3D.new()
	jade.albedo_color = Color("2f7a5c")
	jade.roughness = 0.22
	jade.metallic_specular = 0.7
	jade.normal_enabled = true
	jade.normal_texture = war.noise_nor
	jade.normal_scale = 0.35
	jade.uv1_triplanar = true
	jade.uv1_scale = Vector3.ONE * 0.4
	jade.emission_enabled = true
	jade.emission = Color("0d3a2a")
	jade.emission_energy_multiplier = 0.35
	var rope: Material = war.houses.mat("rope")
	var k := 0
	for i in BAYS:
		if i in FALLEN or i % 2 == 1:
			continue
		var deg := 15.0 * i + 7.5
		var note: float = NOTES[k % NOTES.size()]
		k += 1
		var tall := 3.5 / (0.6 + 0.4 * note)             # the longer the deeper
		var pivot := Node3D.new()
		pivot.transform = Transform3D(_turn(deg), at(deg, INNER + 0.55, HIGH - 0.78))
		add_child(pivot)
		var hang := 6.4 - 0.78 - 1.15 - tall              # its foot hangs at his waist
		var slab := MeshInstance3D.new()
		slab.mesh = _slab(tall, 1.5)
		slab.material_override = jade
		slab.position = Vector3(0, -hang - tall / 2.0, 0)
		pivot.add_child(slab)
		for side: float in [-0.48, 0.48]:
			var c := CylinderMesh.new()
			c.top_radius = 0.035
			c.bottom_radius = 0.035
			c.height = hang + 0.3
			c.radial_segments = 8
			var o := MeshInstance3D.new()
			o.mesh = c
			o.material_override = rope
			o.position = Vector3(0, -(hang + 0.3) / 2.0 + 0.05, side)
			o.visibility_range_end = 90.0
			pivot.add_child(o)
		var b := StaticBody3D.new()
		b.collision_layer = 1
		b.collision_mask = 0
		var shape := CollisionShape3D.new()
		shape.shape = BoxShape3D.new()
		shape.shape.size = Vector3(0.2, tall, 1.5)
		b.add_child(shape)
		b.position = slab.position
		pivot.add_child(b)
		chimes.append({"pivot": pivot, "rest": pivot.transform.basis, "at": pivot.transform * slab.position, "low": (pivot.transform * slab.position).y - tall / 2.0, "note": note, "swing": 0.0, "speed": 0.0})


## A slab cut like an old stone chime: shoulders sloping from its top, a little thicker in the middle.
func _slab(tall: float, wide: float) -> ArrayMesh:
	var rim: Array[Vector2] = []
	for q: Vector2 in [Vector2(-0.5, -0.5), Vector2(-0.18, -0.46), Vector2(0.18, -0.46), Vector2(0.5, -0.5), Vector2(0.46, 0.0), Vector2(0.47, 0.36), Vector2(0.30, 0.5), Vector2(-0.30, 0.5), Vector2(-0.47, 0.36), Vector2(-0.46, 0.0)]:
		rim.append(Vector2(q.x * wide, q.y * tall))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side: float in [-1.0, 1.0]:
		for i in rim.size():
			var a := rim[i]
			var b := rim[(i + 1) % rim.size()]
			var p := [Vector3(side * 0.10, 0, 0), Vector3(side * 0.07, a.y * 0.93, a.x * 0.93), Vector3(side * 0.07, b.y * 0.93, b.x * 0.93), Vector3(0, a.y, a.x), Vector3(0, b.y, b.x)]
			for f: Array in [[0, 1, 2], [1, 3, 4], [1, 4, 2]]:
				var n: Vector3 = (p[f[1]] - p[f[0]]).cross(p[f[2]] - p[f[0]]).normalized()
				if n.x * side < 0.0:
					n = -n
				var order := f if (p[f[1]] - p[f[0]]).cross(p[f[2]] - p[f[0]]).dot(n) < 0.0 else [f[0], f[2], f[1]]
				for k: int in order:
					st.set_normal(n)
					st.add_vertex(p[k])
	return st.commit()


func _lamps() -> void:
	var red: Material = war.houses.mat("lantern")
	var m := SphereMesh.new()
	m.radius = 0.30
	m.height = 0.62
	m.radial_segments = 14
	m.rings = 7
	for i in BAYS:
		if i % 3 or i in FALLEN:
			continue
		var o := MeshInstance3D.new()
		o.mesh = m
		o.material_override = red
		o.position = at(15.0 * i + 1.9, OUTER - 0.55, HIGH - 1.55)
		o.visibility_range_end = 130.0
		add_child(o)


## His blow: the slab before him rings and swings, or the fork hums. Called by war.gd when a strike lands.
func struck() -> void:
	var he: Vector3 = war.me.position
	if Vector2(he.x, he.z).distance_to(MID) > 36.0:
		return
	var look := Vector3(sin(war.face), 0, cos(war.face))
	for c: Dictionary in chimes:
		var d := Vector3(c.at.x - he.x, 0, c.at.z - he.z)
		if d.length() < 2.9 and c.low - he.y < 2.3 and c.low - he.y > -1.0 and (d.length() < 0.8 or d.normalized().dot(look) > 0.4):
			ring(c, look)
			return
	var f := Vector3(fork_at.x - he.x, 0, fork_at.z - he.z)
	if f.length() < 3.0 and f.normalized().dot(look) > 0.3 and he.y < fork_at.y + 2.5:
		rung += 1
		_hum.position = fork_at + Vector3(0, 9, 0)
		_hum.play()


func ring(c: Dictionary, way: Vector3) -> void:
	rung += 1
	_voice.position = c.at
	_voice.pitch_scale = c.note
	_voice.play()
	c.speed += 0.9 * (1.0 if way.dot(c.rest.x) > 0.0 else -1.0)


func _process(dt: float) -> void:
	for c: Dictionary in chimes:
		if c.swing == 0.0 and c.speed == 0.0:
			continue
		c.speed += (-c.swing * 3.4 - c.speed * 0.55) * dt
		c.swing += c.speed * dt
		if absf(c.swing) < 0.001 and absf(c.speed) < 0.002:
			c.swing = 0.0
			c.speed = 0.0
		c.pivot.basis = c.rest * Basis(Vector3.BACK, c.swing)
