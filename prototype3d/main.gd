extends Node3D
## A walkable 3D slice of the game: Twin City from its own map file, with the game's own interface.
## No server: see ui/net.gd for what answers in its place.

const NEW_HERO := true      ## false brings back the Monkey King as he was before
const GRAVITY := 24.0
const RUN := 6.2
const WALK := 2.4
const SNEAK := 1.7
const CRAWL := 0.9
const TWICE := 0.4        ## seconds between two presses of the crouch key that lay him down
const TALL := [2.2, 1.5, 0.78]   ## his height standing, crouching, lying
const EYES := [2.05, 1.45, 0.75]
const GATE := Vector2(46, 31)      ## the blue gate of the city, where the map put it: the way to the war map
const HOME := Vector2(43.2, 33.6)  ## beside it, where nobody stands: here he comes back
const BIG := 1.2374  ## a character against a tile, as in the game's sprites

var map: Dictionary
var spec: Dictionary
var foot: Dictionary
var mats := {}
var noise: ImageTexture
var noise_nor: ImageTexture
var me: CharacterBody3D
var body: Node3D
var hero: Hero
var anim: AnimationPlayer
var cam: Camera3D
var env: Environment
var sun: DirectionalLight3D
var yaw := 1.24
var pitch := -0.12
var dist := 4.6
var want := 4.6
var high := false
var blend := 0.0          ## 0 behind the player, 1 the game's own high camera
var hud: Hud
var world: World
var free := false          ## he asked for the mouse
var stance := 0
var path: Array[Vector2] = []  ## tiles to walk, from a click on the large map
var dummies := {}         ## actor -> its node
var _pressed_c := -9.0
var _eye := 2.05
var _raised := 0.0               ## how far the eye has gone up with him in a great blow
var _act := ""            ## the blow he is in the middle of
var _combo := 0
var _blow_at := -9.0
var _step := 0.0
var _shape: CollisionShape3D
var _prompt: Label
var _help: Label
var _sky := false
var fps: Label
var ui: CanvasLayer
var air := 0.0
var crowns := [[], [], []]  ## the trees at three levels of detail
var lawns: Array[GeometryInstance3D] = []
var face := 1.24
var dodge: Dodge          ## how he gets out of the way of a blow
var _blow := 0            ## which blow this is: one he breaks off does not land
var _shake := 0.0


func _ready() -> void:
	map = JSON.parse_string(FileAccess.get_file_as_string("res://data/map.json"))
	spec = JSON.parse_string(FileAccess.get_file_as_string("res://data/materials.json"))
	foot = JSON.parse_string(FileAccess.get_file_as_string("res://data/objects.json"))
	noise = _noise(false)
	noise_nor = _noise(true)
	_light()
	_ground()
	_objects()
	_grass()
	_bounds()
	world = World.new()
	world.scene = self
	world.map = map
	world.ground = JSON.parse_string(FileAccess.get_file_as_string("res://assets/world/twin_city.json"))
	add_child(world)
	Net.world = world
	_people()
	_player()
	Net.leave_match()
	_screen()
	if Trip.by_gate:
		Trip.by_gate = false
		me.position = Vector3(HOME.x, 0, HOME.y)
		me.reset_physics_interpolation()
		yaw = -PI / 2.0
		face = yaw
	if "--trip" in OS.get_cmdline_user_args():
		Sound.birds(true)
		if not get_tree().root.has_node("TripCheck"):
			get_tree().root.add_child.call_deferred(load("res://trip_check.gd").new())
	elif ["--climb", "--swim", "--forge", "--court", "--warbench", "--win"].any(func(k: String) -> bool: return k in OS.get_cmdline_user_args()):
		get_tree().change_scene_to_file.call_deferred("res://war.tscn")
	elif "--motions" in OS.get_cmdline_user_args():
		await Motions.pictures(self, OS.get_cmdline_user_args()[0].trim_prefix("--out="))
		get_tree().quit()
	elif OS.get_cmdline_user_args().size() > 0:
		var t: Node = load("res://check.gd").new()
		t.set("main", self)
		add_child(t)
	else:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		Sound.birds(true)
		Air.over(self, false)


func _noise(nor: bool) -> ImageTexture:
	var f := FastNoiseLite.new()
	f.frequency = 0.02 if not nor else 0.035
	f.fractal_octaves = 5
	f.seed = 5
	var im := f.get_seamless_image(512, 512)
	if nor:
		im.bump_map_to_normal_map(6.0)
	im.generate_mipmaps(nor)
	var t := ImageTexture.create_from_image(im)
	return t


func _light() -> void:
	sun = DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.9, 0.77)
	sun.light_energy = 2.3
	sun.light_angular_distance = 0.6
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 95.0
	sun.directional_shadow_blend_splits = true
	add_child(sun)
	sun.look_at_from_position(Vector3.ZERO, Vector3(0.35, -0.72, -0.62))
	env = Environment.new()
	var sky := ProceduralSkyMaterial.new()
	sky.sky_top_color = Color("4f86c0")
	sky.sky_horizon_color = Color("c9d6de")
	sky.ground_horizon_color = Color("b4c0b4")
	sky.ground_bottom_color = Color("5c6a50")
	sky.sun_angle_max = 4.0
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.9
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.25
	env.ssao_enabled = true
	env.ssao_radius = 1.2
	env.ssao_intensity = 2.2
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_hdr_threshold = 1.3
	env.fog_enabled = true
	env.fog_density = 0.0022
	env.fog_light_color = Color("c3d0d8")
	env.fog_sky_affect = 0.0
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.2
	env.adjustment_contrast = 1.1
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)


