extends "res://main.gd"
## Bellfall, the first war map: the land, the river, the bell, what crosses the water and what grows.
## The hero, his camera, his keys and the HUD are main.gd's own. Houses, loot and the rest come in later steps.
## Made by tools/export_war.py out of the approved drawing. Run it with: godot --path . res://war.tscn

const A := "res://assets/war/"
const STEEP := 58.0          ## degrees he can still walk up: the river's banks, not the clay steps
const WADE := 0.35           ## deeper than this slows him
const SWIM := 1.5            ## deeper than this carries him
const CELL := 8.0            ## a patch of grass
const LAWN := 56.0           ## how far the grass is seen
const TUFTS := 15            ## on a tile



class Field extends World:
	## A click on the large map does not walk him here: a fighter goes on his own feet.
	func request_move(_to: Vector2) -> void:
		pass


var war: Dictionary
var skip := 0                ## columns of far land before the map's own first one
var row := 0                 ## columns of the whole drawing, far land and all
var wide := 250              ## the land, metres from west to east and from north to south
var breadth := 250
var ground: StaticBody3D
var swims := false
var houses: WarHouses
var loot: WarLoot
var drops: WarDrop
var climb: Climb
var forge: WarForge
var ring: WarRing
var swim: Swim
var falls: WarFall
var cliff: WarCliff
var court: WarCourt
var _held_up := 0.0             ## how long the bank has kept him, how long he is still lifted, and from where
var _lift := 0.0
var _from := Vector3.ZERO
var _tries := 0
var _spot := Vector3.ZERO
var _jam := 0.0
var _tuft: ArrayMesh
var _blade: ShaderMaterial
var _patches := {}
var _want: Array[Vector2i] = []
var _was := Vector2i(999, 999)
var _bell_at := Transform3D()


func _ready() -> void:
	var t0 := Time.get_ticks_msec()
	war = JSON.parse_string(FileAccess.get_file_as_string(A + "war.json"))
	spec = JSON.parse_string(FileAccess.get_file_as_string("res://data/materials.json"))
	var own: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(A + "materials.json"))
	for k: String in ["leaf_r", "leaf_r2", "blossom_r"]:       # the drawing knew them only as one flat colour; the city's leaves are leaves
		own.erase(k)
	spec.merge(own, true)
	foot = {}
	map = {"id": war.id, "name": war.name, "width": war.width, "height": war.height}
	wide = int(war.width)
	breadth = int(war.height)
	row = war.lines_x.size()
	skip = war.lines.find(0.0)
	noise = _noise(false)
	noise_nor = _noise(true)
	for m: Array in [[41, 61.0, 142.6], [39, 79.0, 166.5]]:   # the drawing stood these two huts on the boardwalk: a few steps aside
		var h: Array = war.homes[m[0]]
		h[1] = m[1]
		h[3] = m[2]
		h[2] = -9.0
		for x: float in [-4.5, -2.0, 0.0, 2.0, 4.5]:
			for z: float in [-4.0, 0.0, 4.0]:
				h[2] = maxf(h[2], high_at(m[1] + x, m[2] + z) - 0.05)
	_light()
	sun.directional_shadow_max_distance = 130.0
	env.fog_light_color = Color("b9c9d6")
	_land()
	_waters()
	_standing()
	houses = WarHouses.new()
	houses.war = self
	add_child(houses)
	houses.build()
	court = WarCourt.new()
	court.war = self
	add_child(court)
	court.build()
	_growth()
	_edges()
	_tufts()
	world = Field.new()
	world.scene = self
	world.map = map
	world.ground = {"minimap_step": 16, "origin": [16000, 0]}
	add_child(world)
	Net.world = world
	_player()
	Net.enter_match()
	me.floor_max_angle = deg_to_rad(STEEP)
	me.floor_snap_length = 0.5
	me.collision_mask = 1 | 8
	cam.far = 2600.0
	var b: Vector2 = spot(18, 46)
	set_down(b.x, b.y, atan2(108.0 - b.x, 122.0 - b.y))
	_screen()
	climb = Climb.new()
	climb.war = self
	add_child(climb)
	climb.build()
	swim = Swim.new()
	swim.war = self
	swim.build()
	falls = WarFall.new()
	falls.war = self
	add_child(falls)
	loot = WarLoot.new()
	loot.war = self
	add_child(loot)
	loot.begin()
	loot.build()
	drops = WarDrop.new()
	drops.war = self
	add_child(drops)
	drops.build()
	forge = WarForge.new()
	forge.war = self
	add_child(forge)
	forge.build()
	ring = WarRing.new()
	ring.war = self
	add_child(ring)
	ring.build()
	_lawn(true)
	print("WAR ready in %d ms" % (Time.get_ticks_msec() - t0))
	Sound.birds(false)
	Air.over(self, true)
	if "--trip" in OS.get_cmdline_user_args():
		pass
	elif "--climb" in OS.get_cmdline_user_args():
		var c: Node = load("res://climb_check.gd").new()
		c.set("main", self)
		add_child(c)
	elif OS.get_cmdline_user_args().size() > 0:
		var t: Node = load("res://war_check.gd").new()
		t.set("main", self)
		add_child(t)
	else:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


