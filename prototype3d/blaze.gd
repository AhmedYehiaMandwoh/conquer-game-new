class_name Blaze
extends Node3D
## The fire of a level 3 weapon: its ends burn, heat runs along it, and a blow leaves a ribbon of fire behind.
## Looks only. Give it its hero and add it under him; it takes the weapon's place and length from the bones after everything that moves them.

const LIFE := 0.27             ## s the ribbon stays in the air
const SLOW := 4.5              ## m/s of the weapon's end, seen from himself, where the ribbon begins
const FULL := 10.0
const FINE := 5                ## pieces between two pictures, so a fast turn stays round
const SHORT := 0.45            ## an end nearer to the fist than this is a pommel: no fire there

var hero: Hero
var burn := 0.0                ## 0 out, 1 alight
var always := "--fire" in OS.get_cmdline_user_args()      ## for pictures: alight whatever he holds
var _ends: Array[Dictionary] = []
var _heat := {}                 ## bone -> what makes that weapon glow
var _lamp: OmniLight3D
var _clock := 0.0              ## game time, so a slowed game slows the fire
var _t := 0.0


## Strong gear is what ends in _3 for a weapon (pole_3), not in _2 as for the rest.
static func strong() -> bool:
	return String(Net.own.get("gear", {}).get("weapon", "")).ends_with("_3")


func _ready() -> void:
	top_level = true
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	global_transform = Transform3D.IDENTITY
	for bone: String in hero.reach.ends:
		if hero.skel.find_bone(bone) < 0:
			continue
		var body: MeshInstance3D = hero.parts.get("sword" if hero.arm == "sword" else "staff" if hero.parts.has("staff") else "t_sabre_r" if bone == "pole" else "t_sabre_l")
		if body == null:
			continue
		var heat := _fire(2)
		_heat[bone] = {"mat": heat, "body": body}
		for e: float in hero.reach.ends[bone]:
			if absf(e) >= SHORT:
				_ends.append(_end(bone, e))
	_lamp = OmniLight3D.new()
	_lamp.light_color = Color(1.0, 0.62, 0.32)
	_lamp.omni_range = 5.0
	_lamp.omni_attenuation = 1.4
	_lamp.visible = false
	add_child(_lamp)
	visible = false
	hero.skel.skeleton_updated.connect(_follow)


func _fire(what: int) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/fire.gdshader")
	m.set_shader_parameter("what", what)
	m.set_shader_parameter("thin", 1.0 if hero.arm else 0.0)
	m.set_shader_parameter("noise", load("res://assets/fire/noise.png"))
	return m


func _shape(mesh: Mesh, mat: Material) -> MeshInstance3D:
	var q := MeshInstance3D.new()
	q.mesh = mesh
	q.material_override = mat
	q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	q.extra_cull_margin = 1.0
	q.layers = 2
	add_child(q)
	return q


func _end(bone: String, e: float) -> Dictionary:
	var c := CapsuleMesh.new()
	var sword := hero.arm != ""
	c.radius = 0.05 if sword else 0.075
	c.height = 0.80 if sword else minf(0.46, absf(e) * 0.42)
	c.radial_segments = 28
	c.rings = 24
	var skin := _fire(1)
	return {"bone": bone, "e": e, "trail": [], "way": 0.0, "skin": skin, "flame": _shape(c, skin), "ribbon": _shape(ImmediateMesh.new(), _fire(0)),
		"tongues": _puffs(26, 0.36, 0.10, 1.1, 0.34) if sword else _puffs(40, 0.42, 0.18, 1.5), "sparks": _puffs(12, 0.7, 0.011, 1.9), "long": c.height}


## Tongues that leave the flame, and embers: the same puff, big or small.
func _puffs(n: int, life: float, big: float, up: float, along := 0.17) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount = n
	p.lifetime = life
	p.local_coords = false
	p.emitting = false
	p.interpolate = true
	p.fixed_fps = 60
	p.layers = 2
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.visibility_aabb = AABB(Vector3.ONE * -3.0, Vector3.ONE * 6.0)
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(0.03, along, 0.03)
	m.direction = Vector3.UP
	m.spread = 25.0
	m.initial_velocity_min = up * 0.4
	m.initial_velocity_max = up
	m.gravity = Vector3(0, 1.2, 0)
	m.scale_min = big * 0.6
	m.scale_max = big
	var s := Curve.new()
	s.add_point(Vector2(0.0, 0.7))
	s.add_point(Vector2(0.25, 1.0))
	s.add_point(Vector2(1.0, 0.35))
	var st := CurveTexture.new()
	st.curve = s
	m.scale_curve = st
	var g := Gradient.new()                          # red of its colour is its age, green which one it is
	g.colors = PackedColorArray([Color(0, 1, 0), Color(1, 1, 0)])
	var gt := GradientTexture1D.new()
	gt.gradient = g
	m.color_ramp = gt
	var k := Gradient.new()
	k.colors = PackedColorArray([Color(1, 0, 0), Color(1, 1, 0)])
	var kt := GradientTexture1D.new()
	kt.gradient = k
	m.color_initial_ramp = kt
	p.process_material = m
	var q := QuadMesh.new()
	q.size = Vector2(1, 1)
	q.material = _fire(3)
	p.draw_pass_1 = q
	add_child(p)
	return p