func mat(name_: String) -> Material:
	var key := name_.trim_prefix("x_")
	if mats.has(key):
		return mats[key]
	var p: Dictionary = spec.get(key, {})
	var m := ShaderMaterial.new()
	match p.get("type", ""):
		"photo":
			m = photo(p)
		"leafy":
			m.shader = load("res://shaders/leaf.gdshader")
			m.set_shader_parameter("a", Color(p.cols[0]))
			m.set_shader_parameter("b", Color(p.cols[1]))
			m.set_shader_parameter("c", Color(p.cols[2]))
			if key in ["lily", "petal"]:
				m.set_shader_parameter("sway", 0.0)
				m.set_shader_parameter("round_", 0.0)
		"water":
			m = water(p.col, p.deep, p.wave * 0.3)
		"" when key == "vortex":
			m.shader = load("res://shaders/vortex.gdshader")
		_:
			var c: String = p.get("color", "4fd8ff")
			m.shader = load("res://shaders/plain.gdshader")
			m.set_shader_parameter("color", Color(c))
			m.set_shader_parameter("wear", p.get("wear", 0.2))
			m.set_shader_parameter("metal", p.get("metal", 0.0))
			m.set_shader_parameter("rough", p.get("rough", 0.4))
			m.set_shader_parameter("bump", p.get("bump", 0.0))
			m.set_shader_parameter("size", p.get("scale", 40.0))
			m.set_shader_parameter("emit", p.get("emit", 1.5))
			if key == "spray":
				m.set_shader_parameter("flow", 0.8)
	m.set_shader_parameter("noise_tex", noise)
	m.set_shader_parameter("noise_nor", noise_nor)
	mats[key] = m
	return m


func photo(p: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/photo.gdshader")
	for q: Array in [["diff", "diff"], ["rough_tex", "rough"], ["nor", "nor_gl"]]:
		m.set_shader_parameter(q[0], load("res://assets/tex/%s_%s_1k.jpg" % [p.tex, q[1]]))
	m.set_shader_parameter("tint", Color(p.tint))
	m.set_shader_parameter("size", p.scale)
	m.set_shader_parameter("mixk", p.mix)
	m.set_shader_parameter("bright", p.bright)
	m.set_shader_parameter("bump", p.bump)
	m.set_shader_parameter("vary", p.vary)
	m.set_shader_parameter("rough", p.rough if p.rough != null else -1.0)
	if p.has("brick"):
		m.set_shader_parameter("brick", p.brick)
		m.set_shader_parameter("mortar", p.mortar)
	m.set_shader_parameter("noise_tex", noise)
	return m


func water(c: String, d: String, wave: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/water.gdshader")
	m.set_shader_parameter("col", Color(c))
	m.set_shader_parameter("deep", Color(d))
	m.set_shader_parameter("wave", wave)
	m.set_shader_parameter("noise_tex", noise)
	m.set_shader_parameter("noise_nor", noise_nor)
	return m


func tile(x: int, y: int) -> String:
	return map.tiles[clampi(y, 0, map.height - 1)][clampi(x, 0, map.width - 1)]


func _ground() -> void:
	var pad := 40
	var slab := {"tex": "large_sandstone_blocks_01", "scale": 0.23, "tint": "a59e92", "mix": 0.78, "bright": 1.0, "bump": 0.45, "rough": null, "vary": 0.3, "brick": Vector2(1.5, 1.2), "mortar": 0.03}
	var pave := slab.duplicate()
	pave.merge({"tex": "granite_tile_03", "tint": "66707c", "brick": Vector2(0.9, 0.72), "mortar": 0.025}, true)
	var deck := slab.duplicate()
	deck.merge({"tint": "b8ab98", "brick": Vector2(1.0, 0.8), "mortar": 0.025}, true)
	var soil := {"tex": "leafy_grass", "scale": 0.35, "tint": "4e7a28", "mix": 0.8, "bright": 1.15, "bump": 0.8, "rough": 0.9, "vary": 0.4}
	for s: Array in [["s", photo(slab), 0.0], ["p", photo(pave), 0.0], ["d", photo(deck), 0.0], ["g", photo(soil), 0.0], ["wd", water("2f7f88", "0e3a48", 0.4), -0.75]]:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for y in range(-pad, map.height + pad):
			for x in range(-pad, map.width + pad):
				if tile(x, y) in s[0]:
					for c: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 0), Vector2i(1, 1), Vector2i(0, 1)]:
						st.set_normal(Vector3.UP)
						st.add_vertex(Vector3(x + c.x, s[2], y + c.y))
		st.index()
		var o := MeshInstance3D.new()
		o.mesh = st.commit()
		o.material_override = s[1]
		add_child(o)
	# quay walls along the canal
	var boxes := {"stone": [], "stone2": []}
	for y in range(-pad, map.height + pad):
		for x in range(-pad, map.width + pad):
			if tile(x, y) == "w":
				continue
			for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				if tile(x + d.x, y + d.y) == "w":
					var c := Vector3(x + 0.5 + d.x * 0.5, 0, y + 0.5 + d.y * 0.5)
					var e := Vector3(0.24, 0, 1.0) if d.x else Vector3(1.0, 0, 0.24)
					boxes.stone.append([c + Vector3(0, -0.72, 0), e + Vector3(0, 1.36, 0)])
					boxes.stone2.append([c + Vector3(0, 0.03, 0), e * (Vector3(1.6, 1, 1) if d.x else Vector3(1, 1, 1.6)) + Vector3(0, 0.14, 0)])
	for k: String in boxes:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = BoxMesh.new()
		mm.instance_count = boxes[k].size()
		for i in boxes[k].size():
			mm.set_instance_transform(i, Transform3D(Basis.from_scale(boxes[k][i][1]), boxes[k][i][0]))
		var o := MultiMeshInstance3D.new()
		o.multimesh = mm
		o.material_override = mat(k)
		add_child(o)
	var far := MeshInstance3D.new()
	var pl := PlaneMesh.new()
	pl.size = Vector2(1400, 1400)
	far.mesh = pl
	far.position = Vector3(40, -1.6, 40)
	far.material_override = photo(soil)
	add_child(far)


