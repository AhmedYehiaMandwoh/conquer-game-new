class_name Reach
extends SkeletonModifier3D
## Keeps him and his weapon out of walls and trees. Two things:
## a blow carries him: how far the clip moves his hips is taken from the picture and given to the body that walls stop (main.gd asks step());
## and a staff that meets something solid draws itself in to the fist for that moment, as this staff may, and comes out again behind it.

const HOLD := 0.25             ## s the hips stay over his feet after a blow, until the next clip has blended in
const LEAST := 0.04
const LIMBS := {"head": 0.15, "spine_03": 0.22, "pole": 0.21, "pole_l": 0.21, "hand_r": 0.08, "hand_l": 0.08, "lowerarm_r": 0.07, "lowerarm_l": 0.07}   ## what stands out of his body when he strikes, and how thick it is

var main: Node3D
var ends := {"pole": [-1.03, 1.42]}   ## how far each weapon goes from the fist along its bone
var size := {}                 ## what is left of its length now
var struck: Callable           ## told once a blow that the weapon met something: the place, the way off it, what
var push := Vector3.ZERO       ## how far a limb is inside something
var _clip := ""
var _was := Vector3.ZERO
var _w := 0.0
var _rest := 0.0
var _left := Vector3.ZERO
var _told := -1


func _hips(clip: String, at: float) -> Vector3:
	var a := main.anim.get_animation(clip) as Animation
	for i in a.get_track_count():
		if a.track_get_type(i) == Animation.TYPE_POSITION_3D and String(a.track_get_path(i)).ends_with(":pelvis"):
			var s := get_skeleton()
			return s.get_bone_global_rest(s.get_bone_parent(s.find_bone("pelvis"))) * a.position_track_interpolate(i, at)
	return Vector3.ZERO


## How far the blow moves him since the last call, on the ground, in the world.
func step() -> Vector3:
	if main == null or main._act == "" or main.dodge.on != "" or not main.anim.is_playing() or main.anim.current_animation != main._act:
		_clip = ""
		return Vector3.ZERO
	var key := "%s%d" % [main._act, main._blow]
	var now := _hips(main._act, main.anim.current_animation_position)
	if _clip != key:
		_clip = key
		_was = _hips(main._act, 0.0)
	var d := now - _was
	_was = now
	d.y = 0.0
	return get_skeleton().global_basis * d


func _process_modification_with_delta(dt: float) -> void:
	if main == null or not main.me.is_inside_tree():
		return
	var s := get_skeleton()
	var blow: bool = main._act != "" and main.dodge.on == ""
	_rest = HOLD if blow else maxf(0.0, _rest - dt)
	var hips := s.find_bone("pelvis")
	if blow and _w < 1.0:
		var o := s.get_bone_global_pose(hips).origin
		_left = Vector3(o.x, 0.0, o.z) * (1.0 - _w)          # where he was goes over into where the blow has him
		_w = 1.0
	elif _rest <= 0.0 or main.dodge.on != "":
		_w = move_toward(_w, 0.0, dt / 0.15)
	_left = _left.move_toward(Vector3.ZERO, dt * 2.5)
	if _w > 0.0:
		var p := s.get_bone_global_pose(hips)
		p.origin += (_left - Vector3(p.origin.x, 0.0, p.origin.z)) * _w
		s.set_bone_global_pose(hips, p)
	push = Vector3.ZERO
	for q in s.get_children():
		if q is Grip and q.w > 0.0:
			size.clear()
			return                                        # a rope or the water has his hands
	var room := main.get_world_3d().direct_space_state
	var to := s.get_global_transform_interpolated()
	var me: Vector3 = main.me.get_global_transform_interpolated().origin
	if blow:
		for i in 3:
			var deep := _inside(s, to, me, room)
			if deep == Vector3.ZERO:
				break
			push += deep
			var p := s.get_bone_global_pose(hips)             # the picture at once, the body itself in main.gd
			p.origin += to.basis.inverse() * deep
			s.set_bone_global_pose(hips, p)
	for n: String in ends:
		var b := s.find_bone(n)
		var p := s.get_bone_global_pose(b)
		var fist := to * p.origin
		var k := 1.0
		for e: float in ends[n]:
			var line := to.basis * p.basis.y * e
			var ray := PhysicsRayQueryParameters3D.create(fist, fist + line + line.normalized() * 0.03, 1)
			var hit := room.intersect_ray(ray)
			if hit and absf(hit.normal.y) < 0.7:
				k = minf(k, maxf(LEAST, ((hit.position - fist).length() - 0.03) / line.length()))
				if blow and _told != main._blow and struck.is_valid():
					_told = main._blow
					struck.call(hit.position, hit.normal, hit.collider)
		size[n] = minf(k, move_toward(size.get(n, 1.0), 1.0, dt * 5.0))
		if size[n] < 1.0:
			p.basis = p.basis.scaled_local(Vector3(1.0, size[n], 1.0))
			s.set_bone_global_pose(b, p)


## How far the limb that is deepest in something has to come out of it.
func _inside(s: Skeleton3D, to: Transform3D, me: Vector3, room: PhysicsDirectSpaceState3D) -> Vector3:
	var most := Vector3.ZERO
	for n: String in LIMBS:
		var b := s.find_bone(n)
		if b < 0:
			continue
		var at := to * s.get_bone_global_pose(b).origin
		var out := Vector3(at.x - me.x, 0.0, at.z - me.z)
		if out.length() < 0.05:
			continue
		var far := out.length() + float(LIMBS[n])
		var ray := PhysicsRayQueryParameters3D.create(at - out, at - out + out.normalized() * far, 1)
		var hit := room.intersect_ray(ray)
		if hit and absf(hit.normal.y) < 0.7:
			var deep: Vector3 = -out.normalized() * (far - (hit.position - ray.from).length())      # back the way it came
			if deep.length() > most.length():
				most = deep
	return most
