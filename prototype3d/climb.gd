class_name Climb
extends Node
## Climbing: only where a rope hangs, or the ladder of the bell's frame stands. A fast way up to a roof, and down again.
## Each hand holds one spot of the rope while his body passes it, then reaches for the next. war.gd owns one of these.

const UP := 2.5                ## metres a second
const HURRY := 3.5             ## with the run key
const DOWN := 3.2
const SLIDE := 6.5             ## down, with the run key
const NEAR := 1.25             ## from how far he takes hold
const OVER := 0.95             ## seconds from the rope's end onto the roof
const JUMP := Vector2(6.4, 6.0)  ## off the rope: away, and up
const HOLD := 0.62             ## the part of a stroke in which the hand holds
const KINDS := {               ## stroke, hands' highest reach over his soles, feet's highest, his distance from it
	"rope": {"stroke": 0.9, "hands": 2.05, "feet": 0.68, "away": 0.40},
	"ladder": {"stroke": 0.84, "hands": 1.90, "feet": 0.64, "away": 0.37},
}

var war: Node3D
var grip: Grip
var lines := []                ## {kind, i, base, most, top, into, left, t}
var on := {}                   ## the one he is on
var high := 0.0                ## his soles over its foot
var over := -1.0               ## 0 at the rope's end .. 1 on the roof
var up := 0.0                  ## the check climbs with this: 1 up, -1 down
var _way := 1.0
var _from := Vector3.ZERO
var _in := 0.0                 ## 0 he takes hold .. 1 he hangs
var _land := Vector3.ZERO
var _speed := 0.0
var _beat := 0


func build() -> void:
	var ropes: Array = war.war.things.filter(func(q: Array) -> bool: return q[0] == "rope1")
	var hooks: Array = war.war.things.filter(func(q: Array) -> bool: return q[0] == "hook1")
	for i in war.war.climb.size():
		var c: Dictionary = war.war.climb[i]
		var at := Vector3(c.foot[0], c.foot[1], c.foot[2])
		var l := {"i": i, "base": war.high_at(at.x, at.z)}
		for j in ropes.size():
			var q: Array = ropes[j]
			if Vector2(q[1] - at.x, q[3] - at.z).length() < 0.3:
				l.kind = "rope"
				l.t = Transform3D(Basis(Vector3(q[4], q[7], q[10]), Vector3(q[5], q[8], q[11]), Vector3(q[6], q[9], q[12])), Vector3(q[1], q[2], q[3]))
				l.into = Vector3(hooks[j][1] - q[1], 0, hooks[j][3] - q[3]).normalized()
				l.top = c.top[1]
				l.most = l.top - 0.05 - KINDS.rope.hands - l.base
		if not l.has("kind"):                        # the ladder leans on the frame that holds the great rope
			var out := Vector3(cos(deg_to_rad(118.0)), 0, -sin(deg_to_rad(118.0)))
			l.kind = "ladder"
			l.into = -out
			l.base = at.y
			l.t = Transform3D(Basis(), at + Vector3(-sin(deg_to_rad(118.0)), 0, -cos(deg_to_rad(118.0))) * 1.65)
			l.top = at.y + 13.02
			l.most = 0.2 + 29 * 0.42 - KINDS.ladder.hands
		l.left = Vector3.UP.cross(l.into)
		lines.append(l)
	var m := StandardMaterial3D.new()
	m.albedo_color = Color("c2a06a")
	m.roughness = 0.95
	m.vertex_color_use_as_albedo = true
	var twisted := _twisted()
	for l: Dictionary in lines:
		if l.kind == "rope":
			var o := MeshInstance3D.new()
			o.mesh = twisted
			o.material_override = m
			o.transform = l.t
			o.visibility_range_end = 90.0
			war.add_child(o)
	grip = Grip.new()
	war.hero.skel.add_child(grip)
	war.hero.skel.move_child(grip, war.hero.springs.get_index())      # before the cloth, so that it follows
	grip.ask = _pose


