class_name Swim
extends Grip
## Swimming. Under way he lies on the water, his arms take turns and his feet beat behind him; when he stops he treads water,
## upright, his hands fanning at his sides. The staff goes on his back. Each hand that enters throws drops and leaves a ring.
## war.gd owns one of these and moves him; this only poses him, wets and sounds him.

const STROKE := 0.42           ## strokes of both arms a second when he lies still, and how many more for each metre a second
const QUICKER := 0.17
const PITCH := 1.31            ## how far he lies over, under way
const UNDER := 0.17            ## his hips under the surface, in his own measure
const RINGS := 14

var war: Node3D
var on := false                ## the water carries him
var go := 0.0                  ## 0 he treads water .. 1 he swims
var p := 0.0                   ## strokes since he began
var level := 0.0               ## the water's surface
var splashes := 0              ## for the check
var _t := 0.0
var _was := [false, false]
var _rings: Array[MeshInstance3D] = []
var _born: Array[float] = []
var _next := 0
var _drops: Array[GPUParticles3D] = []
var _wake := 0.0
var _sound := {}
var _fell := 0.0


func build() -> void:
	war.hero.skel.add_child(self)
	war.hero.skel.move_child(self, war.hero.springs.get_index())       # before the cloth, so that it follows
	var q := PlaneMesh.new()
	q.size = Vector2(2, 2)
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/war_ripple.gdshader")
	m.set_shader_parameter("noise_tex", war.noise)
	m.render_priority = 1
	q.material = m
	for i in RINGS:
		var o := MeshInstance3D.new()
		o.mesh = q
		o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		o.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		o.visible = false
		war.add_child(o)
		_rings.append(o)
		_born.append(-9.0)
	for i in 3:                                        # one for each hand, one for the fall into the water
		_drops.append(_spray(16 if i < 2 else 60, 1.0 if i < 2 else 2.2))
	for k: String in ["stroke", "plunge"]:
		var a := AudioStreamPlayer3D.new()
		a.stream = load("res://assets/war/%s.wav" % k)
		a.bus = "Effects"
		a.unit_size = 5.0
		a.max_distance = 45.0
		a.max_polyphony = 3
		war.add_child(a)
		_sound[k] = a


func _spray(n: int, hard: float) -> GPUParticles3D:
	var o := GPUParticles3D.new()
	o.amount = n
	o.lifetime = 0.6 + 0.2 * hard
	o.one_shot = true
	o.emitting = false
	o.explosiveness = 0.95
	o.local_coords = false
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	o.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	m.emission_sphere_radius = 0.07 * hard
	m.direction = Vector3.UP
	m.spread = 48.0
	m.initial_velocity_min = 0.7 * hard
	m.initial_velocity_max = 2.1 * hard
	m.gravity = Vector3(0, -9.8, 0)
	m.scale_min = 0.5
	m.scale_max = 1.3
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.7, 1.0])
	g.colors = PackedColorArray([Color(1, 1, 1, 0.75), Color(1, 1, 1, 0.55), Color(1, 1, 1, 0)])
	var t := GradientTexture1D.new()
	t.gradient = g
	m.color_ramp = t
	o.process_material = m
	var s := SphereMesh.new()
	s.radius = 0.016
	s.height = 0.040
	s.radial_segments = 6
	s.rings = 3
	var k := StandardMaterial3D.new()
	k.albedo_color = Color(0.86, 0.94, 0.95)
	k.vertex_color_use_as_albedo = true
	k.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	k.roughness = 0.1
	s.material = k
	o.draw_pass_1 = s
	war.add_child(o)
	return o


## Told at every step whether the water carries him, and where its surface is.
func tell(carried: bool, surface: float, fell: float) -> void:
	if carried:
		level = surface
		_fell = maxf(_fell, fell)
	on = carried


