class_name Collapse
extends RefCounted
## How a fighter goes down for good: his knees give, he sinks on them, pitches forward and lies with his cheek on the ground.
## Put together from poses each hero already has (idle, crouch, prone), so it fits every one of them. Collapse.give(anim) once.

const CLIP := "collapse"
## seconds, the pose, and how the chest hangs there (radians forward)
const WAY := [[0.0, "idle", 0.0], [0.16, "idle", -0.22], [0.52, "crouch", 0.35], [0.74, "crouch", 0.75], [1.06, "dead", -0.12], [1.18, "dead", 0.0], [1.40, "dead", 0.0]]
const HEAD := [0.0, -0.25, 0.45, 0.6, -0.1, 0.0, 0.0]      ## and his head: it rolls back with the blow, then falls
const FLAT := 0.42                                             ## how much lower his chest lies than that of one who lies in wait


static func give(anim: AnimationPlayer, skel: Skeleton3D) -> void:
	if anim.has_animation(CLIP):
		return
	var from := anim.get_animation("idle")
	var dead := _dead(anim, skel)
	var a := Animation.new()
	a.length = WAY[-1][0]
	for i in from.get_track_count():
		var path := from.track_get_path(i)
		var type := from.track_get_type(i)
		if type not in [Animation.TYPE_POSITION_3D, Animation.TYPE_ROTATION_3D]:
			continue
		var bone := String(path.get_concatenated_subnames())
		var t := a.add_track(type)
		a.track_set_path(t, path)
		a.track_set_interpolation_type(t, Animation.INTERPOLATION_CUBIC)
		for k in WAY.size():
			var pose := anim.get_animation("prone" if WAY[k][1] == "dead" else WAY[k][1])
			var j := pose.find_track(path, type)
			var src := pose if j >= 0 else from
			var q: Variant = src.position_track_interpolate(j if j >= 0 else i, 0.0) if type == Animation.TYPE_POSITION_3D else src.rotation_track_interpolate(j if j >= 0 else i, 0.0)
			if type == Animation.TYPE_ROTATION_3D:
				var turn := 0.0
				if WAY[k][1] == "dead" and dead.has(bone):
					q = dead[bone][0]
				if bone in ["spine_01", "spine_02", "spine_03"]:
					turn = WAY[k][2] / 3.0
				elif bone == "neck_01":
					turn = HEAD[k] * 0.4
				elif bone == "head":
					turn = HEAD[k] * 0.6
				if turn != 0.0:         # about the model's own axes: x to his left, y up
					var b := skel.find_bone(bone)
					var up := skel.get_bone_global_rest(skel.get_bone_parent(b)).basis.get_rotation_quaternion()
					q = up.inverse() * Quaternion(Vector3.RIGHT, turn) * up * (q as Quaternion)
				a.rotation_track_insert_key(t, WAY[k][0], (q as Quaternion).normalized())
			else:
				a.position_track_insert_key(t, WAY[k][0], dead[bone][1] if WAY[k][1] == "dead" and dead.has(bone) else q)
	for t in a.get_track_count():                    # while he pitches forward his feet would go into the ground: his hips rise a little over them
		if a.track_get_type(t) == Animation.TYPE_POSITION_3D and String(a.track_get_path(t).get_concatenated_subnames()) == "pelvis":
			var up := skel.get_bone_global_rest(skel.get_bone_parent(skel.find_bone("pelvis"))).basis.inverse() * Vector3.UP
			var q: Vector3 = (a.track_get_key_value(t, 3) as Vector3).lerp(a.track_get_key_value(t, 4), 0.55)
			a.position_track_insert_key(t, 0.92, q + up * 0.16)
	var all := anim.get_animation_library("").duplicate() as AnimationLibrary      # his own list: the model's is shared
	all.add_animation(CLIP, a)
	anim.remove_animation_library("")
	anim.add_animation_library("", all)