## A place by its angle about the bell and its distance from it, as the drawing counts them.
func spot(a: float, r: float) -> Vector2:
	return Vector2(108.0 + r * cos(deg_to_rad(a)), 122.0 - r * sin(deg_to_rad(a)))


func set_down(x: float, z: float, turn: float) -> void:
	me.position = Vector3(x, maxf(floor_at(x, z), wet_at(x, z) - 1.4) + 0.05, z)
	me.velocity = Vector3.ZERO
	me.reset_physics_interpolation()
	yaw = turn
	face = turn


func _grid(a: Array, x: int, y: int) -> float:
	return a[(clampi(y, 0, breadth) + skip) * row + clampi(x, 0, wide) + skip]


func _mixed(a: Array, x: float, z: float) -> float:
	var i := floori(x)
	var j := floori(z)
	return lerpf(lerpf(_grid(a, i, j), _grid(a, i + 1, j), x - i), lerpf(_grid(a, i, j + 1), _grid(a, i + 1, j + 1), x - i), z - j)


func high_at(x: float, z: float) -> float:
	return _mixed(war.land, x, z)


## What he would stand on there: the land, or the stone of the court that lies on it.
func floor_at(x: float, z: float) -> float:
	return maxf(high_at(x, z), court.floor_at(x, z)) if court else high_at(x, z)


## The water's level at a place, or -99 where there is none.
func wet_at(x: float, z: float) -> float:
	return war.wet[clampi(roundi(z), 0, breadth) * (wide + 1) + clampi(roundi(x), 0, wide)]


## What his feet sound on: grass, wood or stone.
func tile(x: int, y: int) -> String:
	if me and me.is_on_floor() and me.position.y > high_at(me.position.x, me.position.z) + 0.25:
		return "d"
	return "g" if _grid(war.earth, x, y) < 0.5 and _grid(war.clay, x, y) < 0.5 else "s"


# ---------------------------------------------------------------- land and water
func _land() -> void:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var c := PackedColorArray()
	var f := PackedInt32Array()
	var l: Array = war.lines
	var lx: Array = war.lines_x
	var rows := l.size()
	var h: Array = war.land
	for j in rows:
		for i in row:
			var k := j * row + i
			v.append(Vector3(lx[i], h[k], l[j]))
			var i0 := maxi(i - 1, 0)
			var i1 := mini(i + 1, row - 1)
			var j0 := maxi(j - 1, 0)
			var j1 := mini(j + 1, rows - 1)
			n.append(Vector3(-(h[j * row + i1] - h[j * row + i0]) / (lx[i1] - lx[i0]), 1.0, -(h[j1 * row + i] - h[j0 * row + i]) / (l[j1] - l[j0])).normalized())
			c.append(Color((war.earth[k] + 1.0) / 3.0, (war.clay[k] + 1.0) / 3.0, (war.char[k] + 1.0) / 3.0, (war.dry[k] + 1.0) / 3.0))
	var near := PackedVector3Array()
	for j in rows - 1:
		for i in row - 1:
			var k := j * row + i
			var q := [k, k + 1, k + row + 1, k, k + row + 1, k + row]
			f.append_array(PackedInt32Array(q))
			if i >= skip - 1 and i <= skip + wide and j >= skip - 1 and j <= skip + breadth:
				for e: int in q:
					near.append(v[e])
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_NORMAL] = n
	a[Mesh.ARRAY_COLOR] = c
	a[Mesh.ARRAY_INDEX] = f
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	var s := ShaderMaterial.new()
	s.shader = load("res://shaders/war_ground.gdshader")
	s.set_shader_parameter("grass_tex", load("res://assets/tex/leafy_grass_diff_1k.jpg"))
	s.set_shader_parameter("grass_nor", load("res://assets/tex/leafy_grass_nor_gl_1k.jpg"))
	s.set_shader_parameter("stone_tex", load("res://assets/tex/castle_wall_slates_diff_1k.jpg"))
	s.set_shader_parameter("noise_tex", noise)
	_show(m, s)
	var shape := ConcavePolygonShape3D.new()
	shape.set_faces(near)
	shape.backface_collision = true
	ground = _body(shape, 3)