func _process(dt: float) -> void:
	_t += dt
	var v := Vector2(war.me.velocity.x, war.me.velocity.z).length() if war.me else 0.0
	if on and w < 0.1 and _fell > 3.0:                 # he came down into it
		_throw(2, war.me.global_position)
		_sound.plunge.position = war.me.position
		_sound.plunge.play()
	_fell = 0.0
	w = move_toward(w, 1.0 if on else 0.0, dt / (0.45 if on else 0.3))
	go = move_toward(go, 1.0 if v > 0.45 else 0.0, dt / 0.55)
	if war.ring.down and not war.ring.won:
		go = move_toward(go, 1.0, dt * 2.0)            # he drifts, face down
	elif w > 0.0:
		p += dt * (STROKE + QUICKER * v)
	for i in RINGS:
		var age := _t - _born[i]
		_rings[i].visible = age < 1.7
		if age < 1.7:
			_rings[i].set_instance_shader_parameter("age", age / 1.7)
	if w > 0.6 and (war.ring.won or not war.ring.down):
		_wake -= dt * (1.0 + v)
		if _wake <= 0.0:
			_wake = 1.15
			var ahead := Vector3(sin(war.face), 0, cos(war.face)) * (0.65 * go)
			_round(war.me.get_global_transform_interpolated().origin + ahead, 1.15)


func _round(at: Vector3, size: float) -> void:
	_born[_next] = _t
	_rings[_next].global_position = Vector3(at.x, level + 0.025, at.z)
	_rings[_next].rotation.y = _next * 2.1
	_rings[_next].scale = Vector3(size, 1, size)
	_next = (_next + 1) % RINGS


func _throw(i: int, at: Vector3) -> void:
	_drops[i].global_position = Vector3(at.x, level + 0.03, at.z)
	_drops[i].restart()
	_round(at, 0.75 if i < 2 else 2.2)
	splashes += 1


## Where a hand is at this part of its stroke, from the hips of a man who stands: it reaches over his head, is drawn down before
## him to the thigh, and comes forward again behind his back, which is over the water when he lies.
func _hand_at(side: float, a: float) -> Vector3:
	var back := maxf(0.0, -sin(a))
	return Vector3(side * (0.17 + 0.20 * back), 0.55 + 0.60 * cos(a), 0.05 + (0.44 if sin(a) > 0.0 else 0.30) * sin(a))


static func _mixed(a: Basis, b: Basis, k: float) -> Basis:
	return Basis(a.orthonormalized().get_rotation_quaternion().slerp(b.orthonormalized().get_rotation_quaternion(), k))


## A hand whose fingers point along `fingers` and whose thumb is towards `thumb`.
static func _palm(fingers: Vector3, thumb: Vector3) -> Basis:
	var y := fingers.normalized()
	var x := y.cross(thumb).normalized()
	return Basis(x, y, x.cross(y))


