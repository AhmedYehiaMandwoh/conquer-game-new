class_name Stow
extends Grip
## His weapon goes on his back and comes to his hand again: the hand carries it over the shoulder, lets go, and his arm hangs free.
## Any blow draws it. It is a Grip, so the walls, the sabres' copies on his back and the cloth treat it like climbing.

const TAKES := 0.55            ## s to put it away or to take it
const HASTE := 0.14            ## and when he strikes
const ACROSS := Transform3D(Vector3(0.87, 0.49, 0.0), Vector3(-0.49, 0.87, 0.0), Vector3(0, 0, 1), Vector3(-0.02, 0.02, -0.27))   ## the staff on his back, from the chest
const ROOM := 0.035            ## from the middle of the weapon to where the cape may come
const WAIST := 0.2             ## and from his spine
const BENT := 0.42             ## and when he bends low: the cape hangs away from the weapon then
const ALONG := 0.36            ## so far up the staff his fist lets go of it
const SWINGS := ["walk", "run", "sneak"]        ## the arms take turns in these
const STILL := ["idle", "crouch", "jump"]
const ARM := ["clavicle", "upperarm", "lowerarm", "hand"]

var hero: Hero
var away := false
var _sides: Array = []         ## for each weapon: its bone, its hand, and where it hangs, from the chest
var _tracks := {}
var _fence: SpringBoneCollisionPlane3D      ## the cape stays between it and his back
var _give := 0.0
var _rod: SpringBoneCollisionCapsule3D     ## what keeps the cape off the staff in his hand
var _thick := 0.0
var _at := Transform3D.IDENTITY             ## where it stands, from the chest
var _clip := ""
var _mix := 1.0
var _had := {}                  ## the free arm as it was when the clip changed
var _now := {}
var _road := {}                 ## for each hand, its turn and the turn it goes to, a picture ago


static func to(h: Hero) -> Stow:
	var s := Stow.new()
	s.hero = h
	h.skel.add_child(s)
	h.skel.move_child(s, h.springs.get_index())      # before the cloth, so that it follows
	return s


func _ready() -> void:
	var s := hero.skel
	var chest := s.get_bone_global_rest(s.find_bone("spine_03"))
	for n: String in ["pole", "pole_l"]:
		if s.find_bone(n) < 0:
			continue
		var hang := ACROSS
		if not hero._back.is_empty():                # the sabres: where their copies hang
			var fist := s.get_bone_global_rest(s.find_bone(n)).orthonormalized()
			hang = Transform3D(Basis.IDENTITY, -chest.origin) * chest * hero._back[_sides.size()].transform * fist
		_sides.append([n, "_r" if n == "pole" else "_l", hang, ALONG])
	if _sides.is_empty():
		return
	_fence = SpringBoneCollisionPlane3D.new()
	hero.springs.add_child(_fence)
	_fence.set_bone_name("spine_03")
	for q in hero.springs.get_children():
		if q is SpringBoneCollisionCapsule3D and q.bone_name == "pole":
			_rod = q
			_thick = q.radius
	_lay()


## It lies along the weapons, a little before the nearest of them; what it lets through is on the side of its Y.
func _lay() -> void:
	var along: Vector3 = (_sides[0][2] as Transform3D).basis.y.normalized()
	var near := -9.0
	for q: Array in _sides:
		near = maxf(near, (q[2] as Transform3D).origin.z)
	var out := (Vector3.BACK - along * along.z).normalized() if _sides.size() == 1 else Vector3.BACK
	var mid: Vector3 = (_sides[0][2] as Transform3D).origin
	_at = Transform3D(Basis(Quaternion(Vector3.UP, out)), Vector3(mid.x, mid.y, near) + out * ROOM)
	_stand(smoothstep(0.45, 1.0, w))


## When he bends low his back is round: the fence gives way to it, or it would push the cape into him.
func _bow() -> void:
	var s := get_skeleton()
	var c := s.get_bone_global_pose(_bone("spine_03"))
	var chest := Transform3D(c.basis.orthonormalized() * s.get_bone_global_rest(_bone("spine_03")).basis.orthonormalized().inverse(), c.origin) * _at
	var low := INF
	for n: String in ["pelvis", "spine_01", "spine_02"]:
		if _bone(n) >= 0:
			low = minf(low, chest.basis.y.dot(s.get_bone_global_pose(_bone(n)).origin - chest.origin))
	_give = maxf(0.0, lerpf(WAIST, BENT, hero.bow) - low)