func _show(m: Mesh, s: Material, at := Transform3D()) -> MeshInstance3D:
	var o := MeshInstance3D.new()
	o.mesh = m
	o.material_override = s
	o.transform = at
	add_child(o)
	return o


func _body(shape: Shape3D, layer: int, at := Transform3D()) -> StaticBody3D:
	var b := StaticBody3D.new()
	b.collision_layer = layer
	b.collision_mask = 0
	var c := CollisionShape3D.new()
	c.shape = shape
	b.add_child(c)
	b.transform = at
	add_child(b)
	return b


func _sheet(points: Array, faces: PackedInt32Array) -> ArrayMesh:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var u := PackedVector2Array()
	for p: Array in points:
		v.append(Vector3(p[0], p[1], p[2]))
		n.append(Vector3.UP)
		u.append(Vector2(p[3], p[4]))
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_NORMAL] = n
	a[Mesh.ARRAY_TEX_UV] = u
	a[Mesh.ARRAY_INDEX] = faces
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m


func _waters() -> void:
	var w := []
	for flow: float in [0.0, 1.5]:
		var s := ShaderMaterial.new()
		s.shader = load("res://shaders/war_water.gdshader")
		s.set_shader_parameter("noise_tex", noise)
		s.set_shader_parameter("noise_nor", noise_nor)
		s.set_shader_parameter("flow", flow)
		w.append(s)
	var f := PackedInt32Array()
	for q: float in war.stream_faces:
		f.append(int(q))
	_flat(_show(_sheet(war.stream, f), w[1]))
	for q: Array in [[war.source, 6.2, -0.012], [war.lake, war.lake[3], -0.02]]:   # a hair lower, so the stream lies on them
		var d := []
		var g := PackedInt32Array()
		for i in 72:
			d.append([q[0][0] + q[1] * cos(TAU * i / 72.0), q[0][1] + q[2], q[0][2] + q[1] * sin(TAU * i / 72.0), 0, 0])
			if i > 1:
				g.append_array(PackedInt32Array([0, i - 1, i]))
		_flat(_show(_sheet(d, g), w[0]))
	cliff = WarCliff.new()
	cliff.war = self
	add_child(cliff)
	cliff.build()
	var s := ShaderMaterial.new()
	s.shader = load("res://shaders/war_fall.gdshader")
	s.set_shader_parameter("noise_tex", noise)
	for q: Array in war.falls:
		var g := PackedInt32Array()
		for i in 24:
			for j in 8:
				var k := i * 9 + j
				g.append_array(PackedInt32Array([k, k + 1, k + 10, k, k + 10, k + 9]))
		_flat(_show(_sheet(q, g), s))


func _flat(o: GeometryInstance3D) -> void:
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


# ---------------------------------------------------------------- what stands
func _pieces(path: String) -> Array:
	var root: Node = load(path).instantiate()
	var out := []
	for q: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		out.append([q.mesh, mat(q.mesh.surface_get_material(0).resource_name)])
	root.free()
	return out


func _stand(file: String, at := Transform3D(), layer := 3) -> void:
	for p: Array in _pieces(A + file + ".glb"):
		_show(p[0], p[1], at)
		if layer:
			var s: ConcavePolygonShape3D = p[0].create_trimesh_shape()
			s.backface_collision = true
			_body(s, layer, at)