func _process(dt: float) -> void:
	_clock += dt
	var on := always or strong()
	for q in hero.skel.get_children():
		if q is Swim and q.w > 0.3:
			on = false                                # water puts it out
	if hero.stow and hero.stow.w > 0.5:
		on = false                                    # on his back it does not burn
	for bone: String in _heat:
		if not _heat[bone].body.visible:
			on = false                                # it hangs on his back
	burn = move_toward(burn, 1.0 if on else 0.0, dt / 0.35)
	var seen := burn > 0.0
	if seen != visible:
		visible = seen
		_lamp.visible = seen
		for bone: String in _heat:
			_heat[bone].body.material_overlay = _heat[bone].mat if seen else null
		for n in _ends:
			n.trail.clear()
			n.ribbon.mesh.clear_surfaces()
			n.tongues.emitting = seen
			n.sparks.emitting = seen


## After walls, feet and cloth had their say: the weapon as it is seen in this picture.
func _follow() -> void:
	if not visible or not is_inside_tree():
		return
	var now := _clock
	var dt := now - _t
	if dt <= 0.0:
		return
	_t = now
	var s := hero.skel
	var to := s.get_global_transform_interpolated()
	for bone: String in _heat:
		var p := to * s.get_bone_global_pose(s.find_bone(bone))
		var m: ShaderMaterial = _heat[bone].mat
		m.set_shader_parameter("burn", burn)
		m.set_shader_parameter("fist", p.origin)
		m.set_shader_parameter("blade", p.basis.y * float(hero.reach.ends[bone][1]))
		var low: float = hero.reach.ends[bone][0]
		m.set_shader_parameter("butt", p.basis.y * (low if absf(low) >= SHORT else -9.0))      # a pommel stays cold
	var hot := 0.0
	for n in _ends:
		var p := to * s.get_bone_global_pose(s.find_bone(n.bone))
		var tip := p * Vector3(0, n.e, 0)
		var root := p * Vector3(0, n.e * 0.52, 0)
		var own := to.affine_inverse() * tip
		var v: Vector3 = (to.basis * (own - n.get("own", own))) / dt
		n.own = own
		var hard := smoothstep(SLOW, FULL, v.length()) * burn
		hot = maxf(hot, hard)
		# the flame round the end
		var line := (tip - p.origin).normalized()
		var side := line.cross(Vector3.UP if absf(line.y) < 0.95 else Vector3.RIGHT).normalized()
		var frame := Basis(side, line, side.cross(line))
		var left := minf(1.0, (tip - p.origin).length() / (float(n.long) + 0.05))       # a wall may have drawn the staff in
		n.flame.global_transform = Transform3D(frame.scaled_local(Vector3(1, left, 1)), tip - line * float(n.long) * (0.47 if hero.arm else 0.38) * left)
		n.drag = (n.get("drag", Vector3.ZERO) as Vector3).lerp((v * -0.035).limit_length(0.3), minf(1.0, dt * 18.0))
		n.skin.set_shader_parameter("drag", n.drag)
		n.skin.set_shader_parameter("burn", burn)
		for q: GPUParticles3D in [n.tongues, n.sparks]:
			q.global_transform = Transform3D(frame, tip - line * (0.36 if hero.arm else 0.15) * left)
		n.tongues.amount_ratio = clampf(1.0 - hard * 1.3, 0.02, 1.0)      # in a blow the ribbon is the flame; lone tongues would hang in the air
		_ribbon(n, root, tip, hard, now)
	_lamp.global_position = (_ends[0].flame as Node3D).global_position.lerp((_ends[-1].flame as Node3D).global_position, 0.75) + Vector3(0, 0.15, 0)
	_lamp.light_energy = burn * (0.8 + 0.7 * hot) * (0.88 + 0.12 * sin(now * 23.0) * sin(now * 9.1 + 1.0))


func _ribbon(n: Dictionary, root: Vector3, tip: Vector3, hard: float, now: float) -> void:
	var t: Array = n.trail                            # newest last: [root, tip, when, way along, how hard]
	if not t.is_empty():
		var gap: float = (t[-1][1] as Vector3).distance_to(tip)
		if gap > 4.0:
			t.clear()                                  # he was set down somewhere else
		n.way += gap
	t.append([root, tip, now, n.way, hard])
	while t.size() > 1 and now - float(t[1][2]) > LIFE:
		t.pop_front()
	var m: ImmediateMesh = n.ribbon.mesh
	m.clear_surfaces()
	if t.size() < 2 or t.all(func(q: Array) -> bool: return float(q[4]) <= 0.01):
		return
	m.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i in range(t.size() - 1, 0, -1):
		var a: Array = t[i]
		var b: Array = t[i - 1]
		var before: Array = t[mini(i + 1, t.size() - 1)]
		var after: Array = t[maxi(i - 2, 0)]
		for j in FINE + (1 if i == 1 else 0):
			var k := float(j) / FINE
			var age := clampf((now - lerpf(a[2], b[2], k)) / LIFE, 0.0, 1.0)
			var far := Vector2(lerpf(a[3], b[3], k), lerpf(a[4], b[4], k))
			for e in 2:
				m.surface_set_uv(Vector2(age, e))
				m.surface_set_uv2(far)
				m.surface_add_vertex((a[e] as Vector3).cubic_interpolate(b[e], before[e], after[e], k) + Vector3(0, age * age * 0.12, 0))
	m.surface_end()