## The fence comes up from behind as the weapon arrives, and goes away with it.
func _stand(k: float) -> void:
	var bone := Transform3D(get_skeleton().get_bone_global_rest(_bone("spine_03")).basis.orthonormalized().inverse(), Vector3.ZERO)
	var here := bone * (_at * Transform3D(Basis.IDENTITY, Vector3(0, -2.5 * (1.0 - k) * (1.0 - k) - _give * 1.6, 0)))
	_fence.set_position_offset(here.origin)
	if _rod:
		_rod.radius = lerpf(_thick, 0.02, k)      # on his back the fence does this work, and the wide berth of a swung staff would press the cape into him
	_fence.set_rotation_offset(here.basis.get_rotation_quaternion())


## Where a weapon hangs, for one that is changed (arms.gd).
func hang(i: int) -> Transform3D:
	return _sides[i][2]


func hangs(i: int, at: Transform3D, along: float) -> void:
	_sides[i][2] = at
	_sides[i][3] = along
	_lay()


## The key.
func toggle() -> void:
	var main: Node3D = hero.reach.main
	if main and main.busy():
		return
	away = not away
	Sound.any("swing", 0.0, -12.0)


func _process_modification_with_delta(dt: float) -> void:
	if hero == null or _sides.is_empty():
		return
	var main: Node3D = hero.reach.main
	var blow: bool = main != null and main._act != ""
	if blow:
		away = false
	w = move_toward(w, 1.0 if away else 0.0, dt / (HASTE if blow else TAKES))
	_stand(smoothstep(0.45, 1.0, w))
	_bow()
	if w <= 0.0:
		_road.clear()
		return
	var s := get_skeleton()
	var c := s.get_bone_global_pose(_bone("spine_03"))
	var chest := Transform3D(c.basis.orthonormalized() * s.get_bone_global_rest(_bone("spine_03")).basis.orthonormalized().inverse(), c.origin)
	var lift := smoothstep(0.0, 0.5, w) * (1.0 - smoothstep(0.5, 1.0, w))
	var free := smoothstep(0.5, 0.95, w)
	var held := []
	for q: Array in _sides:
		held.append([s.get_bone_global_pose(_bone(q[0])), s.get_bone_global_pose(_bone("hand" + q[1]))])
	if hero.kind == "monkey":
		_free(s, chest, free, dt)
	for i in _sides.size():
		var q: Array = _sides[i]
		var out := -1.0 if q[1] == "_r" else 1.0
		var size: Vector3 = s.get_bone_pose_scale(_bone(q[0]))
		var pole: Transform3D = held[i][0]
		pole.basis = pole.basis.orthonormalized()
		var hand: Transform3D = held[i][1]
		hand.basis = hand.basis.orthonormalized()
		var rel := pole.affine_inverse() * hand
		var hang: Transform3D = chest * (q[2] as Transform3D)
		var top := hang * Transform3D(Basis.IDENTITY, Vector3(0, q[3] if hero._back.is_empty() else 0.0, 0))
		var goal := top * rel
		goal.origin += chest.basis * Vector3(out * 0.22, 0.05, 0.12) * sin(PI * lift)      # round the shoulder, not through it
		short[i] = _reach(s, ["upperarm" + q[1], "lowerarm" + q[1], "hand" + q[1]], goal, chest.basis * Vector3(out * 0.9, 0.55, 0.35), lift)
		# the hand turns the same way round all the way: half a turn has two roads, and the shorter one may change under it
		var from := hand.basis.get_rotation_quaternion()
		var turned := goal.basis.orthonormalized().get_rotation_quaternion()
		if _road.has(i):
			from = from if from.dot(_road[i][0]) >= 0.0 else -from
			turned = turned if turned.dot(_road[i][1]) >= 0.0 else -turned
		elif from.dot(turned) < 0.0:
			turned = -turned
		_road[i] = [from, turned]
		if lift > 0.0:
			var wrist := s.get_bone_global_pose(_bone("hand" + q[1]))
			wrist.basis = Basis(from.slerpni(turned, lift).normalized())
			s.set_bone_global_pose(_bone("hand" + q[1]), wrist)
		if hero.kind != "monkey":
			_open(s, q[1], free)
		var fist := s.get_bone_global_pose(_bone("hand" + q[1]))
		fist.basis = fist.basis.orthonormalized()
		var inhand := fist * rel.affine_inverse()
		var on := top.interpolate_with(hang, smoothstep(0.5, 0.85, w)) if w > 0.5 else inhand
		s.set_bone_global_pose(_bone(q[0]), Transform3D(on.basis.orthonormalized().scaled_local(size), on.origin))