func _mesh(file: String) -> Array:
	var root: Node = load("res://assets/city/%s.glb" % file).instantiate()
	var out := []
	for q: Node in root.find_children("*", "MeshInstance3D", true, false):
		out.append([q.mesh, mat(q.mesh.surface_get_material(0).resource_name)])
	root.free()
	return out


func _put(parts: Array, at: Vector3, turn := 0.0, from := 0.0, to := 0.0, shadow := true, keep := []) -> void:
	for p: Array in parts:
		var o := MeshInstance3D.new()
		o.mesh = p[0]
		o.material_override = p[1]
		o.position = at
		o.rotation.y = turn
		o.visibility_range_begin = from
		o.visibility_range_end = to
		o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if to > 0.0 or from > 0.0:
			o.lod_bias = 100.0
		else:
			o.lod_bias = 3.0
		keep.append(o)
		add_child(o)


func _objects() -> void:
	var kinds := {}
	for t: String in ["tree_green", "tree_green2", "tree_blossom", "tree_blossom2"]:
		kinds[t] = [_mesh(t + "_lod0"), _mesh(t + "_lod1"), _mesh(t + "_lod2")]
	var n := 0
	for list: Array in [map.objects, map.scenery]:
		for o: Dictionary in list:
			var at := Vector3(o.x, 0, o.y)
			var t: String = o.type
			n += 1
			if t.begins_with("tree"):
				# the same kind of tree is turned, so that no two stand alike; its place is the map's
				var turn := fmod(float(o.x) * 2.7 + float(o.y) * 1.9, TAU)
				_put(kinds[t][0], at, turn, 0.0, 24.0, true, crowns[0])
				_put(kinds[t][1], at, turn, 24.0, 52.0, true, crowns[1])
				_put(kinds[t][2], at, turn, 52.0, 0.0, list == map.objects, crowns[2])
			else:
				if not kinds.has(t):
					kinds[t] = _mesh(t)
				if t.begins_with("bush"):
					_put(kinds[t], at, float(o.x), 0.0, 60.0)
				else:
					_put(kinds[t], at)
			if list == map.objects:
				_solid(t, at)
			if t == "stone_lantern":
				_lamp(at + Vector3(0, 1.45, 0), 0.9, 4.5)
	print("placed %d objects" % n)
	for d in [25.5, 28.5, 31.5]:
		var at := Vector3(d, 0, 22.5)
		var keep := []
		_put(_mesh("training_dummy"), Vector3.ZERO, 0.0, 0.0, 0.0, true, keep)
		var n_ := Node3D.new()
		n_.position = at
		add_child(n_)
		for q: Node3D in keep:
			q.reparent(n_, false)
		_box(at + Vector3(0, 1.1, 0), Vector3(0.8, 2.2, 0.8), 1)
		_name("Training Dummy", at + Vector3(0, 2.55, 0), Color("f4e6b8"))
		dummies[d] = n_


func _lamp(at: Vector3, energy: float, reach: float) -> void:
	var l := OmniLight3D.new()
	l.position = at
	l.light_color = Color(1.0, 0.72, 0.42)
	l.light_energy = energy
	l.omni_range = reach
	l.distance_fade_enabled = true
	l.distance_fade_begin = 30.0
	add_child(l)


func _solid(t: String, at: Vector3) -> void:
	var f: Array = foot[t].footprint
	if t.begins_with("tree"):
		_box(at + Vector3(0, 2, 0), Vector3(0.6, 4, 0.6), 1).add_to_group("tree")
	elif t.begins_with("hall") or t.begins_with("wall"):
		_box(at + Vector3(0, 4, 0), Vector3(f[0], 12, f[1]), 1)       # nobody walks through
		var h := 4.9 if t.begins_with("wall") else 5.2
		_box(at + Vector3(0, h / 2, 0), Vector3(f[0] - 0.6, h, f[1] - 0.6), 2)  # nor does the camera
	elif t == "portal":
		_box(at + Vector3(0, 0.15, 0), Vector3(3.6, 0.3, 3.6), 1)
	elif t.begins_with("stall") or t in ["trade_table", "crate", "barrel"]:
		var body_ := StaticBody3D.new()             # its own shape: one stands on the cloth, not above it
		body_.collision_mask = 0
		for p: Array in _mesh(t):
			var c := CollisionShape3D.new()
			c.shape = p[0].create_trimesh_shape()
			c.shape.backface_collision = true
			body_.add_child(c)
		body_.position = at
		add_child(body_)
	elif not t.begins_with("bush"):
		var hh := 3.0 if t.begins_with("stall") else (1.0 if not t == "stone_lantern" else 2.2)
		_box(at + Vector3(0, hh / 2, 0), Vector3(f[0] * 0.92, hh, f[1] * 0.85), 1)


func _box(at: Vector3, size: Vector3, layer: int) -> StaticBody3D:
	var s := StaticBody3D.new()
	s.collision_layer = layer
	s.collision_mask = 0
	var c := CollisionShape3D.new()
	c.shape = BoxShape3D.new()
	c.shape.size = size
	s.add_child(c)
	s.position = at
	add_child(s)
	return s


func _bounds() -> void:
	var w: float = map.width
	var h: float = map.height
	var g := StaticBody3D.new()
	var c := CollisionShape3D.new()
	c.shape = WorldBoundaryShape3D.new()
	g.collision_layer = 3
	g.add_child(c)
	add_child(g)
	for b: Array in [[Vector3(w / 2, 6, -0.5), Vector3(w, 14, 1)], [Vector3(w / 2, 6, h + 0.5), Vector3(w, 14, 1)], [Vector3(-0.5, 6, h / 2), Vector3(1, 14, h)], [Vector3(w + 0.5, 6, h / 2), Vector3(1, 14, h)]]:
		_box(b[0], b[1], 1)
	for y in int(h):                                               # the canal is not for walking
		var x := 0
		while x < int(w):
			var x0 := x
			while x < int(w) and tile(x, y) == "w":
				x += 1
			if x > x0:
				_box(Vector3((x0 + x) / 2.0, 5, y + 0.5), Vector3(x - x0, 12, 1), 1)
			x += 1