## The rope as it was drawn, its bends, knots and coil, but of three strands laid round one another.
func _twisted() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var line: Array[Vector3] = []
	for i in 401:
		var t := i / 400.0
		line.append(Vector3(0.10 * sin(t * 5.0), 7.0 * t + 0.25, -0.06 * sin(t * 7.0)))
	_lay(st, line, 0.040, 0.15)
	for i in 8:                                        # a knot: the rope round itself
		var at := line[i * 50]
		var knot: Array[Vector3] = []
		for j in 31:
			var a := TAU * 2.2 * j / 30.0
			knot.append(at + Vector3(cos(a) * 0.048, (j / 30.0 - 0.5) * 0.09, sin(a) * 0.048))
		_lay(st, knot, 0.026, 0.10)
	var coil: Array[Vector3] = []                      # what is left of it lies at the foot
	for j in 161:
		var a := TAU * 3.6 * j / 160.0
		var r := 0.42 - 0.10 * j / 160.0
		coil.append(Vector3(0.15 + cos(a) * r, 0.06 + 0.17 * j / 160.0, 0.1 + sin(a) * r))
	coil.append(line[0])
	_lay(st, coil, 0.040, 0.15)
	st.index()
	return st.commit()


func _lay(st: SurfaceTool, line: Array[Vector3], thick: float, pitch: float) -> void:
	var r := thick * 0.56                              # of a strand
	var gone := 0.0
	var rings := []
	var side := Vector3.RIGHT if absf((line[1] - line[0]).normalized().x) < 0.8 else Vector3.BACK
	for i in line.size():
		var d := (line[mini(i + 1, line.size() - 1)] - line[maxi(i - 1, 0)]).normalized()
		gone += line[i].distance_to(line[i - 1]) if i else 0.0
		side = (side - d * side.dot(d)).normalized()
		var other := d.cross(side)
		var ring := []
		for k in 3:
			var a := TAU * (gone / pitch + k / 3.0)
			var c := line[i] + (side * cos(a) + other * sin(a)) * thick * 0.5
			for j in 7:
				var b := TAU * j / 6.0
				var n := side * cos(b) + other * sin(b)
				ring.append([c + n * r, n, clampf(0.55 + 0.5 * (c + n * r - line[i]).length() / thick, 0.0, 1.0)])      # darker in the grooves
		rings.append(ring)
	for i in rings.size() - 1:
		for k in 3:
			for j in 6:
				var q := k * 7 + j
				for v: Array in [rings[i][q], rings[i + 1][q + 1], rings[i + 1][q], rings[i][q], rings[i][q + 1], rings[i + 1][q + 1]]:
					st.set_normal(v[1])
					st.set_color(Color(v[2] * v[2], v[2] * v[2], v[2] * v[2]))
					st.add_vertex(v[0])


## Where the rope, or the middle of the ladder, is at this height of the world.
func centre(l: Dictionary, y: float) -> Vector3:
	if l.kind == "rope":
		var t := clampf((y - l.t.origin.y - 0.25) / 7.0, 0.0, 1.0)
		var p: Vector3 = l.t * Vector3(0.10 * sin(t * 5.0), 0, -0.06 * sin(t * 7.0))
		return Vector3(p.x, y, p.z)
	var p: Vector3 = l.t.origin - l.into * (2.5 - 2.3 * clampf((y - l.t.origin.y - 0.2) / 12.6, 0.0, 1.0))
	return Vector3(p.x, y, p.z)


func _hang(l: Dictionary, h: float) -> Vector3:
	var p: Vector3 = centre(l, l.base + h + 1.1) - l.into * float(KINDS[l.kind].away)
	return Vector3(p.x, l.base + h, p.z)


## Where he comes to stand at its upper end.
func landing(l: Dictionary) -> Vector3:
	var p: Vector3 = centre(l, l.top) + l.into * (1.0 if l.kind == "rope" else 0.2)
	var hit := war.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(p.x, l.top + 1.6, p.z), Vector3(p.x, l.top - 0.8, p.z), 1 | 8))
	return hit.position if hit else Vector3.INF


