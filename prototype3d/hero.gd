class_name Hero
extends Node3D
## The Monkey King: two bodies on one skeleton, in plain cloth and in full armour, both made in Tripo from Ahmed's pictures.
## He starts in plain cloth. What he wears on his gear (helmet, armour, boots) is what shows on him, and the level shows in the metal.
## Everything that may be tuned is in this list.

const LOOK := {
	"rim": 0.0,              # light along his edge, 0 = none: on the wide cape it broke into blots
	"lift": 0.07,            # how much of his own colour stays when he stands in the shade
	"glow_idle": 0.0,        # the staff's own light at rest
	"glow_fight": 1.0,       # and while fighting
	"contact": 0.8,         # darkness of the shadow right under his feet
	"bump": 1.0,
}
## stiffness pulls back to shape, drag eats speed, gravity pulls down
const SWING := {
	"cape": {"stiffness": 2.0, "drag": 0.6, "gravity": 1.5, "radius": 0.035},
	"plume": {"stiffness": 2.6, "drag": 0.30, "gravity": 0.0, "radius": 0.01},
	"tail": {"stiffness": 1.7, "drag": 0.34, "gravity": 0.6, "radius": 0.027},
}
const BOW := 0.09              ## m more room for his back under the cape when he bends low
const GUST := 2.2              ## and the most it may ever blow, so the cape never flies flat
const WIND := 0.65             ## how hard his own speed blows on cape, plumes and tail
static var astray := false      ## the old mistake, wind in the world's directions: only for the test, which has to notice it
const CHAINS := {"cape": 6, "plume": 2, "tail": 1}
const JOINTS := {"cape": 7, "plume": 7, "tail": 8}

## Who may be played: where he is kept, and which cloth of his swings. All stand on the same bones and have the same moves.
const WHO := {"monkey": {"name": "Monkey King", "file": "res://assets/hero3/hero.glb", "swings": ["cape", "plume", "tail"]},
	"trojan": {"name": "Trojan", "file": "res://assets/trojan/hero.glb", "swings": ["cape"]}}
## What may show on him: its name, the gear it comes with, and the level that gear must have. He may hide any of it.
const WEAR := {"helmet": ["Helmet", "helmet", 1], "plume": ["Feathers", "helmet", 3], "armor": ["Armour", "armor", 1], "cape": ["Cape", "armor", 3], "boots": ["Boots", "boots", 1]}
const FIRST := ["helmet_iron", "armor_padded", "boots_hide"]       ## level 1; names that end in _2 are level 3, all others 2
const PART_OF := {"a_head": "helmet", "a_plume": "helmet", "a_body": "armor", "a_cowl": "armor", "a_cape": "armor", "a_boot": "boots",
	"staff": "weapon", "t_sabre_r": "weapon", "t_sabre_l": "weapon", "t_body": "armor", "t_cape": "armor"}
## the metal of each level: old iron, steel, and the gold it was made with
## How each level looks: 1 old brown iron and undyed cloth, 2 clean steel and blue cloth, 3 red and gold as it was made, and alive.
const METAL := [Color(0.62, 0.50, 0.42), Color(0.58, 0.45, 0.36), Color(0.86, 0.95, 1.08), Color(1, 1, 1)]
const DYE := [Color(0.50, 0.40, 0.29), Color(0.50, 0.40, 0.29), Color(0.13, 0.24, 0.50), Color(1, 1, 1)]
const WORN := [1.0, 1.0, 0.0, 0.0]
const LIVING := [Color(0, 0, 0), Color(0, 0, 0), Color(0.03, 0.07, 0.14), Color(0.75, 0.42, 0.10)]
const BRIGHT := [Color(0, 0, 0), Color(0.5, 0.42, 0.34), Color(0.35, 0.65, 1.3), Color(1.6, 0.95, 0.3)]      ## the flash when it goes on
const WARDROBE := "user://look.cfg"

const ONCE := ["attack1", "attack2", "attack3", "jab", "sweep", "slam", "raise", "roll", "rollback", "dive", "slipl", "slipr"]