func _standing() -> void:
	var bronze := ShaderMaterial.new()
	bronze.shader = load("res://shaders/war_bronze.gdshader")
	bronze.set_shader_parameter("noise_tex", noise)
	bronze.set_shader_parameter("noise_nor", noise_nor)
	mats["bronze"] = bronze
	mats["paving"] = photo({"tex": "large_sandstone_blocks_01", "scale": 0.2, "tint": "9c958a", "mix": 0.8, "bright": 1.0, "bump": 0.5, "rough": 0.85, "vary": 0.35, "brick": Vector2(1.5, 1.0), "mortar": 0.035})
	var b: Array = war.bell.basis
	_bell_at = Transform3D(Basis(Vector3(b[0][0], b[0][1], b[0][2]), Vector3(b[1][0], b[1][1], b[1][2]), Vector3(b[2][0], b[2][1], b[2][2])), Vector3(war.bell.at[0], war.bell.at[1], war.bell.at[2]))
	_stand("bell", _bell_at)
	for k: String in ["bell_rope", "crossings", "works", "boats"]:
		_stand(k)
	_stand("paved", Transform3D(), 1)
	_stand("pillars", Transform3D(), 0)
	var up: Array[Vector3] = []                      # stairs are walked on a slope laid over their steps; his feet still find the steps
	for i in 41:
		var p := Vector2(190, 53).lerp(Vector2(207.5, 42.2), i / 40.0)
		up.append(Vector3(p.x, high_at(p.x, p.y) + (0.26 if i > 0 and i < 40 else 0.02), p.y))
	_ramp(up, 5.2)
	_ramp([Vector3(220.9, 7.2, 122), Vector3(219.9, 7.78, 122), Vector3(218.9, 7.64, 122), Vector3(214.0, 2.25, 122)], 2.2)
	var a := spot(18, 36.3)                          # two boards from the shore up to the broken walk
	var b_ := spot(18, 33.2)
	var ends: Array[Vector3] = [Vector3(a.x, high_at(a.x, a.y) + 0.03, a.y), Vector3(b_.x, 0.39, b_.y)]
	_ramp(ends, 2.2)
	for side: float in [-0.5, 0.5]:
		var box_ := BoxMesh.new()
		box_.size = Vector3(0.8, 0.07, ends[0].distance_to(ends[1]))
		var t := Transform3D(Basis.looking_at(ends[1] - ends[0]), (ends[0] + ends[1]) / 2.0)
		_show(box_, mat("wood"), t.translated_local(Vector3(side, -0.04, 0)))
	var l := OmniLight3D.new()                       # the fires left burning inside it
	l.position = Vector3(war.bell.light[0], war.bell.light[1], war.bell.light[2])
	l.light_color = Color(1.0, 0.6, 0.28)
	l.light_energy = 5.0
	l.omni_range = 17.0
	l.omni_attenuation = 1.2
	add_child(l)


func _ramp(line: Array[Vector3], wide: float) -> void:
	var f := PackedVector3Array()
	for i in line.size() - 1:
		var d := line[i + 1] - line[i]
		var s := Vector3(-d.z, 0, d.x).normalized() * wide / 2.0
		f.append_array(PackedVector3Array([line[i] - s, line[i] + s, line[i + 1] + s, line[i] - s, line[i + 1] + s, line[i + 1] - s]))
	var c := ConcavePolygonShape3D.new()
	c.set_faces(f)
	c.backface_collision = true
	_body(c, 8)


func _at(q: Array) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, q[4]).scaled(Vector3.ONE * float(q[5])), Vector3(q[1], q[2], q[3]))


func _many(parts: Array, spots: Array, from := 0.0, to := 0.0, shadow := true, wide := 1.0) -> void:
	if spots.is_empty():
		return
	var mid := Vector3.ZERO
	for q: Array in spots:
		mid += Vector3(q[1], q[2], q[3])
	mid /= spots.size()
	for p: Array in parts:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = p[0]
		mm.instance_count = spots.size()
		for i in spots.size():
			var t := _at(spots[i])
			t.origin -= mid
			if wide != 1.0:
				t.basis = t.basis.scaled(Vector3(wide, 1.0, wide))
			mm.set_instance_transform(i, t)
		var o := MultiMeshInstance3D.new()
		o.multimesh = mm
		o.material_override = p[1]
		o.position = mid
		o.visibility_range_begin = from
		o.visibility_range_end = to
		if not shadow:
			_flat(o)
		add_child(o)


func _cells(list: Array, side: float) -> Dictionary:
	var out := {}
	for q: Array in list:
		var k := "%s %d %d" % [q[0], floori(q[1] / side), floori(q[3] / side)]
		if not out.has(k):
			out[k] = []
		out[k].append(q)
	return out


