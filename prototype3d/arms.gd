class_name Arms
extends Node
## What the Monkey King holds: his staff, or a sword he found. With a sword he stands, walks and strikes in another way, it hangs on his back
## with the point down, and its fire is as long as its blade. The Trojan keeps his two sabres whatever he finds: they are swords already.

const MOVES := "res://assets/arms/sword_moves.glb"
const ENDS := {"sword_2": [-0.22, 0.93], "sword_3": [-0.30, 1.02]}      ## how far it goes from the fist
## on his back: the hilt behind the right shoulder, the blade down to the left hip
const HANG := Transform3D(Vector3(0.87, 0.49, 0.0), Vector3(0.49, -0.87, 0.0), Vector3(0, 0, -1), Vector3(-0.19, 0.27, -0.25))

static var _shared := {}
var hero: Hero
var holds := "?"               ## the sword in his fist now, or ""
var _sets := {}                 ## the two lists of moves
var _staff := []                ## what belongs to the staff: how far it goes and where it hangs
var _mesh: MeshInstance3D


static func is_sword(item: String) -> bool:
	return ENDS.has(item)


## The sword this fighter has in his hand, or "".
static func held() -> String:
	var w := String(Net.own.get("gear", {}).get("weapon", ""))
	return w if is_sword(w) else ""


static func to(h: Hero) -> Arms:
	var a := Arms.new()
	a.hero = h
	h.add_child(a)
	a.look()
	return a


## One sword: its shape and what it is made of. The ground and the chests use it too.
static func shape(item: String) -> Array:
	if not _shared.has(item):
		var root: Node = load("res://assets/arms/%s.glb" % item).instantiate()
		var mesh: Mesh = (root.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
		root.free()
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/hero.gdshader")
		for t: String in ["albedo", "normal", "rmg"]:
			m.set_shader_parameter(t, load("res://assets/arms/%s_%s.png" % [item.replace("_", ""), t]))
		m.set_shader_parameter("rim", 0.15)
		m.set_shader_parameter("living", Hero.LIVING[int(item.right(1))])      # its steel and gold are its own; the light in it is that of its level
		_shared[item] = [mesh, m]
	return _shared[item]


func _process(_dt: float) -> void:
	look()


func look() -> void:
	if hero.kind == "trojan":                         # two sabres: his stand and walk are his own, the blows those of a sword
		if _sets.is_empty():
			_sets[""] = hero.anim.get_animation_library("")
			_give(Blows.sword(Blows.sword(_sets[""], MOVES, Blows.LANDS.sword.keys()), Blows.FILE.monkey, ["crawl"]))      # and he crawls as the other does
			hero.kindle()
		return
	var now := held() if hero.kind == "monkey" else ""
	var main: Node3D = hero.reach.main
	if now == holds or (main and main._act != ""):
		return
	var was := holds
	holds = now
	if _sets.is_empty():
		_sets[""] = hero.anim.get_animation_library("")
		_staff = [hero.reach.ends.get("pole"), hero.stow.hang(0)]
	if was == "?" and now == "":
		return
	hero.arm = "sword" if now else ""
	if not _sets.has(hero.arm):
		_sets[hero.arm] = Blows.sword(_sets[""], MOVES)
	_give(_sets[hero.arm])
	if not _sets[hero.arm].get_animation(Leap.CLIP).has_meta("leap"):      # his leap with a sword is worked out the same way
		var clip := String(hero.anim.current_animation)
		hero.anim.stop(true)
		Leap.give(hero.anim, hero.skel)
		_sets[hero.arm] = hero.anim.get_animation_library("")
		if clip:
			hero.anim.play(clip)
			hero.anim.advance(0.0)
	if _mesh == null:
		var on := BoneAttachment3D.new()
		on.bone_name = "pole"
		hero.skel.add_child(on)
		_mesh = MeshInstance3D.new()
		_mesh.layers = 2
		_mesh.extra_cull_margin = 1.0
		_mesh.lod_bias = 4.0
		on.add_child(_mesh)
		hero.parts["sword"] = _mesh
	_mesh.visible = now != ""
	hero.parts.staff.visible = now == ""
	if now:
		_mesh.mesh = shape(now)[0]
		_mesh.material_override = shape(now)[1]
	hero.reach.ends["pole"] = ENDS[now] if now else _staff[0]
	hero.stow.hangs(0, HANG if now else _staff[1], 0.0 if now else Stow.ALONG)
	for q in hero.springs.get_children():
		if q is SpringBoneCollisionCapsule3D and q.bone_name == "pole":
			q.height = 1.2 if now else 2.45
			q.set_position_offset(Vector3(0, 0.36 if now else 0.2, 0))
	hero.kindle()


func _give(list: AnimationLibrary) -> void:
	var clip := String(hero.anim.current_animation)
	hero.anim.stop(true)
	hero.anim.remove_animation_library("")
	hero.anim.add_animation_library("", list)
	if clip:
		hero.anim.play(clip)