static var who := "monkey"     ## the one the player chose
var kind := ""                  ## and the one this is
var arm := ""                   ## "sword" when he holds one (arms.gd)
var _back: Array[Node3D] = []   ## his sabres as they hang on his back while his hands are busy
var anim: AnimationPlayer
var fire: Blaze
var cape_cloth: ShaderMaterial      ## the cape he won, when he wears it
var stow: Stow                 ## his weapon on his back
var reach: Reach               ## keeps him and his weapon out of walls
var skel: Skeleton3D
var springs: SpringBoneSimulator3D
var mats := {}
var parts := {}                 ## name of a piece or a body part -> its mesh
static var off := {}            ## the pieces he has taken off
static var _read := false
var feet: Array[Decal] = []
var fight := 0.0
var steps: Feet
var _gear := {"?": 0}           ## the gear he was last dressed by
var _rank_was := {}             ## slot -> its level when he was last dressed
var _last := Vector3.ZERO
var bow := 0.0                  ## how low he bends, 0..1
var _waist := {}                ## what keeps the cape off his hips and belly, and how thick it is when he stands
var _pull := Vector3.ZERO
var speed := 0.0


## Those whose model is in this copy of the game.
static func there() -> Array:
	return WHO.keys().filter(func(k: String) -> bool: return ResourceLoader.exists(WHO[k].file))


func _init() -> void:
	_remember()
	if who not in there():
		who = "monkey"
	add_to_group("hero")
	kind = who
	var n: Node3D = load(WHO[kind].file).instantiate()
	add_child(n)
	skel = n.find_children("*", "Skeleton3D", true, false)[0]
	anim = n.find_children("*", "AnimationPlayer", true, false)[0]
	Blows.give(anim, kind)
	for c: String in anim.get_animation_list():
		anim.get_animation(c).loop_mode = Animation.LOOP_NONE if c in ONCE or c in Blows.MORE else Animation.LOOP_LINEAR
	for q: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		for i in q.mesh.get_surface_count():
			q.set_surface_override_material(i, _stuff(q.mesh.surface_get_material(i).resource_name.trim_prefix("x_"), PART_OF.get(String(q.name), "")))
		q.extra_cull_margin = 1.0
		q.lod_bias = 4.0
		parts[String(q.name)] = q
	show_wear()


func _learn() -> void:                      # poses are worked out on his bones, and those stand still outside the tree
	var now := anim.current_animation
	Leap.give(anim, skel)
	Collapse.give(anim, skel)
	if now:
		anim.play(now)


func _stuff(kind: String, slot := "") -> ShaderMaterial:
	if mats.has(kind + slot):
		return mats[kind + slot]
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/hero.gdshader")
	for t: String in ["albedo", "normal", "rmg"]:
		m.set_shader_parameter(t, load("%s/%s_%s.png" % [String(WHO[self.kind].file).get_base_dir(), kind, t]))
	m.set_shader_parameter("rim", LOOK.rim)
	m.set_shader_parameter("lift", 0.0 if kind == "staff" else LOOK.lift)
	m.set_shader_parameter("bump", LOOK.bump)
	mats[kind + slot] = m
	return m


## 0 when he has none, then 1 weak, 2 middling, 3 strong.
static func level(slot: String) -> int:
	var item: String = Net.own.get("gear", {}).get(slot, "")
	if slot == "weapon":                       # theirs are counted from 1: pole_1, pole_2, pole_3
		return 0 if item == "" else clampi(int(item.get_slice("_", item.get_slice_count("_") - 1)), 1, 3)
	return 0 if item == "" else 1 if item in FIRST else 3 if item.ends_with("_2") else 2


static func shows(piece: String) -> bool:
	return level(WEAR[piece][1]) >= int(WEAR[piece][2]) and not off.has(piece)


## His armour over his plain cloth, piece by piece. Each part of him is there exactly once.
func show_wear() -> void:
	_gear = Net.own.get("gear", {}).duplicate()
	for slot: String in ["helmet", "armor", "boots", "weapon"]:
		_rank(slot)
	if kind != "monkey":
		return                                     # his armour and his body are one piece: it changes only its metal and its cloth
	var on := {}
	for k: String in WEAR:
		on[k] = shows(k)
	var won := Prize.worn()                        # the cape he won goes over whatever he wears
	var cape: bool = on.cape and on.armor or won
	var see := {"a_head": on.helmet, "b_head": not on.helmet, "a_plume": on.plume and on.helmet, "a_body": on.armor, "a_cowl": on.armor or won, "b_body": not on.armor,
		"a_boot": on.boots, "b_boot": not on.boots, "b_knee": on.armor and not on.boots, "a_cape": cape, "a_tail": cape, "b_tail": not cape}
	for k: String in see:
		parts[k].visible = see[k]