func _grass() -> void:
	var r := RandomNumberGenerator.new()
	r.seed = 3
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 20:
		var a := r.randf() * TAU
		var d := absf(r.randfn(0, 0.17))
		var p := Vector3(cos(a) * d, 0, sin(a) * d)
		var hh := r.randf_range(0.10, 0.27)
		var q := r.randf() * TAU
		var s := Vector3(cos(q), 0, sin(q)) * 0.014
		var lean := Vector3(r.randfn(0, 0.06), 0, r.randfn(0, 0.06))
		var m := lean * 0.4 + Vector3(0, hh * 0.6, 0)
		var pts := [[p - s, 0.0], [p + s, 0.0], [p + s * 0.7 + m, 0.6], [p - s, 0.0], [p + s * 0.7 + m, 0.6], [p - s * 0.7 + m, 0.6], [p - s * 0.7 + m, 0.6], [p + s * 0.7 + m, 0.6], [p + lean + Vector3(0, hh, 0), 1.0]]
		for v: Array in pts:
			st.set_normal(Vector3.UP)
			st.set_uv(Vector2(0, v[1]))
			st.add_vertex(v[0])
	st.index()
	var tuft := st.commit()
	var m2 := ShaderMaterial.new()
	m2.shader = load("res://shaders/grass.gdshader")
	var total := 0
	for cy in range(-2, 12):
		for cx in range(-2, 12):
			var at := []
			for y in range(cy * 8, cy * 8 + 8):
				for x in range(cx * 8, cx * 8 + 8):
					if tile(x, y) != "g":
						continue
					for i in 19:
						at.append(Vector3(x + r.randf_range(-0.1, 1.1) - cx * 8, 0, y + r.randf_range(-0.1, 1.1) - cy * 8))
			if at.is_empty():
				continue
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_custom_data = true
			mm.mesh = tuft
			mm.instance_count = at.size()
			for i in at.size():
				mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, r.randf() * TAU).scaled(Vector3.ONE * r.randf_range(0.7, 1.35)), at[i]))
				mm.set_instance_custom_data(i, Color(r.randf(), 0, 0))
			total += at.size()
			var o := MultiMeshInstance3D.new()
			o.multimesh = mm
			o.material_override = m2
			o.position = Vector3(cx * 8, 0, cy * 8)
			o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			o.visibility_range_end = 52.0
			lawns.append(o)
			add_child(o)
	print("grass tufts %d" % total)


func _who(kind: String) -> Array:
	var n: Node3D = load("res://assets/who/%s.glb" % kind).instantiate()
	n.scale = Vector3.ONE * BIG
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/who.gdshader")
	for q: Array in [["albedo", "albedo"], ["rough", "rough"], ["metal", "metal"], ["alpha", "alpha"], ["nor", "normal"]]:
		m.set_shader_parameter(q[0], load("res://assets/who/%s_%s.png" % [kind, q[1]]))
	for q: Node in n.find_children("*", "MeshInstance3D", true, false):
		q.material_override = m
	var a: AnimationPlayer = n.find_children("*", "AnimationPlayer", true, false)[0]
	for c: String in a.get_animation_list():
		a.get_animation(c).loop_mode = Animation.LOOP_LINEAR
	return [n, m, a]


## Everyone of the game's city, where the game puts them, with what they sell and say.
func _people() -> void:
	var list: Array = JSON.parse_string(FileAccess.get_file_as_string("res://data/game.json")).npcs
	var id := 100
	for p: Dictionary in list:
		id += 1
		var w := _who(p.model)
		w[0].position = Vector3(p.x, 0, p.y)
		w[0].rotation.y = atan2(p.face[0], p.face[1]) + (fmod(id * 1.7, 2.4) - 1.2 if p.title == "" else 0.0)
		add_child(w[0])
		w[2].play("idle")
		w[2].seek(fmod(id * 0.7, 2.0))
		_box(Vector3(p.x, 1, p.y), Vector3(0.7, 2, 0.7), 1)
		if p.title:
			Says.tag(self, p, Vector3(p.x, 2.55, p.y))
		var a := Actor.new()
		a.info = {"id": id, "kind": "npc", "name": p.name, "model": p.model, "npc": p, "level": 1}
		a.tile = Vector2(p.x, p.y)
		a.node = w[0]
		world.actors[id] = a


func _hero() -> void:
	hero = Hero.new()
	hero.scale = Vector3.ONE * 1.12
	body = hero
	anim = hero.anim
	me.add_child(body)
	hero.reach.main = self
	hero.reach.struck = _struck
	body.rotation.y = face
	anim.playback_default_blend_time = 0.18
	anim.play("idle")


## Another hero in his place, where he stands. Not in a match, and not in the middle of a move.
func change_hero(who: String) -> bool:
	if hero == null or Net.match_on or busy() or who not in Hero.there():
		return false
	if who != hero.kind:
		Hero.choose(who)
		hero.queue_free()
		_hero()
	return true


func _name(text: String, at: Vector3, color: Color) -> Label3D:
	var l := Label3D.new()
	l.text = text
	l.font_size = 38
	l.fixed_size = true
	l.pixel_size = 0.00048
	l.outline_size = 12
	l.no_depth_test = false
	l.modulate = color
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.position = at
	l.visibility_range_end = 30.0
	add_child(l)
	return l


func _player() -> void:
	dodge = Dodge.new()
	dodge.main = self
	add_child(dodge)
	me = CharacterBody3D.new()
	me.collision_layer = 4
	me.collision_mask = 1
	me.floor_snap_length = 0.3
	var c := CollisionShape3D.new()
	c.shape = CapsuleShape3D.new()
	c.shape.radius = 0.38
	c.shape.height = 2.2
	c.position.y = 1.1
	me.add_child(c)
	_shape = c
	me.position = Vector3(22.9, 0, 29.6)
	add_child(me)
	if NEW_HERO:
		_hero()
	else:
		var w := _who("monkey_king_m")
		body = w[0]
		anim = w[2]
		me.add_child(body)
		body.rotation.y = face
		anim.playback_default_blend_time = 0.18
		anim.play("idle")
	cam = Camera3D.new()
	cam.far = 500.0
	cam.near = 0.08
	cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(cam)
	cam.make_current()
	yaw = face