## The last pose: bone -> [its turn, its place], both against its parent. From "prone", with his chest let down, his cheek on
## the ground, his arms thrown out flat and whatever he holds lying beside him.
static func _dead(anim: AnimationPlayer, skel: Skeleton3D) -> Dictionary:
	stand(skel, anim.get_animation("prone"))
	var was := {}
	for n: String in ["hand_l", "hand_r", "pole", "pole_l"]:
		if skel.find_bone(n) >= 0:
			was[n] = skel.get_bone_global_pose(skel.find_bone(n))
	for n: String in ["spine_01", "spine_02", "spine_03"]:
		swing(skel, n, Quaternion(Vector3.RIGHT, FLAT / 3.0))
	swing(skel, "head", Quaternion(Vector3.UP, 0.9))
	for side: float in [1.0, -1.0]:
		var s := "_l" if side > 0.0 else "_r"
		var at := func(n: String) -> Vector3: return skel.get_bone_global_pose(skel.find_bone(n + s)).origin
		for q: Array in [["upperarm", "lowerarm", Vector3(side * 0.9, 0, 0.55), 0.09], ["lowerarm", "hand", Vector3(side * 0.25, 0, 0.95), 0.06]]:
			var a: Vector3 = at.call(q[0])
			var b: Vector3 = at.call(q[1])
			var long := a.distance_to(b)
			var down := clampf((q[3] - a.y) / long, -0.95, 0.95)
			var to: Vector3 = q[2].normalized() * sqrt(1.0 - down * down) + Vector3(0, down, 0)
			swing(skel, q[0] + s, Quaternion((b - a).normalized(), to))
		var hand := skel.find_bone("hand" + s)
		var turned: Quaternion = was["hand" + s].basis.get_rotation_quaternion()
		var held := "pole" if side < 0.0 else "pole_l"
		if was.has(held):                                # what he holds lies down with it
			var y: Vector3 = was[held].basis.y.normalized()
			var level := Vector3(y.x, 0, y.z)
			if level.length() < 0.2:
				level = Vector3(side * 0.5, 0, 1)
			turned = Quaternion(y, level.normalized()) * turned
		face(skel, hand, turned)
	var pole := skel.find_bone("pole")
	if pole >= 0 and not _under(skel, pole, skel.find_bone("hand_r")):      # the staff hangs on no hand: it goes where the right one went
		var g: Transform3D = skel.get_bone_global_pose(skel.find_bone("hand_r")) * was.hand_r.affine_inverse() * was.pole
		g.origin.y = maxf(g.origin.y, 0.04)
		var up := skel.get_bone_global_pose(skel.get_bone_parent(pole)) if skel.get_bone_parent(pole) >= 0 else Transform3D()
		var l := up.affine_inverse() * g
		skel.set_bone_pose_position(pole, l.origin)
		skel.set_bone_pose_rotation(pole, l.basis.get_rotation_quaternion())
	var out := {}
	for b in skel.get_bone_count():
		out[skel.get_bone_name(b)] = [skel.get_bone_pose_rotation(b), skel.get_bone_pose_position(b)]
	skel.reset_bone_poses()
	return out


static func _under(skel: Skeleton3D, b: int, of: int) -> bool:
	while b >= 0:
		if b == of:
			return true
		b = skel.get_bone_parent(b)
	return false


## Turns a bone as seen from the model, and all that hangs on it.
static func swing(skel: Skeleton3D, n: String, by: Quaternion) -> void:
	var b := skel.find_bone(n)
	face(skel, b, by * skel.get_bone_global_pose(b).basis.get_rotation_quaternion())


static func face(skel: Skeleton3D, b: int, to: Quaternion) -> void:
	var up := skel.get_bone_global_pose(skel.get_bone_parent(b)).basis.get_rotation_quaternion()
	skel.set_bone_pose_rotation(b, (up.inverse() * to).normalized())
	skel.force_update_all_bone_transforms()


## Puts him in the first pose of a clip.
static func stand(skel: Skeleton3D, pose: Animation) -> void:
	skel.reset_bone_poses()
	for i in pose.get_track_count():
		var b := skel.find_bone(String(pose.track_get_path(i).get_concatenated_subnames()))
		if b < 0:
			continue
		if pose.track_get_type(i) == Animation.TYPE_ROTATION_3D:
			skel.set_bone_pose_rotation(b, pose.rotation_track_interpolate(i, 0.0))
		elif pose.track_get_type(i) == Animation.TYPE_POSITION_3D:
			skel.set_bone_pose_position(b, pose.position_track_interpolate(i, 0.0))
	skel.force_update_all_bone_transforms()


## Turns a bone so that the next one lies in this direction from it, as seen from the model.
static func point(skel: Skeleton3D, n: String, next: String, to: Vector3) -> void:
	var d := skel.get_bone_global_pose(skel.find_bone(next)).origin - skel.get_bone_global_pose(skel.find_bone(n)).origin
	swing(skel, n, Quaternion(d.normalized(), to.normalized()))