## The rope he could take hold of from here, and from which end: {line, over}.
func near() -> Dictionary:
	if not on.is_empty():
		return {}
	var he: Vector3 = war.me.position
	for l: Dictionary in lines:
		if absf(l.t.origin.x - he.x) > 5.0 or absf(l.t.origin.z - he.z) > 5.0:
			continue
		var c := centre(l, he.y + 1.1)
		if Vector2(c.x - he.x, c.z - he.z).length() < NEAR and he.y > l.base - 0.8 and he.y < l.base + l.most + 1.2:
			return {"line": l, "over": false}
		if absf(he.y - l.top) < 1.2:
			var p := landing(l)
			if p != Vector3.INF and Vector2(p.x - he.x, p.z - he.z).length() < 1.7:
				return {"line": l, "over": true}
	return {}


## Something lies by the rope: the key is for it when he looks down at it, and else for the rope.
func first(n: Dictionary) -> bool:
	var loot: WarLoot = war.loot
	if n.is_empty() or (loot.picked == 0 and loot.box == 0):
		return not n.is_empty()
	if not n.over:
		return war.pitch > -0.55
	return loot._aim(centre(n.line, n.line.top)) < loot._aim(loot.boxes[loot.box].at + Vector3(0, 0.3, 0) if loot.box else loot._find(loot.picked).get("at", Vector3.INF))


func says(n: Dictionary) -> String:
	return "Climb down" if n.over else "Climb the " + n.line.kind


func take(n: Dictionary) -> void:
	if war._act != "" or war.houses.leaping >= 0.0:
		return
	if war.stance:
		war.set_stance(0)
		if war.stance:
			return
	on = n.line
	_from = war.me.position
	_in = 0.0
	_speed = 0.0
	war.path.clear()
	if n.over:
		_land = landing(on)
		over = 1.0
		_way = -1.0
		high = on.most
	else:
		over = -1.0
		high = clampf(_from.y - on.base, 0.05, on.most)
	_beat = _beats()
	_sound()


## Lets go: with a jump he is thrown clear, away from the wall or where he steers.
func leave(jump := false) -> void:
	var v := Vector3.ZERO
	if jump:
		var d: Vector3 = Vector3(sin(war.yaw), 0, cos(war.yaw)) * (war._held("forward") - war._held("back")) + Vector3(-cos(war.yaw), 0, sin(war.yaw)) * (war._held("right") - war._held("left"))
		d = d.normalized() if d.length() > 0.1 else -on.into
		if d.dot(on.into) > 0.0 and over < 0.0:      # not into the wall
			d = (d - on.into * d.dot(on.into) * 1.3).normalized()
		v = d * JUMP.x + Vector3.UP * JUMP.y
		war.face = atan2(d.x, d.z)
		war._sky = true
		war.hop = false
	on = {}
	over = -1.0
	war.me.velocity = v
	war.air = 0.0


