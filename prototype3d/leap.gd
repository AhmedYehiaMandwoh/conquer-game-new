class_name Leap
extends RefCounted
## The jump. The models have one pose for it; here it becomes a way through the air: he stretches as he rises, one leg left behind him,
## draws both up at the top, and reaches for the ground as he comes down, the free arm out. Where he is in it follows his speed, not the clock (at()),
## so it fits every jump and every fall.

const CLIP := "jump"
const LONG := 1.0
const UP := 9.0                ## m/s: this fast upward he is at its beginning, this fast down at its end
## when | degrees: each thigh forward of straight down, each knee's bend, the toes down, the chest forward | the free (left) arm: out, forward, up
const WAY := [
	[0.0, {"l": 38.0, "kl": 62.0, "r": -24.0, "kr": 22.0, "toe": 42.0, "lean": 2.0, "arm": Vector3(0.45, 0.45, 0.8)}],
	[0.3, {"l": 68.0, "kl": 88.0, "r": 6.0, "kr": 62.0, "toe": 30.0, "lean": 10.0, "arm": Vector3(0.8, 0.45, 0.35)}],
	[0.5, {"l": 84.0, "kl": 104.0, "r": 40.0, "kr": 96.0, "toe": 20.0, "lean": 18.0, "arm": Vector3(0.95, 0.3, 0.1)}],
	[0.75, {"l": 50.0, "kl": 52.0, "r": 22.0, "kr": 52.0, "toe": 8.0, "lean": 14.0, "arm": Vector3(0.9, 0.15, 0.3)}],
	[1.0, {"l": 30.0, "kl": 28.0, "r": 4.0, "kr": 24.0, "toe": 2.0, "lean": 10.0, "arm": Vector3(0.8, 0.0, 0.6)}]]


static func give(anim: AnimationPlayer, skel: Skeleton3D) -> void:
	if not anim.has_animation(CLIP) or anim.get_animation(CLIP).has_meta("leap"):
		return
	var air := anim.get_animation(CLIP)
	var a := air.duplicate(true) as Animation
	a.length = LONG
	a.loop_mode = Animation.LOOP_NONE
	a.set_meta("leap", true)
	var sole := {}
	Collapse.stand(skel, anim.get_animation("idle"))
	for s: String in ["_l", "_r"]:
		sole[s] = skel.get_bone_global_pose(skel.find_bone("foot" + s)).basis.get_rotation_quaternion()
	var tracks := {}
	for t in air.get_track_count():
		if air.track_get_type(t) == Animation.TYPE_ROTATION_3D:
			tracks[t] = skel.find_bone(String(air.track_get_path(t).get_concatenated_subnames()))
			for k in range(a.track_get_key_count(t) - 1, -1, -1):
				a.track_remove_key(t, k)
			a.track_set_interpolation_type(t, Animation.INTERPOLATION_CUBIC)
	for w: Array in WAY:
		var d: Dictionary = w[1]
		Collapse.stand(skel, air)
		for n: String in ["spine_01", "spine_02", "spine_03"]:
			Collapse.swing(skel, n, Quaternion(Vector3.RIGHT, deg_to_rad(d.lean - 8.0) / 3.0))
		for side: float in [1.0, -1.0]:
			var s := "_l" if side > 0.0 else "_r"
			var up := deg_to_rad(d["l" if side > 0.0 else "r"])
			var low: float = up - deg_to_rad(d["kl" if side > 0.0 else "kr"])
			Collapse.point(skel, "thigh" + s, "calf" + s, Vector3(side * 0.10, -cos(up), sin(up)))
			Collapse.point(skel, "calf" + s, "foot" + s, Vector3(side * 0.04, -cos(low), sin(low)))
			Collapse.face(skel, skel.find_bone("foot" + s), Quaternion(Vector3.RIGHT, deg_to_rad(d.toe) - low * 0.6) * (sole[s] as Quaternion))
		var arm: Vector3 = d.arm
		Collapse.point(skel, "upperarm_l", "lowerarm_l", Vector3(arm.x, arm.z - 0.45, arm.y * 0.6))
		Collapse.point(skel, "lowerarm_l", "hand_l", Vector3(arm.x * 0.7, arm.z, arm.y + 0.3))
		for t: int in tracks:
			if tracks[t] >= 0:
				a.rotation_track_insert_key(t, w[0], skel.get_bone_pose_rotation(tracks[t]))
	skel.reset_bone_poses()
	var all := anim.get_animation_library("").duplicate() as AnimationLibrary      # his own list: the model's is shared
	all.remove_animation(CLIP)
	all.add_animation(CLIP, a)
	anim.remove_animation_library("")
	anim.add_animation_library("", all)


## How far through it he is who rises this fast (falls: less than nothing).
static func at(rise: float) -> float:
	return clampf(0.5 - 0.5 * rise / UP, 0.001, 0.999) * LONG