## Dresses one of the four in its level's metal and cloth, and lets it flash when it is better than what was there.
func _rank(slot: String) -> void:
	var n := level(slot)
	if kind != "monkey" and Net.home.is_empty():
		n = 3                                      # in the city the others stand as they were made; in a match all begin with little
	elif slot == "weapon" and Net.home.is_empty():
		n = 3
	for k: String in mats:
		if not k.ends_with(slot):
			continue
		var m: ShaderMaterial = mats[k]
		m.set_shader_parameter("metal_tint", METAL[n])
		m.set_shader_parameter("gilt", 1.0 if n == 3 else 0.0)
		m.set_shader_parameter("dye", DYE[n])
		m.set_shader_parameter("dyed", 0.0 if n == 3 or slot == "helmet" else 1.0)      # a helmet has his face in it
		m.set_shader_parameter("worn", WORN[n])
		m.set_shader_parameter("crown", 1.0 if slot == "helmet" else 0.0)
		m.set_shader_parameter("living", LIVING[n])
		if is_inside_tree() and n > int(_rank_was.get(slot, 9)):
			var c: Color = BRIGHT[n]
			var tw := create_tween()
			tw.tween_method(func(q: float) -> void: m.set_shader_parameter("flash", Color(c.r * q, c.g * q, c.b * q)), 1.0, 0.0, 0.7).set_ease(Tween.EASE_IN)
	_rank_was[slot] = n


## The cape he won (prize.gd) in the place of his own, or his own again.
func drape() -> void:
	show_wear()
	var c: MeshInstance3D = parts.get("a_cape", parts.get("t_cape"))
	if c == null or Prize.worn() == (cape_cloth != null):
		return
	if cape_cloth:
		cape_cloth = null
		c.set_surface_override_material(0, c.get_meta("own"))
		return
	c.set_meta("own", c.get_surface_override_material(0))
	c.mesh = Prize.cut(c.mesh, kind)
	cape_cloth = Prize.cloth(c.get_meta("own"))
	c.set_surface_override_material(0, cape_cloth)


## His picture in the corner of the screen: as he looks now.
static func picture() -> String:
	return "monkey_helmet" if who == "monkey" and shows("helmet") else who


## Puts a piece on or takes it off, on him and on his picture in the Character window.
static func dress(piece: String, on: bool) -> void:
	if on:
		off.erase(piece)
	else:
		off[piece] = true
	(Engine.get_main_loop() as SceneTree).call_group("hero", "show_wear")
	if OS.get_cmdline_user_args().is_empty():      # the checks leave the player's own look alone
		var cfg := ConfigFile.new()
		cfg.load(WARDROBE)
		cfg.set_value("look", "off", off.keys())
		cfg.save(WARDROBE)


## Chooses who is played. He changes at once in the city; in a match he stays who he is.
static func choose(k: String) -> void:
	who = k
	if OS.get_cmdline_user_args().is_empty():
		var cfg := ConfigFile.new()
		cfg.load(WARDROBE)
		cfg.set_value("look", "who", k)
		cfg.save(WARDROBE)


static func _remember() -> void:
	if _read:
		return
	_read = true
	for a in OS.get_cmdline_user_args():           # a check may ask for one of them
		if a.begins_with("--who="):
			who = a.trim_prefix("--who=")
	var cfg := ConfigFile.new()
	if OS.get_cmdline_user_args().is_empty() and cfg.load(WARDROBE) == OK:
		who = cfg.get_value("look", "who", who)
		for k: String in cfg.get_value("look", "off", []):
			if WEAR.has(k):
				off[k] = true