func _growth() -> void:
	war.reeds = war.reeds.filter(func(q: Array) -> bool: return not houses.inside(q[1], q[3]))
	war.trees = war.trees.filter(func(q: Array) -> bool: return not houses.inside(q[1], q[3]))
	var kinds := {}
	for t: String in ["tree_green", "tree_green2", "tree_blossom", "tree_blossom2"]:
		kinds[t] = [_pieces("res://assets/city/%s_lod1.glb" % t), _pieces("res://assets/city/%s_lod2.glb" % t), _pieces(A + t + "_lod3.glb"), _pieces(A + t + "_lod4.glb")]
	for t: String in ["tree_gold", "tree_gold2"]:          # the same trees in their autumn, each with leaves of its own
		kinds[t] = []
		for lod: Array in kinds[t.replace("gold", "green")]:
			kinds[t].append(lod.map(func(p: Array) -> Array: return [p[0], _gilded(p[1], t)]))
	for t: String in ["bush", "bush_flowers"]:
		kinds[t] = [_pieces("res://assets/city/%s.glb" % t)]
	for q: Array in [["leaf_r", "3d6422", "557f2c", "7a9a40"], ["leaf_r2", "456a25", "61882f", "86a047"]]:   # a graver green than the city's
		var leaf: ShaderMaterial = mats[q[0]]
		leaf.set_shader_parameter("a", Color(q[1]))
		leaf.set_shader_parameter("b", Color(q[2]))
		leaf.set_shader_parameter("c", Color(q[3]))
		leaf.set_shader_parameter("through", 0.28)
	var trunk := CylinderShape3D.new()
	trunk.radius = 0.3
	trunk.height = 4.0
	for q: Array in war.trees:
		var one := [q]
		if q[0].begins_with("bush"):
			_many(kinds[q[0]][0], one, 0.0, 85.0)
			continue
		_many(kinds[q[0]][0], one, 0.0, 13.0)
		_many(kinds[q[0]][1], one, 13.0, 36.0)
		_many(kinds[q[0]][2], one, 36.0, 110.0)
		_body(trunk, 1, Transform3D(Basis.from_scale(Vector3.ONE * minf(q[5], 1.3)), Vector3(q[1], q[2] + 1.8, q[3])))
	var far := _cells(war.trees.filter(func(q: Array) -> bool: return not q[0].begins_with("bush")), 42.0)
	for k: String in far:                            # the same trees from the other side of the land
		for q: Array in far[k]:
			_many(kinds[q[0]][3], [q], 110.0, 0.0, false)
	var woods := _cells(war.woods, 120.0)
	for k: String in woods:
		var at := Vector2(maxf(0.0, absf(woods[k][0][1] - wide / 2.0) - (wide - breadth) / 2.0), woods[k][0][3] - breadth / 2.0).length()
		_many(kinds[woods[k][0][0]][2 if at < 230.0 else 3], woods[k], 0.0, 0.0, false)
	var stones := []
	var shapes := []
	for i in 4:
		stones.append(_pieces(A + "rock%d.glb" % i))
		shapes.append(stones[i][0][0].create_convex_shape(true, true))
	war.rocks = war.rocks.filter(func(q: Array) -> bool: return not houses.inside(q[1], q[3]))   # none within a house
	var near := _cells(war.rocks, 50.0)
	for k: String in near:
		_many(stones[int(near[k][0][0])], near[k])
	for q: Array in war.rocks:
		var s := ConvexPolygonShape3D.new()
		var pts := PackedVector3Array()
		for p: Vector3 in shapes[int(q[0])].points:
			pts.append(p * float(q[5]))
		s.points = pts
		_body(s, 1, Transform3D(Basis(Vector3.UP, q[4]), Vector3(q[1], q[2], q[3])))
	var beds := _cells(war.reeds, 10.0)
	for k: String in beds:
		var parts := _pieces(A + "reed%d.glb" % int(beds[k][0][0]))
		_many(parts, beds[k], 0.0, 70.0)
		var few := []
		for i in range(0, beds[k].size(), 3):
			few.append(beds[k][i])
		_many(parts, few, 70.0, 260.0, false, 1.9)


func _gilded(m: Material, kind: String) -> Material:
	if m != mats.get("leaf_r") and m != mats.get("leaf_r2"):
		return m
	if not mats.has(kind):
		var leaf: ShaderMaterial = m.duplicate()
		var c := ["8a5a10", "c98a18", "f0bd3a"] if kind == "tree_gold" else ["8a3c10", "c4641a", "e99a34"]
		leaf.set_shader_parameter("a", Color(c[0]))
		leaf.set_shader_parameter("b", Color(c[1]))
		leaf.set_shader_parameter("c", Color(c[2]))
		leaf.set_shader_parameter("through", 0.5)
		mats[kind] = leaf
	return mats[kind]


