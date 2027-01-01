class_name Hero
extends Node3D
## The Monkey King after the approved picture. Everything that may be tuned is in this list.

const LOOK := {
	"rim": 0.22,             # light along his edge, 0 = none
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
const GUST := 2.2              ## and the most it may ever blow, so the cape never flies flat
const WIND := 0.65             ## how hard his own speed blows on cape, plumes and tail
static var astray := false      ## the old mistake, wind in the world's directions: only for the test, which has to notice it
const CHAINS := {"cape": 6, "plume": 2, "tail": 1}
const JOINTS := {"cape": 7, "plume": 7, "tail": 8}

const FROM := "res://assets/hero2"
## What he may put on and take off, and the part of his plain cloth each piece takes the place of.
const WEAR := {
	"crown": ["Crown", []], "plume": ["Plumes", []], "shoulder": ["Shoulders", ["b_sleeve"]], "chest": ["Chest", ["b_torso"]], "cape": ["Cape", []],
	"bracer": ["Bracers", ["b_arm"]], "belt": ["Belt", ["b_sash"]], "skirt": ["Skirt", ["b_flap"]], "boot": ["Boots", ["b_shin"]],
}
const WARDROBE := "user://look.cfg"

const ONCE := ["attack1", "attack2", "attack3", "jab", "sweep", "slam", "raise"]

var anim: AnimationPlayer
var skel: Skeleton3D
var springs: SpringBoneSimulator3D
var mats := {}
var parts := {}                 ## name of a piece or a body part -> its mesh
static var off := {}            ## the pieces he has taken off
static var _read := false
var feet: Array[Decal] = []
var fight := 0.0
var steps: Feet
var _last := Vector3.ZERO
var _pull := Vector3.ZERO
var speed := 0.0


func _init() -> void:
	_remember()
	add_to_group("hero")
	var n: Node3D = load(FROM + "/hero.glb").instantiate()
	add_child(n)
	skel = n.find_children("*", "Skeleton3D", true, false)[0]
	anim = n.find_children("*", "AnimationPlayer", true, false)[0]
	for c: String in anim.get_animation_list():
		anim.get_animation(c).loop_mode = Animation.LOOP_NONE if c in ONCE else Animation.LOOP_LINEAR
	for q: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		for i in q.mesh.get_surface_count():
			q.set_surface_override_material(i, _stuff(q.mesh.surface_get_material(i).resource_name.trim_prefix("x_")))
		q.extra_cull_margin = 1.0
		q.lod_bias = 4.0
		parts[String(q.name)] = q
	show_wear()


func _stuff(kind: String) -> ShaderMaterial:
	if mats.has(kind):
		return mats[kind]
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/hero.gdshader")
	for t: String in ["albedo", "normal", "rmg"]:
		m.set_shader_parameter(t, load("%s/%s_%s.png" % [FROM, kind, t]))
	m.set_shader_parameter("rim", LOOK.rim)
	m.set_shader_parameter("bump", LOOK.bump)
	m.set_shader_parameter("cut", kind == "soft")
	m.set_shader_parameter("cloth", 1.0 if kind == "soft" else 0.0)
	mats[kind] = m
	return m


## Every piece shows or hides, and the plain cloth under it does the opposite. Face, hair and tail always stay.
func show_wear() -> void:
	for k: String in WEAR:
		parts["g_" + k].visible = not off.has(k)
		for under: String in WEAR[k][1]:
			parts[under].visible = off.has(k)


## Puts a piece on or takes it off, on him and on his picture in the Character window.
static func dress(piece: String, on: bool) -> void:
	if on:
		off.erase(piece)
	else:
		off[piece] = true
	(Engine.get_main_loop() as SceneTree).call_group("hero", "show_wear")
	if OS.get_cmdline_user_args().is_empty():      # the checks leave the player's own look alone
		var cfg := ConfigFile.new()
		cfg.set_value("look", "off", off.keys())
		cfg.save(WARDROBE)


static func _remember() -> void:
	if _read:
		return
	_read = true
	var cfg := ConfigFile.new()
	if OS.get_cmdline_user_args().is_empty() and cfg.load(WARDROBE) == OK:
		for k: String in cfg.get_value("look", "off", []):
			if WEAR.has(k):
				off[k] = true


func _ready() -> void:
	steps = Feet.new()
	steps.root = self
	skel.add_child(steps)
	springs = SpringBoneSimulator3D.new()
	skel.add_child(springs)
	var i := 0
	for kind: String in CHAINS:
		for c in CHAINS[kind]:
			var stem: String = kind + (str(c) if kind == "cape" else (["l", "r"][c] if kind == "plume" else ""))
			springs.setting_count = i + 1
			springs.set_root_bone_name(i, stem + "_0")
			springs.set_end_bone_name(i, "%s_%d" % [stem, JOINTS[kind] - 1])
			springs.set_extend_end_bone(i, true)
			springs.set_end_bone_length(i, 0.05)
			for k: String in SWING[kind]:
				springs.call("set_" + k, i, SWING[kind][k])
			springs.set_gravity_direction(i, Vector3.DOWN)
			springs.set_center_from(i, SpringBoneSimulator3D.CENTER_FROM_NODE)  # he carries his cloth along; the wind is ours
			springs.set_center_node(i, springs.get_path_to(skel))
			springs.set_enable_all_child_collisions(i, kind != "plume")
			i += 1
	# what the cloth may not pass through
	for b: Array in [["pelvis", 0.21, 0.42, Vector3(0, 0.02, 0)], ["spine_02", 0.18, 0.38, Vector3.ZERO], ["spine_03", 0.18, 0.36, Vector3.ZERO],
			["thigh_l", 0.17, 0.46, Vector3(0, 0.2, 0)], ["thigh_r", 0.17, 0.46, Vector3(0, 0.2, 0)], ["calf_l", 0.11, 0.40, Vector3(0, 0.18, 0)], ["calf_r", 0.11, 0.40, Vector3(0, 0.18, 0)], ["pole", 0.11, 2.45, Vector3(0, 0.195, 0)]]:
		var s := SpringBoneCollisionCapsule3D.new()
		springs.add_child(s)
		s.set_bone_name(b[0])
		s.radius = b[1]
		s.height = b[2]
		s.set_position_offset(b[3])
	_feet()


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
	fight = move_toward(fight, 0.0, dt * 0.35)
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
	var b := skel.find_bone("pole")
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