func _ready() -> void:
	_learn()
	reach = Reach.new()
	skel.add_child(reach)
	steps = Feet.new()
	steps.root = self
	skel.add_child(steps)
	springs = SpringBoneSimulator3D.new()
	skel.add_child(springs)
	var i := 0
	for cloth: String in WHO[kind].swings:
		for c in CHAINS[cloth]:
			var stem: String = cloth + (str(c) if cloth == "cape" else (["l", "r"][c] if cloth == "plume" else ""))
			springs.setting_count = i + 1
			springs.set_root_bone_name(i, stem + "_0")
			springs.set_end_bone_name(i, "%s_%d" % [stem, JOINTS[cloth] - 1])
			springs.set_extend_end_bone(i, true)
			springs.set_end_bone_length(i, 0.05)
			for k: String in SWING[cloth]:
				springs.call("set_" + k, i, SWING[cloth][k])
			springs.set_gravity_direction(i, Vector3.DOWN)
			springs.set_center_from(i, SpringBoneSimulator3D.CENTER_FROM_NODE)  # he carries his cloth along; the wind is ours
			springs.set_center_node(i, springs.get_path_to(skel))
			springs.set_enable_all_child_collisions(i, cloth != "plume")
			i += 1
	# what the cloth may not pass through
	for b: Array in [["pelvis", 0.21, 0.42, Vector3(0, 0.02, 0)], ["spine_02", 0.18, 0.38, Vector3.ZERO], ["spine_03", 0.18, 0.36, Vector3.ZERO],
			["thigh_l", 0.17, 0.46, Vector3(0, 0.2, 0)], ["thigh_r", 0.17, 0.46, Vector3(0, 0.2, 0)], ["calf_l", 0.11, 0.40, Vector3(0, 0.18, 0)], ["calf_r", 0.11, 0.40, Vector3(0, 0.18, 0)], ["pole", 0.11, 2.45, Vector3(0, 0.195, 0)]]:
		if b[0] == "pole" and kind != "monkey":
			continue
		var s := SpringBoneCollisionCapsule3D.new()
		springs.add_child(s)
		s.set_bone_name(b[0])
		s.radius = b[1]
		s.height = b[2]
		s.set_position_offset(b[3])
		if b[0] in ["pelvis", "spine_02"]:
			_waist[s] = b[1]
	_sheath()
	stow = Stow.to(self)              # after _sheath: the sabres hang where it put them
	_feet()
	kindle()
	Arms.to(self)
	drape()


## The fire of his weapon, made for the weapon he holds now.
func kindle() -> void:
	if fire:
		fire.queue_free()
		for k: String in ["staff", "sword"]:
			if parts.has(k):
				parts[k].material_overlay = null
	fire = Blaze.new()
	fire.hero = self
	add_child(fire)


## Whose blows these are: his own, or those of the sword.
func style() -> String:
	return "sword" if arm or kind == "trojan" else kind


## The two sabres once more, crossed on his back. They are seen only while his hands hold a rope or push water.
func _sheath() -> void:
	for side: String in ["r", "l"]:
		if not parts.has("t_sabre_" + side):
			return
		var was: MeshInstance3D = parts["t_sabre_" + side]
		var hold := BoneAttachment3D.new()
		hold.bone_name = "spine_03"
		skel.add_child(hold)
		var q := MeshInstance3D.new()
		q.mesh = was.mesh
		q.set_surface_override_material(0, was.get_surface_override_material(0))
		# on its bone Y runs along the blade to the tip
		var fist := skel.get_bone_global_rest(skel.find_bone("pole" if side == "r" else "pole_l")).orthonormalized()
		var box := fist.affine_inverse() * was.mesh.get_faces()
		var low := INF
		var high := -INF
		for v in box:
			low = minf(low, v.y)
			high = maxf(high, v.y)
		reach.ends["pole" if side == "r" else "pole_l"] = [low, high]
		var k := 1.0 if side == "r" else -1.0
		# the tip hangs down along his back, the middle lies between the shoulders
		var turn := Basis(Vector3.BACK, 0.6 * k) * Basis(Vector3.BACK, PI)
		var chest := skel.get_bone_global_rest(skel.find_bone("spine_03"))
		var at := chest.origin + Vector3(0.0, -0.02, -0.25 - 0.03 * k)
		q.transform = chest.affine_inverse() * Transform3D(turn, at - turn * Vector3(0.0, (low + high) / 2.0, 0.0)) * fist.affine_inverse()
		q.visible = false
		hold.add_child(q)
		_back.append(q)