func _edges() -> void:
	for b: Array in [[Vector3(wide / 2.0, 25, -0.5), Vector3(wide + 2, 80, 1)], [Vector3(wide / 2.0, 25, breadth + 0.5), Vector3(wide + 2, 80, 1)], [Vector3(-0.5, 25, breadth / 2.0), Vector3(1, 80, breadth + 2)], [Vector3(wide + 0.5, 25, breadth / 2.0), Vector3(1, 80, breadth + 2)]]:
		_box(b[0], b[1], 1)


# ---------------------------------------------------------------- grass, laid about him as he goes
func _tufts() -> void:
	var r := RandomNumberGenerator.new()
	r.seed = 3
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 20:
		var a := r.randf() * TAU
		var d := absf(r.randfn(0, 0.19))
		var p := Vector3(cos(a) * d, -0.03, sin(a) * d)
		var hh := r.randf_range(0.12, 0.33)
		var q := r.randf() * TAU
		var s := Vector3(cos(q), 0, sin(q)) * 0.014
		var lean := Vector3(r.randfn(0, 0.07), 0, r.randfn(0, 0.07))
		var m := lean * 0.4 + Vector3(0, hh * 0.6, 0)
		for v: Array in [[p - s, 0.0], [p + s, 0.0], [p + s * 0.7 + m, 0.6], [p - s, 0.0], [p + s * 0.7 + m, 0.6], [p - s * 0.7 + m, 0.6], [p - s * 0.7 + m, 0.6], [p + s * 0.7 + m, 0.6], [p + lean + Vector3(0, hh, 0), 1.0]]:
			st.set_normal(Vector3.UP)
			st.set_uv(Vector2(0, v[1]))
			st.add_vertex(v[0])
	st.index()
	_tuft = st.commit()
	_blade = ShaderMaterial.new()
	_blade.shader = load("res://shaders/grass.gdshader")
	_blade.set_shader_parameter("a", Color("2f4a1c"))
	_blade.set_shader_parameter("c", Color("7f9447"))


func _lawn(all := false) -> void:
	var here := Vector2i(floori(me.position.x / CELL), floori(me.position.z / CELL))
	if here != _was:
		_was = here
		_want.clear()
		var n := ceili(LAWN / CELL)
		for y in range(-n, n + 1):
			for x in range(-n, n + 1):
				var c := here + Vector2i(x, y)
				if Vector2(x, y).length() <= n + 0.5 and not _patches.has(c) and c.x >= 0 and c.y >= 0 and c.x * CELL < wide and c.y * CELL < breadth:
					_want.append(c)
		_want.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return (a - here).length_squared() < (b - here).length_squared())
		for c: Vector2i in _patches.keys():
			if Vector2(c - here).length() > n + 2.0:
				if _patches[c]:
					_patches[c].queue_free()
				_patches.erase(c)
	for i in (_want.size() if all else mini(2, _want.size())):
		_patch(_want.pop_front())


func _patch(c: Vector2i) -> void:
	var r := RandomNumberGenerator.new()
	r.seed = c.x * 911 + c.y * 37
	var at := PackedFloat32Array()
	var n := 0
	for i in int(CELL * CELL * TUFTS):
		var x := c.x * CELL + r.randf() * CELL
		var z := c.y * CELL + r.randf() * CELL
		if x > wide or z > breadth:
			continue
		var e := _mixed(war.earth, x, z)
		if e > r.randf_range(0.28, 0.5) or _mixed(war.clay, x, z) > 0.3 or _mixed(war.char, x, z) > 0.45:
			continue
		var y := high_at(x, z)
		if wet_at(x, z) > y - 0.1 or houses.inside(x, z):
			continue
		var t := Basis(Vector3.UP, r.randf() * TAU).scaled(Vector3.ONE * r.randf_range(0.7, 1.45))
		at.append_array(PackedFloat32Array([t.x.x, t.y.x, t.z.x, x - c.x * CELL, t.x.y, t.y.y, t.z.y, y, t.x.z, t.y.z, t.z.z, z - c.y * CELL, r.randf(), 0.0, 0.0, 0.0]))
		n += 1
	_patches[c] = null
	if n == 0:
		return
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = _tuft
	mm.instance_count = n
	mm.buffer = at
	var o := MultiMeshInstance3D.new()
	o.multimesh = mm
	o.material_override = _blade
	o.position = Vector3(c.x * CELL, 0, c.y * CELL)
	o.visibility_range_end = LAWN
	_flat(o)
	_patches[c] = o
	add_child(o)