func _screen() -> void:
	var s := Net.begin()
	var a := Actor.new()
	a.info = {"id": 1, "kind": "player", "name": "yayaa", "class": "monkey_king", "model": "monkey_king_m", "hp": s.stats.hp, "max_hp": s.stats.max_hp, "level": s.stats.level}
	world.actors[1] = a
	for d: float in dummies:
		var q := Actor.new()
		var id := 200 + int(d)
		q.info = {"id": id, "kind": "monster", "monster": "training_dummy", "name": "Training Dummy", "model": "training_dummy", "level": Net.game.dummy.level, "hp": int(Net.game.dummy.hp), "max_hp": int(Net.game.dummy.hp)}
		q.tile = Vector2(d, 22.5)
		q.node = dummies[d]
		world.actors[id] = q
	ui = CanvasLayer.new()
	add_child(ui)
	var root := Control.new()
	root.theme = UiSkin.build()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(root)
	hud = Hud.new()
	hud.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(hud)
	hud.setup(world, s)
	Net.hud = hud
	fps = Label.new()
	fps.position = Vector2(860, 8)
	fps.add_theme_constant_override("outline_size", 6)
	fps.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	ui.add_child(fps)
	_prompt = _line(790)
	_help = _line(868)
	Says.over(self)
	var help := _help
	var tw := help.create_tween()
	tw.tween_interval(16.0)
	tw.tween_property(help, "modulate:a", 0.0, 1.5)


func _line(y: float) -> Label:
	var l := Label.new()
	l.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	l.offset_left = -700
	l.offset_right = 700
	l.offset_top = y - 1080
	l.offset_bottom = y - 1040
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_constant_override("outline_size", 8)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	ui.add_child(l)
	return l


## The mouse is out when he asked for it, when a window is open, and while he writes.
func mouse_out() -> bool:
	return free or hud.windows.any_open() or hud.typing()


func _unhandled_input(e: InputEvent) -> void:
	var out := mouse_out()
	if e is InputEventMouseMotion:
		if not out or e.button_mask & MOUSE_BUTTON_MASK_RIGHT:
			yaw -= e.relative.x * 0.0028
			pitch = clampf(pitch - e.relative.y * 0.0022, -1.25, 0.55)
	elif e is InputEventMouseButton and e.pressed:
		if e.button_index == MOUSE_BUTTON_WHEEL_UP:
			want = maxf(want * 0.88, 2.2)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			want = minf(want * 1.13, 14.0)
		elif e.button_index == MOUSE_BUTTON_LEFT:
			if out:
				_click(e.position)
			else:
				if dodge.on != "":
					dodge.after = true                 # he strikes as he comes up from the roll
				else:
					strike()
		else:
			_do(Keys.find(-e.button_index))
	elif e is InputEventKey and e.pressed and not e.echo:
		if e.physical_keycode == KEY_ESCAPE:
			if not hud.windows.close_top():
				if free:
					free = false
				else:
					hud.windows.toggle("system")
		elif e.physical_keycode == KEY_F11:
			var w := get_window()
			w.mode = Window.MODE_WINDOWED if w.mode != Window.MODE_WINDOWED else Window.MODE_FULLSCREEN
		else:
			_do(Keys.find(e.physical_keycode))


func _do(what: String) -> void:
	match what:
		"": return
		"mouse":
			if mouse_out():
				free = false
				while hud.windows.close_top():
					pass
			else:
				free = true
		"camera": set_high(not high)
		"hide": ui.visible = not ui.visible
		"talk":
			var a := world.near_npc(4.5)
			if at_gate():
				Trip.go("war")
			elif a:
				Net.send("talk", {"id": a.info.id})
		"crouch": crouch()
		"stow":
			if hero:
				hero.stow.toggle()
		"dodge": dodge.press(Vector2(_held("right") - _held("left"), _held("forward") - _held("back")), _held("run") > 0.0)
		_: hud.act(what)


func at_gate() -> bool:
	return map.id == "twin_city" and Vector2(me.position.x, me.position.z).distance_to(GATE) < 2.9


## Once: down on his haunches, or up again. Twice quickly: flat on the ground.
func crouch() -> void:
	if _act != "" or not me.is_on_floor():
		return
	var now := Time.get_ticks_msec() / 1000.0
	if now - _pressed_c < TWICE and stance != 2:
		set_stance(2)
		_pressed_c = -9.0
		return
	_pressed_c = now if stance != 2 else -9.0
	set_stance(1 if stance == 0 else 0)


func set_stance(to: int) -> void:
	if to < stance:                             # is there room above his head
		var q := PhysicsRayQueryParameters3D.create(me.position + Vector3(0, 0.3, 0), me.position + Vector3(0, TALL[to], 0), 1)
		if get_world_3d().direct_space_state.intersect_ray(q):
			return
	stance = to
	_shape.shape.height = TALL[to]
	_shape.position.y = TALL[to] / 2.0


## A click on the city with the mouse out: whoever stands there is spoken to.
func _click(at: Vector2) -> void:
	var best: Actor
	var near := 70.0
	for a: Actor in world.actors.values():
		if a == world.me() or cam.is_position_behind(a.node.position):
			continue
		var d := cam.unproject_position(a.node.position + Vector3(0, 1.2, 0)).distance_to(at)
		if d < near:
			near = d
			best = a
	if best and best.is_npc():
		Net.send("talk", {"id": best.info.id})
	elif best:
		world.target_id = int(best.info.id)


func busy() -> bool:
	return _act != ""