func _process_modification_with_delta(_dt: float) -> void:
	if w <= 0.0:
		return
	var s := get_skeleton()
	var k := smoothstep(0.0, 1.0, w)
	var g := smoothstep(0.0, 1.0, go)
	var me: CharacterBody3D = war.me
	var xf := me.get_global_transform_interpolated() * (me.global_transform.affine_inverse() * s.global_transform)
	var inv := xf.affine_inverse()
	var top: float = (inv * Vector3(xf.origin.x, level, xf.origin.z)).y
	var dead: bool = war.ring.down and not war.ring.won
	var a := p * TAU
	for n: String in ["spine_01", "spine_02", "spine_03", "neck_01", "head", "clavicle_l", "clavicle_r"]:     # whatever he did on land fades
		var b := _bone(n)
		s.set_bone_pose_rotation(b, s.get_bone_pose_rotation(b).slerp(s.get_bone_rest(b).basis.get_rotation_quaternion(), k))
	# his hips, and with them all of him
	var pitch := lerpf(0.22, PITCH, g)
	var sway := sin(a) * 0.42 * g * (0.0 if dead else 1.0)
	var bob := sin(_t * 1.9) * 0.018 + (1.0 - g) * sin(a * 2.0) * 0.012
	var hips := Vector3(0, lerpf(top - 0.60, top - UNDER, g) + bob, lerpf(0.0, -0.28, g))
	var lie := Basis(Vector3.RIGHT, pitch)
	var body := Transform3D(lie, hips)
	var rest := s.get_bone_global_rest(_bone("pelvis"))
	var was := s.get_bone_global_pose(_bone("pelvis"))
	var turned := lie * Basis(Vector3.UP, sway * 0.6) * rest.basis
	s.set_bone_global_pose(_bone("pelvis"), Transform3D(_mixed(was.basis, turned, k).scaled_local(was.basis.get_scale()), was.origin.lerp(hips, k)))
	_twist(s, "spine_02", Basis(lie * Vector3.UP, sway * 0.4 * k))
	_twist(s, "spine_03", Basis(lie * Vector3.UP, sway * 0.4 * k))
	var up := 0.0 if dead else (pitch * 0.40 if g > 0.0 else 0.0)
	_twist(s, "neck_01", Basis(Vector3.RIGHT, -up * k))
	_twist(s, "head", Basis(Vector3.RIGHT, -up * k))
	for i in 2:
		var n: String = ["_l", "_r"][i]
		var side := 1.0 if i == 0 else -1.0
		var h := a + PI * i
		if dead:
			h = 0.35
		var there := _hand_at(side, h)
		var wing := maxf(0.0, -sin(h))
		# the fingers lead the way in, point down through the pull, and hang loose as the arm swings over
		var points := Vector3(-side * 0.1, 0.55 + 0.45 * cos(h), 0.75 * maxf(0.0, sin(h)) + 0.35 * wing)
		var crawl := _palm(points, Vector3(-side, 0, 0))
		var fan := sin(a * 2.0 + 0.4 * i)
		var tread := Vector3(side * (0.40 + 0.12 * fan), 0.30 + 0.04 * sin(a * 4.0), 0.27 - 0.05 * fan)
		var flat := _palm(Vector3(side * (0.35 + 0.3 * fan), 0.05, 0.85), Vector3(-side, 0.35 * fan, 0.2))
		_twist(s, "clavicle" + n, Basis(lie * Vector3.BACK, side * 0.55 * maxf(0.0, cos(h)) * g * k))
		var goal := Transform3D(lie * _mixed(flat, crawl, g), body * tread.lerp(there, g))
		var elbow := lie * Vector3(side * 0.7, -0.5, -0.3).lerp(Vector3(side * 0.75, 0.0, -0.75), g)
		short[i] = _reach(s, ["upperarm" + n, "lowerarm" + n, "hand" + n], goal, elbow, k)
		var beat := sin(a * 3.0 + PI * i) * (0.0 if dead else 1.0)
		var walk := a * 2.0 + PI * i
		var foot := Vector3(side * 0.16, -0.60 + 0.10 * cos(walk), 0.02 + 0.17 * sin(walk)).lerp(Vector3(side * 0.10, -0.725, -0.02 + 0.13 * beat), g)
		var ankle := lie * Basis(Vector3.RIGHT, lerpf(0.55, 1.05 + 0.25 * beat, g)) * Basis(Vector3.UP, -side * 0.25) * s.get_bone_global_rest(_bone("foot" + n)).basis
		_reach(s, ["thigh" + n, "calf" + n, "foot" + n], Transform3D(ankle, body * foot), lie * Vector3(side * 0.2, 0, 1), k)
		for f: String in ["index", "middle", "ring", "pinky"]:
			for j: String in CURL:
				var b := _bone("%s_%s%s" % [f, j, n])
				var shut := s.get_bone_rest(b).basis.get_rotation_quaternion() * Quaternion(Vector3.RIGHT, deg_to_rad(CURL[j] * 0.16))
				s.set_bone_pose_rotation(b, s.get_bone_pose_rotation(b).slerp(shut, k))
		# the hand goes into the water before him
		var hand := xf * s.get_bone_global_pose(_bone("hand" + n)).origin
		var wet := hand.y < level
		if wet and not _was[i] and w > 0.7 and g > 0.6 and not dead:
			_throw.call_deferred(i, hand)
			_sound.stroke.position = hand
			_sound.stroke.pitch_scale = randf_range(0.9, 1.12)
			_sound.stroke.play()
		_was[i] = wet
	_carry_staff(s, k)


func _carry_staff(s: Skeleton3D, k: float) -> void:
	var pole := _bone("pole")
	var now := s.get_bone_global_pose(pole)
	var on_ := s.get_bone_global_pose(_bone("spine_03"))
	on_ = Transform3D(on_.basis.orthonormalized() * s.get_bone_global_rest(_bone("spine_03")).basis.orthonormalized().inverse(), on_.origin) * (Arms.HANG if Arms.held() else BACK)
	s.set_bone_global_pose(pole, Transform3D(_mixed(now.basis, on_.basis, k).scaled_local(now.basis.get_scale()), now.origin.lerp(on_.origin, k)))