## One step of it, in place of walking.
func carry(dt: float) -> void:
	var me: CharacterBody3D = war.me
	var was := me.position
	var l := on
	var want: float = up if up != 0.0 else war._held("forward") - war._held("back")
	var fast: bool = war.fast or war._held("run") > 0.0
	_in = minf(1.0, _in + dt / 0.28)
	if over >= 0.0:
		over = clampf(over + _way * dt / OVER, 0.0, 1.0)
		var a := _hang(l, l.most)
		var p := a.lerp(_land, smoothstep(0.42, 1.0, over))
		p.y = lerpf(a.y, _land.y, smoothstep(0.0, 0.78, over)) + sin(clampf((over - 0.4) / 0.6, 0.0, 1.0) * PI) * 0.12
		p -= l.into * 0.16 * sin(PI * clampf(over / 0.5, 0.0, 1.0))         # his head goes round the beam, not through it
		me.position = _from.lerp(p, smoothstep(0.0, 1.0, _in)) if _way < 0.0 else p
		if over >= 1.0 and _way > 0.0:
			me.position = _land + Vector3(0, 0.02, 0)
			leave()
			war._step = 0.0
			Sound.play("step_wood", 0.0, -8.0)
		elif over <= 0.0 and _way < 0.0:
			over = -1.0
	else:
		var go := 0.0
		if want > 0.0:
			go = HURRY if fast else UP
		elif want < 0.0:
			go = -(SLIDE if fast else DOWN)
		elif _in >= 1.0:                               # he stops with both hands on it
			var k: Dictionary = KINDS[l.kind]
			var p: float = fposmod((l.base + high - _first(l, k.hands)) / k.stroke, 0.5)
			if p > HOLD - 0.5:
				go = (0.5 - p if p > 0.31 else HOLD - 0.5 - p) * k.stroke * 9.0
				go = clampf(go, -1.2, 1.2) if absf(go) > 0.02 else 0.0
				if high >= l.most - 0.02 or high <= 0.06:
					go = 0.0
		_speed = lerpf(_speed, go, 1.0 - exp(-dt * 16.0))
		high += _speed * dt
		if high >= l.most:
			high = l.most
			_speed = minf(_speed, 0.0)
			if want > 0.0 and _in >= 1.0:
				_land = landing(l)
				if _land != Vector3.INF:
					over = 0.0
					_way = 1.0
		me.position = _from.lerp(_hang(l, high), smoothstep(0.0, 1.0, _in))
		if high <= 0.0 and want < 0.0:
			leave()
		high = maxf(high, 0.0)
		if on and _beats() != _beat:
			_beat = _beats()
			_sound()
	war.face = lerp_angle(war.face, atan2(l.into.x, l.into.z), 1.0 - exp(-dt * 16.0))
	war.body.rotation.y = war.face
	war.air = 0.0
	if on:
		me.velocity = Vector3.ZERO
	war.hero.steps.on = false
	war.hero.wind((me.position - was) / dt * 0.6)
	if war.anim.current_animation != "idle":
		war.anim.play("idle", 0.2)
	war.anim.speed_scale = 0.5
	if not on.is_empty() and (war.hop or war._held("jump") > 0.0) and not war._sky and _in >= 1.0 and over < 0.0:
		leave(true)
	elif war._held("jump") == 0.0 and not war.hop and on:
		war._sky = false


func _process(dt: float) -> void:
	if grip:
		grip.w = move_toward(grip.w, 0.0 if on.is_empty() else 1.0, dt / 0.22)


func _first(l: Dictionary, reach: float) -> float:
	return l.t.origin.y + 0.2 - reach                 # so that on a ladder the hands meet the rungs


func _beats() -> int:
	var k: Dictionary = KINDS[on.kind]
	return floori((on.base + high - _first(on, k.hands)) / k.stroke * 2.0)


func _sound() -> void:
	Sound.play("step_wood" if on.kind == "ladder" else "step_grass", 0.0, -13.0)