## The plain blow: three that follow one another.
func strike() -> void:
	if busy() or hero == null:
		return
	var now := Time.get_ticks_msec() / 1000.0
	_combo = (_combo + 1) % 3 if now - _blow_at < 1.4 else 0
	_blow_at = now
	_play("attack%d" % (_combo + 1), [0.5, 0.5, 0.6][_combo])
	Sound.any("swing", 0.0, -6.0)
	var mine := _blow
	await get_tree().create_timer(Blows.lands(hero.style(), _act)).timeout
	if mine != _blow:
		return
	_hit(Net.reach, 100.0, 1.0)


## The step he takes with a blow, as a speed. He does not step off an edge with it.
func _carried(dt: float) -> Vector3:
	var go := hero.reach.step() / dt
	if go.length() > 0.2 and me.is_on_floor():
		var at := me.position + go.normalized() * 0.45 + Vector3(0, 0.6, 0)
		if get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(at, at + Vector3(0, -1.9, 0), 1)).is_empty():
			return Vector3.ZERO
	return go


## His weapon met a wall or a tree: chips or sparks, and the sound of it.
func _struck(at: Vector3, off: Vector3, what: Object) -> void:
	var tree: bool = what is CollisionObject3D and what.get_child_count() > 0 and what.get_child(0) is CollisionShape3D and (what.get_child(0).shape is CylinderShape3D or what.is_in_group("tree"))
	Sound.any("wood" if tree else "clash", 0.0, -5.0)
	shake(0.35)
	_sparks(at + off * 0.05, off, 10, Color(0.42, 0.29, 0.17) if tree else Color(1.0, 0.72, 0.3))


## Out of a roll he comes up with the staff going all round.
func rising() -> void:
	if busy() or hero == null:
		return
	_play("sweep", 0.5)
	Sound.any("swing")
	var mine := _blow
	await get_tree().create_timer(Blows.lands(hero.style(), "sweep")).timeout
	if mine == _blow:
		_ring(dodge.say.rising_reach, Color(1.0, 0.8, 0.4))
		_hit(dodge.say.rising_reach, 360.0, dodge.say.rising_power)


## He is hurt. In the city nobody dies of it; the war map has its own way.
func wound(n: float) -> void:
	if "ring" in self:
		get("ring").hurt(n)
		shake(1.5)
		return
	Net.hp = maxf(1.0, Net.hp - n)
	_number(me.position + Vector3(0, 2.3, 0), str(roundi(n)), false)
	Sound.any("hurt", 0.0, -6.0)
	shake(1.5)
	Net.refit()


func shake(k: float) -> void:
	_shake = maxf(_shake, k * float(dodge.say.shake))


## A blow that lands has weight: for a blink the staff stays in what it struck, and it sparks.
func _weight(at: Vector3, power: float) -> void:
	shake(0.5 + power * 0.5)
	var mine := _blow
	anim.speed_scale = 0.05
	get_tree().create_timer(float(dodge.say.hold_s) * minf(1.0 + 0.3 * power, 2.0)).timeout.connect(func() -> void:
		if mine == _blow and _act != "":
			anim.speed_scale = 1.0)
	var back := (me.position - at).normalized()
	_sparks(at + Vector3(0, 1.25, 0) + back * 0.35, back, 12 + int(6.0 * power), Color(1.0, 0.72, 0.3))


func _sparks(at: Vector3, way: Vector3, n: int, tone: Color) -> void:
	var p := CPUParticles3D.new()
	p.amount = n
	p.one_shot = true
	p.explosiveness = 1.0
	p.lifetime = 0.35
	var m := BoxMesh.new()
	m.size = Vector3(0.012, 0.11, 0.012)
	var k := StandardMaterial3D.new()
	k.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	k.albedo_color = tone
	m.material = k
	p.mesh = m
	p.particle_flag_align_y = true
	p.direction = way + Vector3(0, 0.5, 0)
	p.spread = 60.0
	p.initial_velocity_min = 2.5
	p.initial_velocity_max = 6.5
	p.scale_amount_min = 0.4
	p.position = at
	add_child(p)
	p.emitting = true
	p.finished.connect(p.queue_free)


## A skill, after the rules allowed it.
func perform(name: String, s: Dictionary) -> void:
	if hero == null:
		return
	hero.fight = 1.6
	if Feats.knows(hero, name):
		await Feats.run(self, name, s)
		return
	var mine := _blow + 1
	match name:
		"staff_jab":
			_play("jab", 0.35)
			Sound.any("swing")
			await get_tree().create_timer(Blows.lands(hero.style(), "jab")).timeout
			if mine != _blow:
				return
			_hit(Net.reach + 0.8, 50.0, s.power)
		"sweeping_staff":
			_play("sweep", 0.5)
			Sound.any("swing")
			await get_tree().create_timer(Blows.lands(hero.style(), "sweep")).timeout
			if mine != _blow:
				return
			_ring(s.radius, Color(1.0, 0.8, 0.4))
			_hit(s.radius, 360.0, s.power)
		"reaping_arc":
			_play("attack2", 0.5)
			Sound.any("swing")
			await get_tree().create_timer(Blows.lands(hero.style(), "attack2")).timeout
			if mine != _blow:
				return
			_hit(Net.reach + 0.5, s.angle, s.power)
		"pillar_slam", "heaven_pillar":
			if name == "heaven_pillar":
				hero.grow(2.4)
			elif not Net.buffs.has("staff_grow"):
				hero.grow(1.5)
			_play("slam", 0.55)
			Sound.play("leap")
			await get_tree().create_timer(Blows.lands(hero.style(), "slam")).timeout
			_ring(s.radius, Color(1.0, 0.75, 0.3))
			Sound.any("clash")
			_hit(s.radius, 360.0, s.power)
			await get_tree().create_timer(0.5).timeout
			hero.grow(1.45 if Net.buffs.has("staff_grow") else 1.0)
		_:
			_play("raise", 0.4)
			Sound.play("buff")
			await get_tree().create_timer(0.3).timeout
			_ring(1.6, Color(1.0, 0.9, 0.55))
			if name == "staff_grow":
				hero.grow(1.45)
				await get_tree().create_timer(float(s.duration_s)).timeout
				if not Net.buffs.has("staff_grow"):
					hero.grow(1.0)
			elif name == "clone_call":
				hud.say("system", "The copies themselves are not in this 3D trial yet.")


