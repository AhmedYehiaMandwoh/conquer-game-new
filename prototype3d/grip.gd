class_name Grip
extends SkeletonModifier3D
## Puts his hands and feet where climbing wants them. Each goal is the place of the wrist or the ankle and how the hand or
## the foot is turned, in the skeleton's own measure. What they are is decided in climb.gd.

const CURL := {"01": 62.0, "02": 74.0, "03": 42.0}         ## degrees each joint of a closed fist bends
const BACK := Transform3D(Vector3(0.84, -0.54, 0.0), Vector3(0.54, 0.84, 0.0), Vector3(0, 0, 1), Vector3(-0.02, 0.02, -0.27))   ## the staff across his back, from the chest

var ask: Callable              ## fills the goals below just before they are used
var w := 0.0                   ## 0 he is free, 1 he climbs
var hands: Array[Transform3D] = [Transform3D(), Transform3D()]
var boots: Array[Transform3D] = [Transform3D(), Transform3D()]
var arm := [1.0, 1.0]          ## how far each hand obeys
var leg := [1.0, 1.0]
var fist := [1.0, 1.0]
var roll := 0.0                ## the shoulders tilt to the hand that reaches
var look := 0.0                ## his head, up or down
var lean := 0.0
var short := [0.0, 0.0]        ## how far the goal was out of a hand's reach: for the check
var _id := {}


func _bone(n: String) -> int:
	if not _id.has(n):
		_id[n] = get_skeleton().find_bone(n)
	return _id[n]


func _process_modification_with_delta(_dt: float) -> void:
	if w <= 0.0:
		return
	var s := get_skeleton()
	if ask.is_valid():
		ask.call(s)
	_twist(s, "spine_01", Basis(Vector3.RIGHT, lean * w))
	_twist(s, "spine_02", Basis(Vector3.BACK, roll * w * 0.6))
	_twist(s, "spine_03", Basis(Vector3.BACK, roll * w * 0.6))
	_twist(s, "neck_01", Basis(Vector3.RIGHT, -look * w * 0.5))
	_twist(s, "head", Basis(Vector3.RIGHT, -look * w * 0.5))
	for i in 2:
		var n: String = ["_l", "_r"][i]
		var out := 1.0 if i == 0 else -1.0
		var k: float = w * arm[i]
		var at := s.get_bone_global_pose(_bone("upperarm" + n)).origin
		var up := clampf((hands[i].origin.y - at.y) / 0.45, 0.0, 1.0)
		_twist(s, "clavicle" + n, Basis(Vector3.BACK, out * up * 0.5 * k))
		short[i] = _reach(s, ["upperarm" + n, "lowerarm" + n, "hand" + n], hands[i], Vector3(out * 0.8, -0.7, -0.25), k)
		_reach(s, ["thigh" + n, "calf" + n, "foot" + n], boots[i], Vector3(out * 0.75, 0.25, 1.0), w * leg[i])
		for f: String in ["index", "middle", "ring", "pinky"]:
			for j: String in CURL:
				var b := _bone("%s_%s%s" % [f, j, n])
				var shut := s.get_bone_rest(b).basis.get_rotation_quaternion() * Quaternion(Vector3.RIGHT, deg_to_rad(CURL[j]))
				s.set_bone_pose_rotation(b, s.get_bone_pose_rotation(b).slerp(shut, w * fist[i]))
	var pole := _bone("pole")
	var now := s.get_bone_global_pose(pole)
	var size := now.basis.get_scale()
	var on := s.get_bone_global_pose(_bone("spine_03"))
	on = Transform3D(on.basis.orthonormalized() * s.get_bone_global_rest(_bone("spine_03")).basis.orthonormalized().inverse(), on.origin) * (Arms.HANG if Arms.held() else BACK)
	var q := now.basis.orthonormalized().get_rotation_quaternion().slerp(on.basis.orthonormalized().get_rotation_quaternion(), w)
	s.set_bone_global_pose(pole, Transform3D(Basis(q).scaled_local(size), now.origin.lerp(on.origin, w)))


func _twist(s: Skeleton3D, bone: String, by: Basis) -> void:
	var p := s.get_bone_global_pose(_bone(bone))
	p.basis = by * p.basis
	s.set_bone_global_pose(_bone(bone), p)


## Bends the middle joint towards `out` so that the last one arrives at the goal. Returns what was missing.
func _reach(s: Skeleton3D, names: Array, goal: Transform3D, out: Vector3, k: float) -> float:
	if k <= 0.0:
		return 0.0
	var a := s.get_bone_global_pose(_bone(names[0]))
	var b := s.get_bone_global_pose(_bone(names[1]))
	var c := s.get_bone_global_pose(_bone(names[2]))
	var l1 := a.origin.distance_to(b.origin)
	var l2 := b.origin.distance_to(c.origin)
	var d := c.origin.lerp(goal.origin, k) - a.origin
	var far := d.length()
	var n := clampf(far, absf(l1 - l2) + 0.02, (l1 + l2) * 0.998)
	d = d.normalized()
	var old := (c.origin - a.origin).normalized()
	var bend := (b.origin - a.origin) - old * (b.origin - a.origin).dot(old)
	bend = bend.normalized().lerp((out - d * out.dot(d)).normalized(), k)
	bend = (bend - d * bend.dot(d)).normalized()
	var x := (l1 * l1 - l2 * l2 + n * n) / (2.0 * n)
	var joint := a.origin + d * x + bend * sqrt(maxf(0.0, l1 * l1 - x * x))
	a.basis = Basis(Quaternion((b.origin - a.origin).normalized(), (joint - a.origin).normalized())) * a.basis
	s.set_bone_global_pose(_bone(names[0]), a)
	b = s.get_bone_global_pose(_bone(names[1]))
	var e := s.get_bone_global_pose(_bone(names[2]))
	b.basis = Basis(Quaternion((e.origin - b.origin).normalized(), (a.origin + d * n - b.origin).normalized())) * b.basis
	s.set_bone_global_pose(_bone(names[1]), b)
	e = s.get_bone_global_pose(_bone(names[2]))
	e.basis = Basis(c.basis.orthonormalized().get_rotation_quaternion().slerp(goal.basis.orthonormalized().get_rotation_quaternion(), k))
	s.set_bone_global_pose(_bone(names[2]), e)
	return maxf(0.0, far - n)