## An empty hand is not a fist.
func _open(s: Skeleton3D, side: String, k: float) -> void:
	for f: String in ["index", "middle", "ring", "pinky"]:
		for j: String in CURL:
			var b := _bone("%s_%s%s" % [f, j, side])
			var loose := s.get_bone_rest(b).basis.get_rotation_quaternion() * Quaternion(Vector3.RIGHT, deg_to_rad(CURL[j] * 0.3))
			s.set_bone_pose_rotation(b, s.get_bone_pose_rotation(b).slerp(loose, k))


func _turn(a: Animation, clip: String, bone: String, t: float, s: Skeleton3D) -> Quaternion:
	if not _tracks.has(clip):
		_tracks[clip] = {}
		for i in a.get_track_count():
			if a.track_get_type(i) == Animation.TYPE_ROTATION_3D:
				_tracks[clip][String(a.track_get_path(i).get_subname(0))] = i
	var i: int = _tracks[clip].get(bone, -1)
	return a.rotation_track_interpolate(i, t) if i >= 0 else s.get_bone_rest(_bone(bone)).basis.get_rotation_quaternion()


## The arm that held the staff does what the other arm does, seen in a mirror; walking and running, half a stride later.
func _free(s: Skeleton3D, chest: Transform3D, k: float, dt: float) -> void:
	var clip := String(hero.anim.current_animation)
	if clip != _clip:
		_clip = clip
		_had = _now.duplicate()
		_mix = 0.0 if not _had.is_empty() else 1.0
	_mix = minf(1.0, _mix + dt / 0.25)
	if k <= 0.0:
		_now.clear()
		return
	if clip in SWINGS or clip in STILL:
		var a := hero.anim.get_animation(clip)
		var t := hero.anim.current_animation_position
		if clip in SWINGS:
			t = fposmod(t + a.length / 2.0, a.length)
		var up := s.get_bone_global_rest(_bone("spine_03")).basis.get_rotation_quaternion()      # the left arm's chain, hung on a chest at rest
		var over := Quaternion.IDENTITY
		for n: String in ARM:
			up = up * _turn(a, clip, n + "_l", t, s)
			var by := up * s.get_bone_global_rest(_bone(n + "_l")).basis.get_rotation_quaternion().inverse()
			var right := Quaternion(by.x, -by.y, -by.z, by.w) * s.get_bone_global_rest(_bone(n + "_r")).basis.get_rotation_quaternion()
			_now[n + "_r"] = (over.inverse() if n != "clavicle" else s.get_bone_global_rest(_bone("spine_03")).basis.get_rotation_quaternion().inverse()) * right
			over = right
	else:
		for n: String in ARM:                          # lying, rolling: his arm has work of its own
			_now[n + "_r"] = s.get_bone_pose_rotation(_bone(n + "_r"))
	for n: String in ARM:
		var b := _bone(n + "_r")
		var q: Quaternion = (_now[n + "_r"] as Quaternion).normalized()
		if _mix < 1.0 and _had.has(n + "_r"):
			q = (_had[n + "_r"] as Quaternion).normalized().slerp(q, smoothstep(0.0, 1.0, _mix))
			_now[n + "_r"] = q
		s.set_bone_pose_rotation(b, s.get_bone_pose_rotation(b).slerp(q, k))
	_open(s, "_r", k)