# ---------------------------------------------------------------- the river slows him, the lake carries him
func _physics_process(dt: float) -> void:
	if me == null:
		return
	if houses.leaping >= 0.0:
		houses.carry(dt)
		falls.rest()
		world.me().tile = Vector2(me.position.x, me.position.z)
		return
	if climb.on:
		climb.carry(dt)
		falls.rest()
		world.me().tile = Vector2(me.position.x, me.position.z)
		world.me().yaw = face
		return
	if (hop or _held("jump") > 0.0) and not _sky and stance == 0 and not busy() and houses.leap():
		hop = false
		_sky = true
		return
	var level := wet_at(me.position.x, me.position.z)
	var deep := level - me.position.y
	swims = level > -90.0 and level - high_at(me.position.x, me.position.z) > SWIM and deep > SWIM - 0.25
	swim.tell(swims, level, -me.velocity.y)
	if deep > WADE:
		if stance and not ring.down:
			set_stance(0)
		# the part of his speed the water leaves him, whether his feet touch the bed or not
		var part := 0.42 if swims else lerpf(0.9, 0.5, clampf(deep / SWIM, 0.0, 1.0))
		var a := 1.0 - exp(-dt * (14.0 if me.is_on_floor() else 3.0))
		var drag := clampf((1.0 - a / part) / (1.0 - a), 0.0, 1.0)
		me.velocity.x *= drag
		me.velocity.z *= drag
		if swims:
			me.velocity.y = clampf((deep - SWIM + 0.1) * 5.0, -2.5, 3.0) + GRAVITY * dt
			air = -1.0                         # he is not falling: no leaping clip
	if level > -90.0 and deep > -0.7 and me.is_on_wall() and _act == "" and (steer != Vector3.ZERO or _held("forward") + _held("back") + _held("left") + _held("right") > 0.0):
		me.velocity.y = maxf(me.velocity.y, 2.6 + GRAVITY * dt)   # a steep bank: he hauls himself out
		air = -1.0
	if (_lift > 0.0 or (level > -90.0 and deep > -0.7) or cliff.holds(me.position)) and _balked(dt):
		return
	if ring.down and not ring.won and not gone:
		gone = true
		_act = ""                                  # whatever he was at ends here
	var was := me.position
	super(dt)
	falls.step(dt, level - me.position.y)
	_jam = _jam + dt if not me.is_on_floor() and me.position.distance_to(was) < 0.002 else 0.0
	if _jam > 0.3:                                 # wedged in the air between two stones: lifted free of them
		me.position += Vector3(0, 0.12, 0) + me.get_wall_normal() * 0.06
	if me.position.y < high_at(me.position.x, me.position.z) - 3.0:    # never lost under the land
		set_down(me.position.x, me.position.z, yaw)


## Sets him on the nearest free place beside what holds him, first the way he wants to go.
func _out_of(to: Vector3) -> void:
	var q := PhysicsShapeQueryParameters3D.new()
	var c: CollisionShape3D = me.find_children("*", "CollisionShape3D", true, false)[0]
	q.shape = c.shape
	q.collision_mask = me.collision_mask
	q.exclude = [me.get_rid()]
	var space := get_world_3d().direct_space_state
	for far: float in [0.3, 0.6, 1.0, 1.5, 2.0]:
		for up: float in [0.1, 0.5, 1.0, 1.6]:
			for side: float in [0.0, 0.7, -0.7, 1.4, -1.4]:
				var at := me.position + to.rotated(Vector3.UP, side) * far + Vector3(0, up, 0)
				if at.y < high_at(at.x, at.z) + 0.05:
					continue
				q.transform = Transform3D(Basis(), at + c.position)
				if space.intersect_shape(q, 1).is_empty():
					me.position = at
					me.velocity = Vector3.ZERO
					me.reset_physics_interpolation()
					falls.rest()
					return