func _play(clip: String, _at: float) -> void:
	if stance:
		set_stance(0)
	path.clear()
	_act = clip
	_blow += 1
	anim.speed_scale = 1.0
	anim.play(clip, 0.08)


func _hit(far: float, wide: float, power: float) -> void:
	var at := Vector2(me.position.x, me.position.z)
	power *= dodge.spend()
	var felt := false
	for a: Actor in world.actors.values():
		if not a.is_monster() or not a.is_alive():
			continue
		var d := a.tile - at
		if d.length() > far + 0.5 or (wide < 360.0 and rad_to_deg(absf(angle_difference(face, atan2(d.x, d.y)))) > wide / 2.0):
			continue
		var chest := me.position + Vector3(0, 1.3, 0)
		var wall := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(chest, a.node.global_position + Vector3(0, 1.1, 0), 1))
		if wall and wall.position.distance_to(a.node.global_position + Vector3(0, 1.1, 0)) > 0.7:
			continue                                   # no blow goes through a wall
		var b := Net.blow(a, power)
		world.target_id = int(a.info.id)
		Sound.any("wood")
		if not felt:
			felt = true
			_weight(a.node.position, power)
		_number(a.node.position + Vector3(randf_range(-0.3, 0.3), 2.0, 0), str(b[0]), b[1])
		var away := Vector3(d.y, 0, -d.x).normalized()
		var tw := a.node.create_tween()
		if a.is_alive():
			tw.tween_method(func(v: float) -> void: dodge.pose(a, away, v), 0.22, 0.0, 0.5).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
			dodge.answer(a)
		else:
			tw.tween_method(func(v: float) -> void: dodge.pose(a, away, v), 0.0, 1.5, 0.5).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
			tw.tween_interval(float(Net.game.dummy.respawn_s))
			tw.tween_callback(func() -> void:
				dodge.pose(a, Vector3.ZERO, 0.0, 0.0)
				a.info.hp = a.info.max_hp)


func _number(at: Vector3, text: String, crit: bool) -> void:
	var l := _name(text, at, Color("ffd24a") if crit else Color.WHITE)
	l.no_depth_test = true
	l.scale = Vector3.ONE * (1.6 if crit else 1.2)
	var tw := l.create_tween().set_parallel()
	tw.tween_property(l, "position:y", at.y + 1.1, 0.8).set_ease(Tween.EASE_OUT)
	tw.tween_property(l, "modulate:a", 0.0, 0.35).set_delay(0.45)
	tw.chain().tween_callback(l.queue_free)


func _ring(r: float, c: Color) -> void:
	var o := MeshInstance3D.new()
	var t := TorusMesh.new()
	t.inner_radius = 0.9
	t.outer_radius = 1.0
	o.mesh = t
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_color = c
	o.material_override = m
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	o.position = me.position + Vector3(0, 0.12, 0)
	o.scale = Vector3(0.3, 0.5, 0.3)
	add_child(o)
	var tw := o.create_tween().set_parallel()
	tw.tween_property(o, "scale", Vector3(r, 0.5, r), 0.4).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.tween_property(m, "albedo_color:a", 0.0, 0.4)
	tw.chain().tween_callback(o.queue_free)


func set_high(on: bool) -> void:
	high = on                                   # from up there every tree in sight is a near one
	for q: GeometryInstance3D in crowns[0]:
		q.visibility_range_end = 78.0 if on else 24.0
	for q: GeometryInstance3D in crowns[1]:
		q.visibility_range_begin = 78.0 if on else 24.0
		q.visibility_range_end = 100.0 if on else 52.0
	for q: GeometryInstance3D in crowns[2]:
		q.visibility_range_begin = 100.0 if on else 52.0
	for q in lawns:
		q.visibility_range_end = 85.0 if on else 52.0


func _held(action: String) -> float:
	return 1.0 if Keys.held(action) and not hud.typing() else 0.0


var steer := Vector3.ZERO  ## the check drives the player through these
var hop := false
var fast := false
var gone := false               ## his life has run out