## Where hands and feet are now, for the skeleton. Asked at every picture, so it reckons with where he is drawn.
func _pose(s: Skeleton3D) -> void:
	if on.is_empty():                                  # he let go: the last hold fades
		return
	var me: CharacterBody3D = war.me
	var xf := me.get_global_transform_interpolated() * (me.global_transform.affine_inverse() * s.global_transform)
	var inv := xf.affine_inverse()
	var turn := inv.basis.orthonormalized()
	var l := on
	var k: Dictionary = KINDS[l.kind]
	var y := me.get_global_transform_interpolated().origin.y
	if over >= 0.0:
		y = l.base + l.most
	elif _in < 1.0:
		y = l.base + high
	var tilt := 0.0
	for i in 2:
		var side := 1.0 if i == 0 else -1.0
		var p: float = fposmod((y - _first(l, k.hands)) / k.stroke + 0.5 * i, 1.0)
		var rise := _stroke(p)
		var at: float = y + k.hands - rise.x * k.stroke
		tilt += side * (1.0 - rise.x) * 0.5
		var hold := centre(l, at)
		var hand: Basis
		if l.kind == "rope":
			hold += (l.left * side * 0.07 - l.into * 0.05) * rise.y
			hand = _hand(i, (l.into * 0.85 - l.left * side * 0.45 + Vector3.UP * 0.25).normalized(), Vector3.UP)
		else:
			hold += l.left * side * 0.23 + (-l.into * 0.12 + Vector3.UP * 0.05) * rise.y
			hand = _hand(i, (Vector3.UP * 0.9 + l.into * 0.45).normalized(), -l.left * side)
		grip.fist[i] = 1.0 - 0.55 * rise.y
		grip.arm[i] = 1.0
		var f: float = fposmod((y - _first(l, k.feet)) / k.stroke + 0.5 * i, 1.0) if l.kind == "ladder" else fposmod((y - _first(l, k.hands)) / k.stroke, 1.0)
		var step := _stroke(f)
		var sole: Vector3 = centre(l, y + k.feet - step.x * k.stroke)
		var boot: Basis
		if l.kind == "rope":
			sole += l.left * side * (0.085 + 0.06 * step.y) - l.into * 0.13 + Vector3.UP * (0.05 * side)
			boot = Basis(l.left, 0.45) * Basis(l.into, side * 0.30)
		else:
			sole += l.left * side * 0.17 - l.into * (0.13 + 0.14 * step.y) + Vector3.UP * 0.17
			boot = Basis(l.left, -0.05)
		grip.leg[i] = 1.0
		if over >= 0.0:                                # from the rope's end over the edge
			var beam: Vector3 = centre(l, l.top) + l.left * side * 0.07 + Vector3.UP * (0.02 if l.kind == "rope" else -0.55)
			var edge: Vector3 = centre(l, l.top) + l.left * side * 0.30 + (l.into * 0.72 + Vector3.UP * 0.12 if l.kind == "rope" else l.into * 0.05 + Vector3.UP * 0.03)
			var late := 0.06 * i
			hold = hold.lerp(beam, smoothstep(0.0, 0.2, over)).lerp(edge, smoothstep(0.30 + late, 0.46 + late, over))
			hold.y += 0.12 * sin(PI * clampf((over - 0.30 - late) / 0.16, 0.0, 1.0))
			var flat := _hand(i, (l.into - l.left * side * 0.3).normalized(), -l.left * side)
			hand = Basis(hand.get_rotation_quaternion().slerp(flat.get_rotation_quaternion(), smoothstep(0.30, 0.46, over)))
			grip.fist[i] = 1.0 - 0.8 * smoothstep(0.3, 0.45, over)
			grip.arm[i] = 1.0 - smoothstep(0.72, 0.95, over)
			var mine := xf * Vector3(side * 0.13, 0.42 if i else 0.30, 0.16)
			sole = sole.lerp(mine, smoothstep(0.05, 0.35, over))
			grip.leg[i] = 1.0 - smoothstep(0.62, 0.95, over)
		# the palm, not the wrist, is on it
		hold -= hand.y * 0.105 + hand.x * side * (0.040 if l.kind == "rope" else 0.055)
		grip.hands[i] = Transform3D(turn * hand, inv * hold)
		grip.boots[i] = Transform3D(turn * boot * xf.basis.orthonormalized() * s.get_bone_global_rest(s.find_bone("foot_l" if i == 0 else "foot_r")).basis.orthonormalized(), inv * sole)
	var free := 1.0 - smoothstep(0.1, 0.5, over) if over >= 0.0 else 1.0
	grip.roll = tilt * 0.34 * free
	grip.look = lerpf(grip.look, 0.55 if _speed > 0.3 else (-0.5 if _speed < -0.3 else 0.15), 0.08)
	grip.lean = (sin(clampf((over - 0.3) / 0.7, 0.0, 1.0) * PI) * 0.75 if over >= 0.0 else -0.04)


## A limb's stroke: x, how much of it his body has passed (1 before the hand lets go of it, back to 0); y, how free it is.
func _stroke(p: float) -> Vector2:
	if p < HOLD:
		return Vector2(p, 0.0)
	var u := (p - HOLD) / (1.0 - HOLD)
	return Vector2(HOLD * (1.0 - smoothstep(0.0, 1.0, u)), sin(u * PI))


## A hand whose fingers point along `fingers` and whose thumb is towards `thumb`.
func _hand(_i: int, fingers: Vector3, thumb: Vector3) -> Basis:
	var x := fingers.cross(thumb).normalized()
	return Basis(x, fingers, x.cross(fingers))