## Coming out of the water he may be held between two stones, or under a steep lip: after half a second without a step forward
## he is lifted over it, the way he wants to go, or else to one side. True while it lifts him.
func _balked(dt: float) -> bool:
	var to := steer
	if to == Vector3.ZERO:
		var ahead := Vector3(sin(yaw), 0, cos(yaw))
		to = ahead * (_held("forward") - _held("back")) + Vector3(-ahead.z, 0, ahead.x) * (_held("right") - _held("left"))
	if to.length() < 0.1 or _act != "" or ring.down:
		_held_up = 0.0
		_lift = 0.0
		_from = me.position
		return false
	to = Vector3(to.x, 0, to.z).normalized()
	if _lift <= 0.0:
		_held_up += dt
		if me.position.distance_to(_from) > 0.3:
			_from = me.position
			_held_up = 0.0
		elif _held_up > 0.5 and (wet_at(me.position.x, me.position.z) - me.position.y > -0.7 or cliff.away(me.position, to)):
			_held_up = 0.0
			_lift = 0.6
			_tries = _tries + 1 if me.position.distance_to(_spot) < 2.5 else 0
			_spot = me.position
		return false
	_lift -= dt
	to = to.rotated(Vector3.UP, [0.0, 1.0, -1.0, 1.7, -1.7][_tries % 5])      # held at the same place again: round the thing, by one side or the other
	me.move_and_collide(Vector3.UP * 3.0 * dt)
	me.move_and_collide(to * 1.6 * dt)
	if _lift <= 0.0 and me.position.distance_to(_spot) < 0.02:
		_out_of(to)                                # the whole lift did not stir him: he is shut in the stone itself
	me.velocity = to * 1.6
	_from = me.position
	falls.rest()
	air = -1.0
	face = lerp_angle(face, atan2(to.x, to.z), 1.0 - exp(-dt * 13.0))
	body.rotation.y = face
	world.me().tile = Vector2(me.position.x, me.position.z)
	world.me().yaw = face
	return true


func _process(dt: float) -> void:
	super(dt)
	if me == null:
		return
	_lawn()
	var e := cam.global_position                     # the eye stays over the grass, uphill too
	if blend == 0.0 and e.x > 0.0 and e.z > 0.0 and e.x < wide and e.z < breadth:
		cam.global_position.y = maxf(e.y, maxf(high_at(e.x, e.z), wet_at(e.x, e.z)) + 0.55)
	if _prompt.text == "" and not hud.windows.any_open() and not ring.down:
		var d := houses.near_door()
		var line := climb.near()
		if climb.on:
			_prompt.text = "%s / %s   Up, down      %s   Jump off      %s   Let go" % [Keys.long("forward"), Keys.long("back"), Keys.long("jump"), Keys.long("talk")] if climb.over < 0.0 else ""
		elif forge.first():
			_prompt.text = forge.says()
		elif climb.first(line):
			_prompt.text = "%s   %s" % [Keys.long("talk"), climb.says(line)]
		elif loot.first(d):
			_prompt.text = "%s   %s" % [Keys.long("talk"), loot.says()] if loot.says() != "" else ""
		elif not d.is_empty():
			_prompt.text = "%s   %s" % [Keys.long("talk"), "Open the door" if d.shut else "Close the door"]
		elif houses.can_leap():
			_prompt.text = "%s   Leap through the window" % Keys.long("jump")


func busy() -> bool:
	return super() or not climb.on.is_empty() or ring.down or swims          # his hands are on the rope, or in the water


func _held(action: String) -> float:
	return 0.0 if ring and ring.down else super(action)        # the fallen do not walk


func _do(what: String) -> void:
	if ring.down and what not in ["mouse", "hide", "map", "chat", "system"]:
		return
	if climb.on and what in ["talk", "crouch"]:
		if what == "talk" and climb.over < 0.0:
			climb.leave()
		return
	if what == "talk":
		var d := houses.near_door()
		if forge.first():
			forge.use()
			return
		var line := climb.near()
		if climb.first(line):
			climb.take(line)
			return
		if loot.first(d):
			loot.use()
			return
		if not d.is_empty():
			houses.work(d)
			return
	super(what)


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN] and loot.wheel(-1 if e.button_index == MOUSE_BUTTON_WHEEL_UP else 1):
		return
	super(e)


func strike() -> void:
	if busy() or hero == null:
		return
	super()
	await get_tree().create_timer(0.3).timeout
	court.struck()
	var w := houses.window_ahead(2.4)
	if not w.is_empty():
		houses.smash(w, (w.at - me.position - Vector3(0, 1.2, 0)).normalized())