func _physics_process(dt: float) -> void:
	if me == null:
		return
	var mv := Vector2(_held("right") - _held("left"), _held("forward") - _held("back"))
	if _act != "" and not anim.is_playing():
		_act = ""
	var turn := lerp_angle(yaw, PI * 1.25, 1.0) if high else yaw
	var fwd := Vector3(sin(turn), 0, cos(turn))
	var dir := (fwd * mv.y + Vector3(-fwd.z, 0, fwd.x) * mv.x)
	if steer != Vector3.ZERO:
		dir = steer
	if dir.length() > 0.1:
		path.clear()
	elif not path.is_empty():
		var to := path[0] - Vector2(me.position.x, me.position.z)
		if to.length() < 0.35:
			path.pop_front()
		dir = Vector3(to.x, 0, to.y)
	if _act != "":
		dir = Vector3.ZERO                         # he stands while he strikes
	dir = dir.normalized() if dir.length() > 0.1 else Vector3.ZERO
	var hurry := fast or _held("run") > 0.0 or not path.is_empty()
	if hurry and dir != Vector3.ZERO and stance:
		set_stance(0)
	var speed: float = [RUN if hurry else WALK, SNEAK, CRAWL][stance]
	var v := me.velocity
	var flat := Vector3(v.x, 0, v.z).lerp(dir * speed, 1.0 - exp(-dt * (14.0 if me.is_on_floor() else 3.0)))
	var away := dodge.step(dt)
	if dodge.on != "":
		flat = away
	elif hero and _act != "":
		flat = _carried(dt)
	v = Vector3(flat.x, v.y - GRAVITY * dt, flat.z)
	if me.is_on_floor():
		v.y = 0.0
		if (_held("jump") or hop) and stance:
			hop = false
			set_stance(0)
		elif (_held("jump") or hop) and _act == "" and not _sky:
			hop = false
			v.y = 10.6
			_sky = true
		elif not _held("jump"):
			_sky = false                           # one press, one jump
	me.velocity = v
	me.move_and_slide()
	if hero and _act != "" and hero.reach.push != Vector3.ZERO:
		me.move_and_collide(hero.reach.push.limit_length(7.0 * dt))      # an arm or his head is in the wall: he stands back from it
	if dir != Vector3.ZERO:
		face = lerp_angle(face, atan2(dir.x, dir.z), 1.0 - exp(-dt * 13.0))
	body.rotation.y = face
	var real := Vector2(me.velocity.x, me.velocity.z).length()
	if hero:
		hero.wind(me.get_real_velocity())
		hero.steps.on = me.is_on_floor() and stance != 2 and _act not in Feats.HIGH and (dodge.on == "" or dodge.on.begins_with("slip"))
		hero.steps.lies = me.is_on_floor() and _act not in Feats.HIGH and dodge.on == ""
	air = 0.0 if me.is_on_floor() else air + dt
	var mine := world.me()
	mine.tile = Vector2(me.position.x, me.position.z)
	mine.yaw = face
	if _act != "":
		return
	if gone:                                       # he goes down once, and stays there
		if hero and anim.assigned_animation != Collapse.CLIP:
			anim.speed_scale = 1.0
			anim.play(Collapse.CLIP, 0.12)
		return
	var clip := "idle"
	var rate := 1.0
	if stance == 2:
		clip = "crawl" if real > 0.2 else "prone"
		rate = real / CRAWL if real > 0.2 else 1.0
	elif stance == 1:
		clip = "sneak" if real > 0.3 else "crouch"
		rate = real / SNEAK if real > 0.3 else 1.0
	elif air > 0.08:
		clip = "jump"
	elif real > 3.6:
		clip = "run"
		rate = real / RUN * 1.12
	elif real > 0.35:
		clip = "walk"
		rate = real / WALK * 1.15
	if not anim.has_animation(clip):
		clip = "idle"
	if anim.current_animation != clip:
		anim.play(clip, 0.3 if stance or clip == "idle" else -1.0)
	if clip == "jump" and hero:                    # where he is in it follows how fast he rises or falls
		rate = clampf((Leap.at(me.velocity.y) - anim.current_animation_position) * 12.0, -4.0, 4.0)
	anim.speed_scale = rate
	if air == 0.0 and real > 0.6 and stance != 2:
		_step += dt * (3.1 if clip == "run" else 1.9)
		if _step > 1.0:
			_step = 0.0
			Sound.play({"g": "step_grass", "d": "step_wood"}.get(tile(int(me.position.x), int(me.position.z)), "step_stone"), 0.0, -14.0 if stance else -8.0)


func _process(dt: float) -> void:
	if me == null:
		return
	blend = move_toward(blend, 1.0 if high else 0.0, dt * 1.6)
	var k := smoothstep(0.0, 1.0, blend)
	dist = lerpf(dist, want, 1.0 - exp(-dt * 10.0))
	var at := me.get_global_transform_interpolated().origin
	# behind the shoulder
	var look := Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
	var side := Vector3(-cos(yaw), 0, sin(yaw))
	_eye = lerpf(_eye, EYES[stance], 1.0 - exp(-dt * 8.0))
	_raised = lerpf(_raised, Feats.rise(self), 1.0 - exp(-dt * 9.0))      # a great blow carries him up: the eye goes with him, and back
	var pivot := at + Vector3(0, _eye + _raised * 0.62, 0) + side * minf(0.55, dist * 0.12)
	var eye := pivot - look * (dist + _raised * 0.8)
	var ray := PhysicsRayQueryParameters3D.create(pivot, eye, 2)
	var hit := get_world_3d().direct_space_state.intersect_ray(ray)
	if hit:
		eye = hit.position + look * 0.25
	eye.y = maxf(eye.y, 0.25)
	# the game's own camera: from the south-east corner of the screen's diamond, 30 degrees up
	var far_look := Vector3(-1, -0.8165, -1).normalized()
	var far_eye := at + Vector3(0, 1, 0) - far_look * 46.0
	cam.fov = lerpf(58.0, 17.0, k)
	var q := Basis.looking_at(look).get_rotation_quaternion().slerp(Basis.looking_at(far_look).get_rotation_quaternion(), k)
	cam.global_transform = Transform3D(Basis(q), eye.lerp(far_eye, k * k))
	if _shake > 0.0005:
		var w := Time.get_ticks_msec() / 1000.0
		cam.rotate_object_local(Vector3.RIGHT, _shake * sin(w * 71.0))
		cam.rotate_object_local(Vector3.UP, _shake * 0.7 * sin(w * 57.0 + 1.0))
		_shake *= exp(-dt * 11.0)
	env.fog_density = lerpf(0.0022, 0.0002, k)
	if OS.get_cmdline_user_args().is_empty():
		var mode := Input.MOUSE_MODE_VISIBLE if mouse_out() else Input.MOUSE_MODE_CAPTURED
		if Input.mouse_mode != mode:
			Input.mouse_mode = mode
	_help.visible = not hud.windows.any_open()
	var who := world.near_npc(4.5)
	_prompt.text = "%s   %s" % [Keys.long("talk"), ("Trade with " if who.info.npc.role == "shop" else "Talk to ") + who.info.name] if who and not hud.windows.any_open() else ""
	if at_gate() and not hud.windows.any_open():
		_prompt.text = "%s   Enter Bellfall" % Keys.long("talk")
	fps.text = "%d FPS" % Engine.get_frames_per_second()