## A soft dark patch glued under each boot: it thins out as the boot leaves the ground.
func _feet() -> void:
	var g := GradientTexture2D.new()
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(0.5, 0.0)
	g.width = 64
	g.height = 64
	g.gradient = Gradient.new()
	g.gradient.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
	g.gradient.colors = PackedColorArray([Color(0, 0, 0, 1), Color(0, 0, 0, 0.75), Color(0, 0, 0, 0)])
	for i in 2:
		var d := Decal.new()
		d.texture_albedo = g
		d.size = Vector3(0.52, 0.5, 0.72)
		d.cull_mask = 1
		d.top_level = true
		add_child(d)
		feet.append(d)
	for q: MeshInstance3D in find_children("*", "MeshInstance3D", true, false):
		q.layers = 2                       # the patch falls on the ground, never on him


func _process(dt: float) -> void:
	if Net.own.get("gear", {}) != _gear:
		show_wear()
	fight = move_toward(fight, 0.0, dt * 0.35)
	bow = smoothstep(0.55, 1.0, Vector3.UP.angle_to(skel.get_bone_global_pose(skel.find_bone("spine_03")).basis * (skel.get_bone_global_rest(skel.find_bone("spine_03")).basis.inverse() * Vector3.UP)))
	for q: SpringBoneCollisionCapsule3D in _waist:
		q.radius = _waist[q] + BOW * bow      # bent low, his belt and skirts stand out behind him
	if not _back.is_empty():
		var busy := 0.0
		for q in skel.get_children():
			if q is Grip or q is Swim:
				busy = maxf(busy, q.w)
		for i in 2:
			_back[i].visible = busy > 0.5
			parts["t_sabre_" + ["r", "l"][i]].visible = busy <= 0.5
	if mats.has("staff"):
		mats.staff.set_shader_parameter("glow", lerpf(LOOK.glow_idle, LOOK.glow_fight, smoothstep(0.0, 1.0, fight)))
	for i in feet.size():
		var side: String = ["l", "r"][i]
		var a := (skel.global_transform * skel.get_bone_global_pose(skel.find_bone("foot_" + side))).origin
		var b := (skel.global_transform * skel.get_bone_global_pose(skel.find_bone("ball_" + side))).origin
		feet[i].visible = steps.on
		feet[i].global_position = steps.spots[i]
		var f := Vector3(b.x - a.x, 0, b.z - a.z)
		if f.length() > 0.01:
			feet[i].global_basis = Basis.looking_at(f.normalized())
		feet[i].modulate = Color(0, 0, 0, LOOK.contact * (1.0 - clampf(steps.lift[i] / 0.35, 0.0, 1.0)))


## The staff at k times its length; the fist keeps its place on it.
func grow(k: float) -> void:
	for n: String in ["pole", "pole_l"]:
		var b := skel.find_bone(n)
		if b >= 0:
			var was := skel.get_bone_pose_scale(b).y
			create_tween().tween_method(func(v: float) -> void: skel.set_bone_pose_scale(b, Vector3(lerpf(1.0, v, 0.3), v, lerpf(1.0, v, 0.3))), was, k, 0.35)


## The wind of his own running, and a light breath of air when he stands.
func wind(velocity: Vector3) -> void:
	var t := Time.get_ticks_msec() / 1000.0
	var air := Vector3(sin(t * 0.9) * 0.25 + sin(t * 2.3) * 0.12, 0, cos(t * 0.7) * 0.2)
	if springs:
		var push := (velocity - _last) / maxf(get_physics_process_delta_time(), 0.001)
		_last = velocity
		_pull = _pull.lerp((push * 0.02).limit_length(0.5), 0.15)
		var blow := air * 0.5 - (Vector3(velocity.x, velocity.y * 0.6, velocity.z) * WIND + _pull).limit_length(GUST)
		springs.external_force = (blow if astray else skel.global_basis.orthonormalized().inverse() * blow)      # the bones feel it in his own directions, not the world's
