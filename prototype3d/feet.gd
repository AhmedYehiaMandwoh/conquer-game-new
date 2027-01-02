class_name Feet
extends SkeletonModifier3D
## Sets each boot on whatever is under it: the ground, a step, a crate, the slope of an awning.

var root: Node3D
var on := false
var lies := false        ## he is on the floor: between two stances no part of him may sink into it
const FLESH := {"foot_l": 0.05, "foot_r": 0.05, "ball_l": 0.02, "ball_r": 0.02, "calf_l": 0.05, "calf_r": 0.05, "thigh_l": 0.08, "thigh_r": 0.08, "hand_l": 0.02, "hand_r": 0.02}
var spots := [Vector3.ZERO, Vector3.ZERO]  ## ground under each foot, in the world
var lift := [0.0, 0.0]  ## how far each foot is from that ground
var sunk := 0.0          ## how deep he would have been, for the check
var _off := [0.0, 0.0]
var _nor := [Vector3.UP, Vector3.UP]


func _process_modification_with_delta(dt: float) -> void:
	var s := get_skeleton()
	if s == null or root == null or not root.is_inside_tree():
		return
	var gt := s.global_transform
	var inv := gt.affine_inverse()
	var base := root.global_position.y
	var space := root.get_world_3d().direct_space_state
	var ease_ := 1.0 - exp(-dt * 16.0)
	var bones := []
	for i in 2:
		var n: String = ["l", "r"][i]
		var ids := [s.find_bone("thigh_" + n), s.find_bone("calf_" + n), s.find_bone("foot_" + n), s.find_bone("ball_" + n)]
		bones.append(ids)
		var f := gt * s.get_bone_global_pose(ids[2]).origin.lerp(s.get_bone_global_pose(ids[3]).origin, 0.5)
		var want := 0.0
		var nor := Vector3.UP
		if on:
			var q := PhysicsRayQueryParameters3D.create(Vector3(f.x, base + 0.55, f.z), Vector3(f.x, base - 0.55, f.z), 1)
			var hit := space.intersect_ray(q)
			if hit and hit.normal.y > 0.6:
				want = hit.position.y - base
				nor = hit.normal
		_off[i] = lerpf(_off[i], want, ease_)
		_nor[i] = _nor[i].lerp(nor, ease_).normalized()
		spots[i] = Vector3(f.x, base + _off[i], f.z)
	if absf(_off[0]) < 0.002 and absf(_off[1]) < 0.002:
		if lies:
			for i in 2:                    # a leg that would go through the floor swings back along it
				var h := gt * s.get_bone_global_pose(bones[i][0]).origin
				var v := gt * s.get_bone_global_pose(bones[i][2]).origin - h
				var y := base + 0.07 - h.y
				if v.y < y and y < 0.0 and v.length() > -y:
					var back := -Vector3(gt.basis.z.x, 0, gt.basis.z.z).normalized()
					var to := back * sqrt(v.length_squared() - y * y) + Vector3(0, y, 0)
					var leg := s.get_bone_global_pose(bones[i][0])
					var turn := inv.basis.orthonormalized()
					leg.basis = Basis(Quaternion((turn * v).normalized(), (turn * to).normalized())) * leg.basis
					s.set_bone_global_pose(bones[i][0], leg)
			var low := 0.0
			for n: String in FLESH:
				low = minf(low, (gt * s.get_bone_global_pose(s.find_bone(n)).origin).y - base - FLESH[n])
			sunk = low
			if low < -0.005:
				var h := s.get_bone_global_pose(s.find_bone("pelvis"))
				h.origin += inv.basis * Vector3(0, -low, 0)
				s.set_bone_global_pose(s.find_bone("pelvis"), h)
		_note(s, gt, bones, base)
		return
	var hip := s.find_bone("pelvis")
	var drop := minf(0.0, minf(_off[0], _off[1]))
	var goals := []
	for i in 2:
		var foot := s.get_bone_global_pose(bones[i][2])
		goals.append(Transform3D(foot.basis, inv * (gt * foot.origin + Vector3.UP * _off[i])))
	var p := s.get_bone_global_pose(hip)
	p.origin += inv.basis * Vector3(0, drop, 0)
	s.set_bone_global_pose(hip, p)
	for i in 2:
		var tilt := Quaternion(Vector3.UP, (inv.basis.orthonormalized() * _nor[i]).normalized()) if _nor[i].y < 0.9999 else Quaternion()
		_reach(s, bones[i], goals[i], tilt)
	_note(s, gt, bones, base)


func _note(s: Skeleton3D, gt: Transform3D, bones: Array, base: float) -> void:
	for i in 2:
		var a := (gt * s.get_bone_global_pose(bones[i][2])).origin
		var b := (gt * s.get_bone_global_pose(bones[i][3])).origin
		lift[i] = minf(a.y - 0.13, b.y - 0.03) - base - _off[i]


## Bends the knee so that the ankle arrives at the goal.
func _reach(s: Skeleton3D, ids: Array, goal: Transform3D, tilt: Quaternion) -> void:
	var a := s.get_bone_global_pose(ids[0])
	var b := s.get_bone_global_pose(ids[1])
	var c := s.get_bone_global_pose(ids[2])
	var l1 := a.origin.distance_to(b.origin)
	var l2 := b.origin.distance_to(c.origin)
	var d := goal.origin - a.origin
	var n := clampf(d.length(), absf(l1 - l2) + 0.01, (l1 + l2) * 0.998)
	d = d.normalized()
	var old := (c.origin - a.origin).normalized()
	var pole := (b.origin - a.origin) - old * (b.origin - a.origin).dot(old)
	if pole.length() < 0.004:
		pole = Vector3(0, 0, 1)
	pole = (pole - d * pole.dot(d)).normalized()
	var x := (l1 * l1 - l2 * l2 + n * n) / (2.0 * n)
	var knee := a.origin + d * x + pole * sqrt(maxf(0.0, l1 * l1 - x * x))
	a.basis = Basis(Quaternion((b.origin - a.origin).normalized(), (knee - a.origin).normalized())) * a.basis
	s.set_bone_global_pose(ids[0], a)
	b = s.get_bone_global_pose(ids[1])
	c = s.get_bone_global_pose(ids[2])
	b.basis = Basis(Quaternion((c.origin - b.origin).normalized(), (a.origin + d * n - b.origin).normalized())) * b.basis
	s.set_bone_global_pose(ids[1], b)
	c = s.get_bone_global_pose(ids[2])
	c.basis = Basis(tilt) * goal.basis
	s.set_bone_global_pose(ids[2], c)
