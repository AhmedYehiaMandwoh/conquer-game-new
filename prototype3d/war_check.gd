extends Node
## Walks the war map by itself: --walk tests the ground, the river, the crossings and the bell, --shots takes pictures, --bench measures speed.
var main: Node3D
var bad := 0
var why := ""


func check(what: String, ok: bool, more := "") -> void:
	print("CHECK %s: %s %s" % ["ok" if ok else "FAIL", what, more])
	if not ok:
		bad += 1


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var out := "."
	for q in a:
		if q.begins_with("--out="):
			out = q.trim_prefix("--out=")
	main.set_process_unhandled_input(false)              # a hand on the mouse does not turn the camera meanwhile
	await get_tree().create_timer(1.0).timeout
	for q in a:                                          # --walk runs all, --walk=bell,land only those
		if q.begins_with("--walk"):
			await walk(q.trim_prefix("--walk").trim_prefix("=").split(",", false))
	if "--cells" in a:
		await cells(out)
	if "--shots" in a:
		await shots(out, a)
	if "--loot" in a:
		await things(out)
	if "--drop" in a:
		await drop_pictures(out)
	if "--forge" in a:
		await forge_pictures(out)
	if "--court" in a:
		await court_pictures(out)
	if "--falls" in a:
		await cliff_pictures(out)
	if "--fall" in a:
		await fall_pictures(out)
	if "--bag" in a:
		await bag_pictures(out)
	if "--swim" in a:
		await swim_pictures(out)
	if "--ring" in a:
		await ring_pictures(out)
	if "--win" in a:
		await win_pictures(out)
	if "--coffer" in a:
		await coffers(out)
	if "--rooms" in a:
		await pictures(out)
	if "--bench" in a or "--warbench" in a:
		await bench()
	print("TOUR done, %d failed" % bad)
	get_tree().quit(1 if bad else 0)


func here() -> Vector2:
	return Vector2(main.me.position.x, main.me.position.z)


## Runs him through these places; he jumps when he is held up, as a player would. True if he came to the last one.
func go(points: Array, seconds: float, leaps := true, near := 0.9) -> bool:
	main.fast = true
	var left := seconds
	var stuck := 0.0
	for p: Vector2 in points:
		while here().distance_to(p) > near:
			var d := p - here()
			main.steer = Vector3(d.x, 0, d.y)
			var was := here()
			await get_tree().physics_frame
			var dt := get_physics_process_delta_time()
			left -= dt
			stuck = stuck + dt if here().distance_to(was) < dt * 0.7 else 0.0
			main.hop = leaps and stuck > 0.25
			if left < 0.0:
				main.steer = Vector3.ZERO
				main.hop = false
				return false
	main.steer = Vector3.ZERO
	main.hop = false
	return true


func put(p: Vector2) -> void:
	main.set_down(p.x, p.y, 0.0)
	main._lawn(true)
	for i in 20:
		await get_tree().physics_frame


func walk(only: PackedStringArray) -> void:
	var s := func(a: float, r: float) -> Vector2: return main.spot(a, r)
	Engine.time_scale = 3.0
	Engine.physics_ticks_per_second = 180
	Engine.max_physics_steps_per_frame = 30
	if only.is_empty() or "cross" in only:
		for b: Array in main.war.bridges:                # over each bridge with dry feet
			var a: float = b[3]
			var r := Vector2(b[0] - 108.0, b[1] - 122.0).length()
			await put(s.call(a, r + 13.0))
			var wet := [false]
			var low := [99.0]
			var watch := func() -> void:
				if here().distance_to(Vector2(b[0], b[1])) < 6.0:
					low[0] = minf(low[0], main.me.position.y - b[2])
			get_tree().physics_frame.connect(watch)
			var ok: bool = await go([s.call(a, r + 9.0), s.call(a, r), s.call(a, r - 9.0)], 14.0, false)
			get_tree().physics_frame.disconnect(watch)
			check("bridge at %d degrees" % a, ok and low[0] > -0.4, "lowest %.2f m from its deck, at %s" % [low[0], here()])
		for a: float in [75.0, 130.0, 200.0, 280.0, 330.0]:   # through the river itself, and out on the far bank
			var r := 0.0
			for q in range(40, 140):
				var t: Vector2 = s.call(a, q)
				if main.wet_at(t.x, t.y) - main.high_at(t.x, t.y) > 1.2 and q > 62 or (q < 62 and a > 270 and a < 350 and main.wet_at(t.x, t.y) > -1.0):
					r = q
					break
			if r == 0.0:
				continue
			await put(s.call(a, r + 14.0))
			check("through the river at %d degrees" % a, await go([s.call(a, r - 7.0)], 30.0), "ends %s, height %.1f" % [here(), main.me.position.y])
	if only.is_empty() or "swim" in only:
		var shut := []                                    # out of the water all round the island
		for k in 36:
			await put(s.call(k * 10.0, 27.0))
			if not await go([s.call(k * 10.0, 15.0)], 16.0) and here().distance_to(s.call(k * 10.0, 15.0)) > 2.5:
				shut.append([k * 10, here(), main.me.position.y])
		check("he comes out of the water all round the bell", shut.is_empty(), str(shut))
		for a: float in [40.0, 90.0, 140.0, 290.0]:          # he swims to the island
			await put(s.call(a, 40.0))
			var ok: bool = await go([s.call(a, 15.0)], 40.0)
			check("swims to the bell from %d degrees" % a, ok, "ends %s, height %.1f" % [here(), main.me.position.y])
			ok = await go([s.call(a, 42.0)], 40.0)
			check("and back to the shore", ok, "ends %s, height %.1f" % [here(), main.me.position.y])
	if only.is_empty() or "bell" in only:
		await put(s.call(18, 36.5))
		check("the broken walk, with a leap", await over(s), "ends %s, height %.1f" % [here(), main.me.position.y])
		check("into the bell by the wide crack", await go([s.call(18, 13.0), s.call(18, 5.0), Vector2(108, 122)], 15.0), "ends %s, height %.1f" % [here(), main.me.position.y])
		check("out by the narrow crack", await go([s.call(196, 6.0), s.call(196, 14.0)], 20.0), "ends %s" % here())
		await put(Vector2(108, 122))                          # the bronze holds him
		await go([s.call(100, 16.0)], 5.0, false)
		check("no way through the bronze", here().distance_to(Vector2(108, 122)) < 11.0, "stopped %.1f m from the middle" % here().distance_to(Vector2(108, 122)))
	if only.is_empty() or "places" in only:
		await put(Vector2(188, 54.5))
		check("up the stair of the hill", await go([Vector2(190, 53), Vector2(207.5, 42.2), Vector2(212, 36)], 25.0), "height %.1f" % main.me.position.y)
		await put(s.call(135, 70))
		check("the whole street", await go([s.call(125, 70), s.call(110, 70), s.call(95, 70), s.call(80, 70), s.call(65, 70), s.call(50, 70), s.call(34, 70)], 40.0), "ends %s" % here())
		await put(Vector2(202, 205))
		check("out of the clay pit by its ramp", await go([Vector2(190, 193), Vector2(174, 177)], 25.0), "height %.1f" % main.me.position.y)
		await put(Vector2(209, 129))
		var pit: float = main.me.position.y
		var out_: bool = await go([Vector2(215.2, 125.6), Vector2(215.4, 122.3), Vector2(222.5, 122)], 15.0)
		check("out of the casting pit by its steps", out_ and main.me.position.y > 6.5, "floor %.1f, ends %s at %.1f" % [pit, here(), main.me.position.y])
		for w: Vector2 in [Vector2(4, 30), Vector2(366, 180), Vector2(60, 246), Vector2(140, 4), Vector2(330, 4), Vector2(300, 246)]:
			await put(w)
			var d := Vector2(signf(w.x - main.wide / 2.0), 0) if w.x < 5.0 or w.x > main.wide - 5.0 else Vector2(0, signf(w.y - main.breadth / 2.0))
			await go([w + d * 20.0], 6.0)
			check("the edge of the map holds", here().x > -0.1 and here().y > -0.1 and here().x < main.wide + 0.1 and here().y < main.breadth + 0.1, str(here()))
	if only.is_empty() or "land" in only:
		var r := RandomNumberGenerator.new()                 # let down anywhere, can he always go somewhere?
		r.seed = 4
		var held := []
		for i in 60:
			var p := Vector2(r.randf_range(4, main.wide - 4), r.randf_range(4, 246))
			await put(p)
			var free := false
			for k in 4:
				if await go([p + Vector2.from_angle(k * PI / 2 + 0.4) * 7.0], 7.0):
					free = true
					break
			for h: Array in main.war.homes:                  # let down within a house: out by its door, as anyone would
				var at := Transform3D(Basis(Vector3.UP, h[4]), Vector3(h[1], h[2], h[3]))
				var size: Array = main.war.kinds[h[0]].size
				var mine: Vector3 = at.affine_inverse() * main.me.position
				if free or absf(mine.x) > size[0] / 2.0 or absf(mine.z) > size[1] / 2.0:
					continue
				var a: Vector3 = at * Vector3(0, 0, size[1] / 2.0 - 1.2)
				var b: Vector3 = at * Vector3(0, 0, size[1] / 2.0 + 2.2)
				await go([Vector2(a.x, a.z)], 9.0, true, 0.5)
				var door: Dictionary = main.houses.near_door()
				if not door.is_empty() and door.shut:
					main.yaw = atan2(door.at.x - main.me.position.x, door.at.z - main.me.position.z)   # he looks at it, whatever lies about
					main.pitch = -0.1
					main.dist = 3.0
					await get_tree().process_frame
					await get_tree().process_frame
					main._do("talk")
					await get_tree().create_timer(0.9).timeout
				free = await go([Vector2(b.x, b.z)], 5.0)
				print("CHECK note landed within ", h[0], ", out by the door: ", free)
			if not free or main.me.position.y < main.high_at(here().x, here().y) - 0.6:
				held.append([p, here(), snappedf(main.me.position.y, 0.1), snappedf(main.high_at(here().x, here().y), 0.1), main.wet_at(here().x, here().y)])
		check("60 random landings, none of them trapped", held.is_empty(), str(held))
	if only.is_empty():
		await rooms(1, 0)
	if only.is_empty() or "glass" in only:               # a blow breaks a pane; a door shuts again and holds
		var q: Array = main.war.homes[13]
		var at := Transform3D(Basis(Vector3.UP, q[4]), Vector3(q[1], q[2], q[3]))
		var d: float = main.war.kinds[q[0]].size[1] / 2.0
		var struck := 0
		var tried := 0
		for x: float in [-3.25, 3.25]:
			main.me.position = at * Vector3(x, 0.4, d + 1.5)
			for i in 30:
				await get_tree().physics_frame
			var v: Vector3 = at.basis * Vector3(0, 0, -1)
			main.face = atan2(v.x, v.z)
			var w: Dictionary = main.houses.window_ahead(2.4)
			if w.is_empty() or w.state == "open":
				continue
			tried += 1
			main.strike()
			await get_tree().create_timer(1.6).timeout
			struck += int(w.state == "open")
		check("a blow breaks the window", tried > 0 and struck == tried, "%d of %d" % [struck, tried])
		main.me.position = at * Vector3(0, 0.4, d + 1.3)
		for i in 30:
			await get_tree().physics_frame
		var door: Dictionary = main.houses.near_door()
		if door.shut:
			main._do("talk")
			await get_tree().create_timer(0.9).timeout
		main.me.position = at * Vector3(0, 0.4, d + 2.2)
		for i in 10:
			await get_tree().physics_frame
		main._do("talk")
		await get_tree().create_timer(0.9).timeout
		var shut: bool = door.shut
		var in_: Vector3 = at * Vector3(0, 0, d - 1.5)
		await go([Vector2(in_.x, in_.z)], 2.0, false)
		check("a door shut again holds him", shut and (at.affine_inverse() * main.me.position).z > d, "")
	if only.is_empty() or "loot" in only:
		await loot()
	if only.is_empty() or "drop" in only:
		await drop()
	if only.is_empty() or "forge" in only:
		await forge()
	if only.is_empty() or "stroke" in only:
		await stroke()
	if only.is_empty() or "cliff" in only:
		await cliff()
	if only.is_empty() or "court" in only:
		await court()
	if only.is_empty() or "fall" in only:
		await fall()
	if only.is_empty() or "ring" in only:
		await ring()
	if only.is_empty() or "win" in only:
		await win()
	if "probe" in only:                                  # what stands before the door of house 41
		var q: Array = main.war.homes[41]
		var at := Transform3D(Basis(Vector3.UP, q[4]), Vector3(q[1], q[2], q[3]))
		for y: float in [0.45, 0.9, 1.5, 2.1, 2.6]:
			var line := "y %.1f:" % y
			for i in 9:
				var x := -0.8 + 0.2 * i
				var r := PhysicsRayQueryParameters3D.create(at * Vector3(x, y, 6.0), at * Vector3(x, y, 1.0), 1 | 8)
				var hit: Dictionary = main.get_world_3d().direct_space_state.intersect_ray(r)
				line += " %.1f" % (at.affine_inverse() * hit.position).z if hit else " -"
			print("CHECK probe ", line)
	for k in only:                                       # house0 to house3: a quarter of them each
		if k.begins_with("house"):
			await rooms(4, int(k.trim_prefix("house")))
	Engine.time_scale = 1.0
	Engine.physics_ticks_per_second = 60


## Every house (or every second one): in by the door, up the stair, out through a window of the upper floor.
func rooms(step: int, first: int) -> void:
	var n := {"door": [0, 0], "in": [0, 0], "stair": [0, 0], "leap": [0, 0], "low leap": [0, 0]}
	var bad_ := []
	why = ""
	var tell := func(what: String, i: int, ok: bool) -> void:
		n[what][1] += 1
		n[what][0] += int(ok)
		if not ok:
			var hit: KinematicCollision3D = main.me.get_last_slide_collision()
			var mine: Vector3 = Transform3D(Basis(Vector3.UP, main.war.homes[i][4]), Vector3(main.war.homes[i][1], main.war.homes[i][2], main.war.homes[i][3])).affine_inverse() * main.me.position
			bad_.append("%s %d %s, in the house's own measure %s, held by %s %s %s" % [what, i, main.war.homes[i][0], mine.snappedf(0.1), hit.get_normal().snappedf(0.1) if hit else "nothing", (hit.get_position() - main.me.position).snappedf(0.1) if hit else "", why])
	for i in range(first, main.war.homes.size(), step):
		var q: Array = main.war.homes[i]
		var k: Dictionary = main.war.kinds[q[0]]
		var at := Transform3D(Basis(Vector3.UP, q[4]), Vector3(q[1], q[2], q[3]))
		var w := float(k.size[0])
		var d := float(k.size[1])
		var to := func(x: float, z: float) -> Vector2:
			var p: Vector3 = at * Vector3(x, 0, z)
			return Vector2(p.x, p.z)
		main.me.position = at * Vector3(0, 0.6, d / 2.0 + 1.3)
		main.me.velocity = Vector3.ZERO
		for j in 25:
			await get_tree().physics_frame
		var door: Dictionary = main.houses.near_door()
		if door.is_empty():
			tell.call("door", i, false)
			continue
		if door.shut:                                # shut, it must hold him; then it opens
			await go([to.call(0.0, d / 2.0 - 1.2)], 1.5, false)
			var held: bool = (at.affine_inverse() * main.me.position).z > d / 2.0
			main.houses.work(door)
			await get_tree().create_timer(0.8).timeout
			tell.call("door", i, held and not door.shut)
		tell.call("in", i, await go([to.call(0.0, d / 2.0 + 0.6), to.call(0.0, d / 2.0 - 1.3)], 8.0))
		if k.stair:
			var s: Array = k.stair
			var up: bool = await climb([to.call(s[0] + 1.9, d / 2.0 - 0.75), to.call(s[0], d / 2.0 - 0.75), to.call(s[0], s[2] - 1.0)])
			up = up and main.me.position.y - q[2] > 3.4
			tell.call("stair", i, up)
			if up:
				tell.call("leap", i, await out_by(at, k, func(v: Dictionary) -> bool: return v.at[1] > 3.0 and v.at[2] < -d * 0.17 - 0.5))
		else:
			tell.call("low leap", i, await out_by(at, k, func(v: Dictionary) -> bool: return v.at[1] < 3.0 and v.at[2] > d * 0.3 and v.along == "x" and v.at[0] > 0.0))
	for t: String in n:
		check("houses, %s" % t, n[t][0] == n[t][1] and n[t][1] > 0, "%d of %d" % n[t])
	print("CHECK note ", bad_)


## Walks exactly through these places; he may hop over what lies about, but not leap out by a window.
func climb(points: Array) -> bool:
	main.houses.may_leap = false
	var ok := await go(points, 14.0, true, 0.3)
	main.houses.may_leap = true
	return ok


func out_by(at: Transform3D, k: Dictionary, which: Callable) -> bool:
	for v: Dictionary in k.windows:
		if not which.call(v):
			continue
		var c := Vector3(v.at[0], v.at[1], v.at[2])
		var n := Vector3(0, 0, signf(c.z)) if v.along == "x" else Vector3(signf(c.x), 0, 0)
		var inn: Vector3 = at * (c - n * 1.0)
		await go([Vector2(inn.x, inn.z)], 6.0, true, 0.3)
		var far: Vector3 = at.basis * n
		main.face = atan2(far.x, far.z)
		main.steer = Vector3.ZERO
		var mine: Dictionary = main.houses.window_ahead()
		if mine.is_empty():
			why = "no window ahead"
			return false
		if not main.houses.leap():
			why = "no room beyond"                   # the next house stands there: another window
			continue
		why = mine.state
		for j in 200:
			await get_tree().physics_frame
			if j > 50 and main.me.is_on_floor():
				break
		var p: Vector3 = at.affine_inverse() * main.me.position
		return mine.state == "open" and (absf(p.x) > float(k.size[0]) / 2.0 or absf(p.z) > float(k.size[1]) / 2.0) and p.y < 1.5
	return false


func over(s: Callable) -> bool:
	main.fast = true
	var to: Vector2 = s.call(18, 15.5)
	var left := 12.0
	while here().distance_to(to) > 1.0 and left > 0.0:
		var d := to - here()
		main.steer = Vector3(d.x, 0, d.y)
		main.hop = absf(here().distance_to(Vector2(108, 122)) - 28.3) < 0.35
		await get_tree().physics_frame
		left -= get_physics_process_delta_time()
	main.steer = Vector3.ZERO
	main.hop = false
	return left > 0.0


## The map as the server needs it (docs/WAR_MAP.md says how to read it), measured from the very shapes he walks on.
func cells(out: String) -> void:
	var w: Dictionary = main.war
	var space: PhysicsDirectSpaceState3D = main.get_world_3d().direct_space_state
	var top := []
	var wet := []
	var solid := []
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = BoxShape3D.new()
	q.shape.size = Vector3(0.7, 1.2, 0.7)
	q.collision_mask = 1
	for d: Dictionary in main.houses.doors:              # doors and panes are told apart from walls
		for l: Dictionary in d.leaves:
			l.body.collision_layer = 0
	for p: Dictionary in main.houses.windows:
		if p.body:
			p.body.collision_layer = 0
	await get_tree().physics_frame
	await get_tree().physics_frame
	var skip: Array[RID] = [main.ground.get_rid()]
	q.exclude = skip
	for z in main.breadth:
		var row := ""
		for x in main.wide:
			var at := Vector3(x + 0.5, 0, z + 0.5)
			var land: float = main.high_at(at.x, at.z)
			var y := land
			# the floor one comes to walking: the highest surface within a man's reach over the land, with room over it
			for lift: float in [1.9, 1.3, 0.7, 0.3]:
				var r := PhysicsRayQueryParameters3D.create(Vector3(at.x, land + lift, at.z), Vector3(at.x, land - 0.1, at.z), 1, skip)
				var hit := space.intersect_ray(r)
				if hit and hit.normal.y > 0.7 and hit.position.y > land:
					q.transform.origin = hit.position + Vector3(0, 1.05, 0)
					if space.intersect_shape(q, 1).is_empty():
						y = hit.position.y
						break
			var level: float = w.wet[z * (main.wide + 1) + x]
			if level > land:                             # over water one walks on what spans it: a bridge, a boardwalk
				var r := PhysicsRayQueryParameters3D.create(Vector3(at.x, level + 4.0, at.z), Vector3(at.x, level + 0.05, at.z), 1, skip)
				var hit := space.intersect_ray(r)
				if hit and hit.normal.y > 0.7:
					q.transform.origin = hit.position + Vector3(0, 1.05, 0)
					if space.intersect_shape(q, 1).is_empty():
						y = hit.position.y
			q.transform.origin = Vector3(at.x, y + 1.05, at.z)
			row += "0" if space.intersect_shape(q, 1).is_empty() else "1"
			top.append(roundi(y * 100.0))
			var l: float = w.wet[z * (main.wide + 1) + x]
			wet.append(roundi(l * 100.0) if l > land else null)
		solid.append(row)
	var houses_ := []
	var doors := []
	var windows := []
	for i in w.homes.size():
		var h: Array = w.homes[i]
		var k: Dictionary = w.kinds[h[0]]
		var at := Transform3D(Basis(Vector3.UP, h[4]), Vector3(h[1], h[2], h[3]))
		var one := {"id": i, "kind": h[0], "x": h[1], "y": h[3], "floor": snappedf(h[2] + 0.24, 0.01), "turn": h[4], "wide": k.size[0], "deep": k.size[1], "floors": k.size[2], "stair": null}
		if k.stair:
			var a: Vector3 = at * Vector3(k.stair[0], 0.24, k.stair[1])
			var b: Vector3 = at * Vector3(k.stair[0], 3.74, k.stair[2])
			one.stair = {"from": spot3(a), "to": spot3(b), "wide": 1.3}
		houses_.append(one)
		for d: Dictionary in k.doors:
			var p: Vector3 = at * Vector3(d.at[0], d.at[1], d.at[2])
			doors.append({"id": doors.size(), "house": i, "at": spot3(p), "wide": d.wide, "tall": d.tall, "out": turn_of(at.basis * Vector3(0, 0, d.out)), "shut": main.houses.doors[doors.size()].shut})
		for v: Dictionary in k.windows:
			var p: Vector3 = at * Vector3(v.at[0], v.at[1], v.at[2])
			windows.append({"id": windows.size(), "house": i, "at": spot3(p), "wide": v.wide, "tall": v.tall, "facing": turn_of(at.basis * (Vector3.BACK if v.along == "x" else Vector3.RIGHT)), "state": v.state})
	var ropes := []
	for r: Dictionary in w.climb:
		ropes.append({"foot": spot3(Vector3(r.foot[0], r.foot[1], r.foot[2])), "top": spot3(Vector3(r.top[0], r.top[1], r.top[2]))})
	var up := []
	for u: Array in w.upgrades:
		up.append({"at": spot3(Vector3(u[0], u[1], u[2]))})
	var loot := []                                       # on the floors of the houses, and by the landmarks
	var r := RandomNumberGenerator.new()
	r.seed = 12
	var region := func(x: float, z: float) -> Array:
		var best := ["", 1e9]
		for n: Array in w.names:
			var far := Vector2(x - n[1], z - n[2]).length()
			if far < best[1]:
				best = [n[0], far]
		return best
	var tier := {"The Fallen Bell": 3, "Founders' Yard": 2, "Clay Cuts": 2, "Headspring": 2, "Hollowring Town": 2, "The Ropewalk": 1, "Dyers' Lines": 1, "The Reeds": 1, "Stillwood": 1, "The Chiming Court": 3, "Tuners' Row": 2, "The Goldwood": 1}
	var add := func(p: Vector3) -> void:
		q.transform.origin = p + Vector3(0, 1.1, 0)
		if space.intersect_shape(q, 1).is_empty():
			loot.append({"at": spot3(p), "region": region.call(p.x, p.z)[0], "strength": tier[region.call(p.x, p.z)[0]]})
	for i in w.homes.size():
		var h: Array = w.homes[i]
		var k: Dictionary = w.kinds[h[0]]
		var at := Transform3D(Basis(Vector3.UP, h[4]), Vector3(h[1], h[2], h[3]))
		for lv in int(k.size[2]):
			for j in 7:
				var p: Vector3 = at * Vector3(r.randf_range(-0.28, 0.42) * k.size[0], 0.27 + lv * 3.5, r.randf_range(-0.42, 0.42) * k.size[1])
				var ray := PhysicsRayQueryParameters3D.create(p + Vector3(0, 0.6, 0), p - Vector3(0, 0.3, 0), 1, skip)
				if space.intersect_ray(ray):                 # not over a hole in the floor
					add.call(p)
	for n: Array in w.names:
		for j in 16:
			var far := r.randf_range(1.0, 7.0 if n[0] == "The Fallen Bell" else 20.0)
			var b := r.randf() * TAU
			var x: float = n[1] + cos(b) * far
			var z: float = n[2] + sin(b) * far
			if main.wet_at(x, z) < main.high_at(x, z) and not main.houses.inside(x, z):
				add.call(Vector3(x, main.floor_at(x, z) + 0.02, z))
	for p: Vector3 in main.court.nooks():                # on its steps and up on its gallery
		add.call(p)
	var all := {"version": 1, "id": "bellfall", "name": "Bellfall", "width": main.wide, "height": main.breadth, "top_cm": top, "water_cm": wet, "solid": solid, "houses": houses_, "doors": doors, "windows": windows, "ropes": ropes, "upgrades": up, "loot": loot, "regions": w.names.map(func(n: Array) -> Dictionary: return {"name": n[0], "x": n[1], "y": n[2], "strength": tier[n[0]]})}
	var f := FileAccess.open("res://assets/war/server.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(all))
	f.close()
	var full := 0
	for row: String in solid:
		full += row.count("1")
	check("the server's file", solid.size() == main.breadth and top.size() == main.wide * main.breadth, "%d solid cells, %d doors, %d windows, %d ropes, %d upgrade places, %d loot points" % [full, doors.size(), windows.size(), ropes.size(), up.size(), loot.size()])
	var bridges_ := 0
	for b: Array in w.bridges:
		bridges_ += int(solid[int(b[1])][int(b[0])] == "0" and top[int(b[1]) * main.wide + int(b[0])] / 100.0 > main.wet_at(b[0], b[1]) + 0.5)
	check("its bridges are dry and open", bridges_ == 5, "%d of 5" % bridges_)
	check("the bell's floor is open and its wall is not", solid[122][108] == "0", "")


func spot3(p: Vector3) -> Array:
	return [snappedf(p.x, 0.01), snappedf(p.z, 0.01), snappedf(p.y, 0.01)]


func turn_of(v: Vector3) -> float:
	return snappedf(atan2(v.x, v.z), 0.001)


func snap(file: String) -> void:
	for i in 6:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(file)
	print("SHOT ", file)


## name, where he stands, whom he faces, pitch, how far behind
func places() -> Array:
	var s := func(a: float, r: float) -> Vector2: return main.spot(a, r)
	return [["bell", s.call(18, 40), Vector2(108, 122), 0.12, 6.0], ["inside", s.call(18, 3.5), s.call(150, 5), 0.25, 3.4], ["river", s.call(229, 89.5), s.call(250, 80), -0.16, 6.5],
		["height", Vector2(207, 52), Vector2(116, 116), -0.16, 6.0], ["reeds", s.call(214, 50), s.call(232, 46), -0.1, 5.0], ["falls", s.call(58, 104), s.call(50, 118), 0.02, 6.0], ["street", s.call(118, 70), s.call(100, 69), -0.08, 6.0], ["wood", Vector2(36, 48), Vector2(20, 24), 0.0, 5.0], ["clay", Vector2(176, 181), Vector2(202, 205), -0.2, 6.5], ["court", Vector2(278, 126), Vector2(312, 126), -0.1, 6.0], ["row", Vector2(276, 206), Vector2(330, 206), -0.06, 6.0], ["goldwood", Vector2(302, 66), Vector2(306, 40), 0.0, 5.0]]


func shots(out: String, a: PackedStringArray) -> void:
	main.ui.visible = "--hud" in a
	for p: Array in places():
		var d: Vector2 = p[2] - p[1]
		main.set_down(p[1].x, p[1].y, atan2(d.x, d.y))
		main.pitch = p[3]
		main.want = p[4]
		main.dist = p[4]
		main._lawn(true)
		await get_tree().create_timer(0.8).timeout
		await snap("%s/war_%s.png" % [out, p[0]])
	main.set_process(false)                              # and the whole land, as a bird sees it
	main.env.fog_density = 0.0003
	main.sun.directional_shadow_max_distance = 600.0
	main.cam.fov = 40.0
	main.cam.look_at_from_position(Vector3(185, 290, 455), Vector3(185, 0, 133))
	await get_tree().create_timer(0.5).timeout
	await snap("%s/war_over.png" % out)
	main.set_process(true)
	main.sun.directional_shadow_max_distance = 130.0
	main.ui.visible = true


## The houses: a street, a door shut and open, a room, the stair, the upper floor, a leap through the glass.
func pictures(out: String) -> void:
	main.ui.visible = false
	var t := func(i: int) -> Transform3D:
		var q: Array = main.war.homes[i]
		return Transform3D(Basis(Vector3.UP, q[4]), Vector3(q[1], q[2], q[3]))
	var stand := func(at: Transform3D, p: Vector3, to: Vector3, pitch: float, far: float) -> void:
		var a: Vector3 = at * p
		var d: Vector3 = at * to - a
		main.me.position = a + Vector3(0, 0.05, 0)
		main.me.velocity = Vector3.ZERO
		main.me.reset_physics_interpolation()
		main.yaw = atan2(d.x, d.z)
		main.face = main.yaw
		main.pitch = pitch
		main.want = far
		main.dist = far
		main._lawn(true)
		await get_tree().create_timer(0.8).timeout
	var s := func(a: float, r_: float) -> Vector2: return main.spot(a, r_)
	for p: Array in [["town", s.call(97, 70.4), s.call(112, 70), -0.04, 5.0], ["yard", Vector2(190, 131), Vector2(212, 114), -0.05, 6.5], ["ropewalk", Vector2(54, 92), Vector2(46, 108), -0.05, 6.0], ["cloth", Vector2(84, 207.3), Vector2(100, 206), -0.06, 5.5], ["gate", Vector2(198, 47.5), Vector2(206, 33), 0.05, 6.0]]:
		var d: Vector2 = p[2] - p[1]
		main.set_down(p[1].x, p[1].y, atan2(d.x, d.y))
		main.pitch = p[3]
		main.want = p[4]
		main.dist = p[4]
		main._lawn(true)
		await get_tree().create_timer(0.8).timeout
		await snap("%s/house_%s.png" % [out, p[0]])
	var at: Transform3D = t.call(13)
	var k: Dictionary = main.war.kinds[main.war.homes[13][0]]
	var d: float = k.size[1] / 2.0
	await stand.call(at, Vector3(0.3, 0, d + 2.2), Vector3(0, 0, 0), -0.02, 5.0)
	var door: Dictionary = main.houses.near_door()
	if not door.shut:
		main.houses.work(door)
		await get_tree().create_timer(0.8).timeout
	await snap(out + "/house_door_shut.png")
	main._do("talk")
	await get_tree().create_timer(0.8).timeout
	await snap(out + "/house_door_open.png")
	await stand.call(at, Vector3(0.6, 0.3, d - 1.0), Vector3(2.0, 0, -1.0), -0.12, 3.2)
	await snap(out + "/house_room.png")
	await stand.call(at, Vector3(-3.0, 0.3, d - 1.0), Vector3(-4.3, 0, -1.0), 0.1, 3.0)
	await snap(out + "/house_stair.png")
	await stand.call(at, Vector3(-1.5, 3.8, 1.2), Vector3(3.5, 3.0, 2.0), -0.15, 3.4)
	await snap(out + "/house_upper.png")
	await stand.call(at, Vector3(3.25, 0.3, d - 1.0), Vector3(3.25, 0, d + 3.0), -0.05, 3.0)
	var ok: bool = main.houses.leap()
	check("leaps for the picture", ok)
	while main.houses.leaping >= 0.0 and main.houses.leaping < 0.62:
		await get_tree().physics_frame
	Engine.time_scale = 0.02
	main.set_process(false)
	main.cam.fov = 48.0
	main.cam.look_at_from_position(at * Vector3(-0.9, 1.7, d + 5.6), at * Vector3(2.9, 1.5, d + 0.4))
	await snap(out + "/house_leap.png")
	Engine.time_scale = 1.0
	main.set_process(true)
	main.ui.visible = true
	await get_tree().create_timer(1.5).timeout
	var near: Transform3D = t.call(16)
	await stand.call(near, Vector3(0.3, 0, 5.8), Vector3(0, 0, 0), -0.04, 4.4)
	await snap(out + "/house_hud.png")


## What lies about: does all of it lie on a floor, can it be taken, and not through a wall?
func loot() -> void:
	var l: WarLoot = main.loot
	while not l.done:
		await get_tree().physics_frame
	var space: PhysicsDirectSpaceState3D = main.get_world_3d().direct_space_state
	var loose := []
	var kinds := {}
	for t: Dictionary in l.lying.values():
		var ray := PhysicsRayQueryParameters3D.create(t.at + Vector3(0, 0.3, 0), t.at - Vector3(0, 0.15, 0), 1)
		if space.intersect_ray(ray).is_empty():
			loose.append(t.at)
		kinds[Net.game.catalog.items[t.item].slot] = kinds.get(Net.game.catalog.items[t.item].slot, 0) + 1
	check("everything lies on a floor", l.lying.size() > 400 and loose.is_empty(), "%d things %s %s" % [l.lying.size(), kinds, loose])
	for b: Dictionary in l.boxes.values():
		if b.at.y < main.high_at(b.at.x, b.at.z) - 0.05:
			loose.append(b.at)
	check("the coffers stand on the land", l.boxes.size() == 2 and loose.is_empty(), str(loose))
	check("he begins with a bamboo pole and nothing else", Net.own.gear == {"weapon": "pole_1"} and Net.own.bag.all(func(b: Dictionary) -> bool: return int(b.get("n", 0)) == 0), "")
	# one of every kind, taken as a player takes it: walk there, look down at it, press the key
	var took := 0
	var all := 0
	var why_ := []
	var seen := {}
	for t: Dictionary in l.lying.values().duplicate():
		var slot: String = Net.game.catalog.items[t.item].slot
		if seen.has(slot) and seen[slot] > 3:
			continue
		seen[slot] = seen.get(slot, 0) + 1
		all += 1
		var spot := Vector3.INF
		for k in 8:                                  # somewhere by it where he can stand
			var p: Vector3 = t.at + Vector3(sin(k * PI / 4), 0, cos(k * PI / 4)) * 0.9
			var q := PhysicsShapeQueryParameters3D.new()
			q.shape = CapsuleShape3D.new()
			q.shape.radius = 0.4
			q.shape.height = 2.0
			q.collision_mask = 1
			q.transform.origin = p + Vector3(0, 1.35, 0)
			var floor_ := PhysicsRayQueryParameters3D.create(p + Vector3(0, 0.5, 0), p - Vector3(0, 0.6, 0), 1 | 8)   # not over a hole in the floor
			if space.intersect_shape(q, 1).is_empty() and not space.intersect_ray(floor_).is_empty():
				spot = p
				break
		if spot == Vector3.INF:
			why_.append("no room by %s at %s" % [t.item, t.at])
			continue
		main.me.position = spot + Vector3(0, 0.3, 0)
		main.me.velocity = Vector3.ZERO
		main.me.reset_physics_interpolation()
		for i in 15:
			await get_tree().physics_frame
		var d: Vector3 = t.at - main.me.position
		main.yaw = atan2(d.x, d.z)
		main.pitch = -0.7
		await get_tree().process_frame
		await get_tree().process_frame
		l.look_about()
		if l.picked != t.id:                         # another thing beside it may be the one he looks at: then from the list
			if l.take(t.id):
				took += 1
			else:
				why_.append("not within reach: %s at %s from %s" % [t.item, t.at, main.me.position])
			continue
		main._do("talk")
		if l.lying.has(t.id):
			why_.append("the key did something else: %s at %s" % [t.item, t.at])
		else:
			took += 1
	check("things of every kind are taken", took == all, "%d of %d %s" % [took, all, why_])
	check("he wears what he took", Net.own.gear.size() == 4, str(Net.own.gear))
	# a better helmet goes on, the worse one is left in its place
	var h: Array = main.war.homes[13]
	var at := Transform3D(Basis(Vector3.UP, h[4]), Vector3(h[1], h[2], h[3]))
	var deep: float = main.war.kinds[h[0]].size[1] / 2.0
	for id: int in l.lying.keys():                   # this house is swept first
		if l.lying[id].at.distance_to(at.origin) < 12.0:
			l.gone(id)
	Net.own.gear = {"weapon": "pole_1", "helmet": "helmet_iron"}
	main.me.position = at * Vector3(1.0, 0.4, deep - 1.6)
	main.me.velocity = Vector3.ZERO
	for i in 20:
		await get_tree().physics_frame
	var best := l.lay("helmet_monkey_2", 1, at * Vector3(2.0, 0.4, deep - 1.6))
	var wall := l.lay("armor_monkey_2", 1, at * Vector3(1.0, 0.4, deep + 0.6))
	l.look_about()
	check("nothing is reached through a wall", l.near.size() == 1 and not l.take(wall), "%d in reach" % l.near.size())
	check("the better helmet goes on, the old one into the bag", l.take(best) and Net.own.gear.helmet == "helmet_monkey_2" and Net.session.amount("helmet_iron") > 0 and l.near.is_empty(), "")
	var poor := l.lay("helmet_monkey_1", 1, at * Vector3(2.0, 0.4, deep - 1.6))
	l.look_about()
	var had := Net.session.amount("helmet_monkey_1")
	check("a poorer one goes into the bag, he keeps his own", l.take(poor) and Net.own.gear.helmet == "helmet_monkey_2" and Net.session.amount("helmet_monkey_1") == had + 1 and not l.lying.has(poor), "")
	var power := []
	for k in 3:                                      # each level is plainly stronger than the one before
		Net.own.gear = {}
		for q: String in WarLoot.WORN:
			Net.own.gear[q] = WarLoot.GEAR[q][k]
		Net.refit()
		power.append([int(Net.session.stats.attack), int(Net.session.stats.defense), int(Net.session.stats.max_hp)])
	check("every level gives more attack, defense and life", range(2).all(func(k: int) -> bool: return range(3).all(func(j: int) -> bool: return power[k + 1][j] > power[k][j] * 1.15)), "attack, defense, life: %s" % str(power))
	check("the bag shows what he wears, and its level", l._worn[1].what == "helmet_monkey_2" and l._worn[1].caption == "Lv.3", "")
	Net.own.gear = {"weapon": "pole_1", "helmet": "helmet_monkey_2"}
	Net.bag_changed()
	var dr: Vector3 = at * Vector3(0, 0, deep)           # a thing beside the door: the key does what he looks at
	main.me.position = at * Vector3(0, 0.4, deep - 1.6)
	main.me.velocity = Vector3.ZERO
	var by := l.lay("star_iron", 2, at * Vector3(0.7, 0.4, deep - 1.3))
	var door: Dictionary = main.houses.near_door()
	for down: bool in [false, true]:
		var to: Vector3 = (l.lying[by].at if down else dr) - main.me.position
		main.yaw = atan2(to.x, to.z)
		main.pitch = -0.9 if down else -0.1
		main.want = 3.0
		for i in 30:
			await get_tree().physics_frame
		await get_tree().process_frame
		l.look_about()
		check("looking at the %s, the key is for it" % ("thing" if down else "door"), not door.is_empty() and l.first(door) == down, "")
	# a beaten fighter's coffer: opened by the key, gone through by the wheel, emptied
	l.gone(by)
	main._do("talk")
	for i in Net.own.bag.size():
		Net.own.bag[i] = {"n": 0}
	Net.own.gear = {"weapon": "pole_1", "helmet": "helmet_monkey_1"}
	main.me.position = at * Vector3(0, 0.4, deep + 3.5)
	main.me.velocity = Vector3.ZERO
	var id := l.fell("Tester", [{"item": "sword_3", "n": 1}, {"item": "helmet_iron", "n": 1}, {"item": "potion_hp", "n": 4}], at * Vector3(0, 0.4, deep + 5.0))
	var there: Vector3 = l.boxes[id].at - main.me.position
	main.yaw = atan2(there.x, there.z)
	main.pitch = -0.5
	for i in 30:
		await get_tree().physics_frame
	await get_tree().process_frame
	l.look_about()
	check("a shut coffer shows nothing of what is in it", l.box == id and not l.near.any(func(t: Dictionary) -> bool: return t.has("box")), l.says())
	main._do("talk")
	check("the key opens it, the best thing first", l.boxes[id].open and l.picked and l._find(l.picked).item == "sword_3", l.says())
	l.wheel(1)
	var second: String = l._find(l.picked).item
	l.wheel(-1)
	check("the wheel goes through it", second == "potion_hp" and l._find(l.picked).item == "sword_3", second)
	main._do("talk")
	check("his old weapon goes into the bag", Net.own.gear.weapon == "sword_3" and Net.session.amount("pole_1") == 1, str(Net.own.gear))
	for i in 6:
		if l.box == id and l._find(l.picked).item == "helmet_iron":
			break
		main._do("talk")
		if l._find(l.picked).get("item", "") in ["pole_1", "sword_3"]:
			l.wheel(1)
	check("the potions go into the bag", Net.session.amount("potion_hp") == 4, "")
	for t: Dictionary in l.boxes[id].things.duplicate():
		l.boxes[id].things.erase(t)
	l.look_about()
	check("an empty coffer asks for nothing", l.box == 0, "")
	main.me.position = at * Vector3(1.0, 0.4, deep - 1.6)
	main.me.velocity = Vector3.ZERO
	for i in 20:
		await get_tree().physics_frame
	for i in Net.own.bag.size():
		Net.own.bag[i] = {"item": "ring_bone", "n": 1}
	var more := l.lay("potion_hp", 2, at * Vector3(1.5, 0.4, deep - 1.4))
	l.look_about()
	check("with a full bag it stays where it is", not l.take(more) and l.lying.has(more), "")


func things(out: String) -> void:
	var l: WarLoot = main.loot
	while not l.done:
		await get_tree().process_frame
	main.hud.visible = true
	var look := func(p: Vector3, yaw_: float, pitch_: float, far: float) -> void:
		main.me.position = p + Vector3(0, 0.05, 0)
		main.me.velocity = Vector3.ZERO
		main.me.reset_physics_interpolation()
		main.yaw = yaw_
		main.face = yaw_
		main.pitch = pitch_
		main.want = far
		main.dist = far
		main._lawn(true)
		await get_tree().create_timer(0.8).timeout
	# rooms as they come: the fullest floors
	var rooms_ := []
	for i in main.war.homes.size():
		var h: Array = main.war.homes[i]
		var n := 0
		var mid := Vector3.ZERO
		for t: Dictionary in l.lying.values():
			if Vector2(t.at.x - h[1], t.at.z - h[3]).length() < 4.5 and t.at.y - h[2] > 3.0:
				n += 1
				mid += t.at
		if n:
			rooms_.append([n, mid / n, i])
	rooms_.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	for j in 2:
		var h: Array = main.war.homes[rooms_[j][2]]
		var at := Transform3D(Basis(Vector3.UP, h[4]), Vector3(h[1], h[2], h[3]))
		var from: Vector3 = at * Vector3(-1.5, 3.75, 1.2)
		var to: Vector3 = rooms_[j][1]
		await look.call(from, atan2(to.x - from.x, to.z - from.z), -0.42, 3.2)
		await snap("%s/loot_room%d.png" % [out, j + 1])
	# one of everything, in the yard of the bell founders
	var c := Vector2(206, 121)
	var f := Vector3(c.x, main.high_at(c.x, c.y), c.y)
	var row := [["helmet_iron", 1, ""], ["helmet_monkey_1", 1, ""], ["helmet_monkey_2", 1, ""], ["armor_padded", 1, ""], ["armor_monkey_1", 1, ""], ["armor_monkey_2", 1, ""], ["boots_hide", 1, ""], ["boots_monkey_1", 1, ""], ["boots_monkey_2", 1, ""],
		["sword_2", 1, ""], ["pole_3", 1, "bow"], ["pole_2", 1, "pole"], ["potion_hp", 3, ""], ["potion_mp", 2, ""], ["gourd_tiger", 1, ""], ["star_iron", 4, ""]]
	for i in row.size():
		var q: Array = row[i]
		l.lay(q[0], q[1], f + Vector3(-0.6 + 0.62 * (i % 6), 0.1, -0.9 - 0.85 * (i / 6)), q[2], 0.35)
	await look.call(f + Vector3(-0.7, 0, 0.0), PI - 0.45, -0.5, 3.4)
	await snap(out + "/loot_all.png")
	main.ui.visible = false
	main.set_process(false)
	main.cam.fov = 40.0
	main.cam.look_at_from_position(f + Vector3(0.95, 1.9, 1.0), f + Vector3(0.95, 0, -1.55))
	main.me.position = f + Vector3(-1.5, 0, -1.6)
	main.me.reset_physics_interpolation()
	await get_tree().create_timer(0.4).timeout
	await snap(out + "/loot_near.png")
	main.set_process(true)
	main.ui.visible = true


## The coffer in the street: shut, then open.
func coffers(out: String) -> void:
	var l: WarLoot = main.loot
	while not l.done:
		await get_tree().process_frame
	for id: int in l.boxes:
		var b: Dictionary = l.boxes[id]
		for k in 2:
			if k:
				l.open(id)
			var turn: float = b.node.rotation.y + 0.5
			main.me.position = b.at + Vector3(sin(turn), 0, cos(turn)) * 1.5 + Vector3(0, 0.1, 0)
			main.me.velocity = Vector3.ZERO
			main.me.reset_physics_interpolation()
			main.yaw = turn + PI - 0.25
			main.face = turn + PI
			main.pitch = -0.38
			main.want = 2.9
			main.dist = 2.9
			main._lawn(true)
			await get_tree().create_timer(1.0).timeout
			await snap("%s/coffer_%d_%s.png" % [out, l.boxes.keys().find(id) + 1, "open" if k else "shut"])
		main.ui.visible = false
		main.set_process(false)
		main.cam.fov = 42.0
		main.cam.look_at_from_position(b.node.to_global(Vector3(-0.9, 1.25, 2.0)), b.node.to_global(Vector3(0.12, 0.34, 0)))
		main.me.position = b.node.to_global(Vector3(-2.2, 0.1, 1.6))
		main.me.reset_physics_interpolation()
		await get_tree().create_timer(0.4).timeout
		await snap("%s/coffer_%d_near.png" % [out, l.boxes.keys().find(id) + 1])
		main.set_process(true)
		main.ui.visible = true


## A supply drop from the mark on the map to the last thing in it.
func drop() -> void:
	var l: WarLoot = main.loot
	var d: WarDrop = main.drops
	while not l.done:
		await get_tree().physics_frame
	var wrong := []
	for i in 40:
		var p := d.place()
		if not d.open_ground(p.x, p.z):
			wrong.append(p)
	check("40 places for drops, all open and dry", wrong.is_empty(), str(wrong))
	d.clock = WarDrop.TIMES[0] - WarDrop.BEFORE - 0.5
	for i in 200:
		await get_tree().physics_frame
	check("it is announced 20 seconds before", d.drops.size() == 1 and d.drops[0].state == "shown", "%s in %s" % [d.drops[0].at.snappedf(0.1), d.region(d.drops[0].at)] if d.drops else "")
	var one: Dictionary = d.drops[0]
	one.left = 0.1
	await get_tree().create_timer(0.3).timeout
	check("it hangs high over the place", one.state == "falling" and one.node.position.y > one.at.y + 60.0, "")
	main.me.position = one.at + Vector3(0.2, 0.1, 0.1)    # he waits right under it
	main.me.velocity = Vector3.ZERO
	one.node.position.y = one.at.y + 3.0
	for i in 2000:
		await get_tree().physics_frame
		if one.state == "landed":
			break
	for i in 60:
		await get_tree().physics_frame
	var away := Vector2(main.me.position.x - one.at.x, main.me.position.z - one.at.z).length()
	check("it lands and he is not under it", one.state == "landed" and away > 1.0 and absf(one.node.position.y - one.at.y) < 0.01, "%.1f m from it" % away)
	var to: Vector3 = one.at - main.me.position
	main.yaw = atan2(to.x, to.z)
	main.pitch = -0.4
	for i in 20:
		await get_tree().physics_frame
	await get_tree().process_frame
	l.look_about()
	check("he can open it", l.box == one.box, l.says())
	main._do("talk")
	await get_tree().create_timer(2.0).timeout
	check("after two seconds it is still shut", l.working == one.box and not l.boxes[one.box].open, "%.1f s" % l.worked)
	main.strike()
	await get_tree().create_timer(0.3).timeout
	check("a blow breaks it off", l.working == 0 and not l.boxes[one.box].open, "")
	await get_tree().create_timer(2.5).timeout
	l.look_about()
	main._do("talk")
	await get_tree().create_timer(4.3).timeout
	l.look_about()
	check("four seconds open it", l.boxes[one.box].open and one.opened and l.picked > 0, l.says())
	for i in 3:
		main._do("talk")
		await get_tree().process_frame
	check("what was in it is his", Net.own.gear.weapon in ["pole_2", "pole_3", "sword_2", "sword_3"] and Net.session.amount("star_iron") >= 8 or Net.session.amount("gourd_fury") == 2, str(Net.own.gear))


func drop_pictures(out: String) -> void:
	var l: WarLoot = main.loot
	var d: WarDrop = main.drops
	while not l.done:
		await get_tree().process_frame
	var at := Vector3(196.0, 0, 131.0)
	for i in 300:                                        # open ground nearest the yard of the founders
		var p := Vector2(196.0, 131.0) + Vector2.from_angle(i * 2.4) * sqrt(i) * 0.9
		if d.open_ground(p.x, p.y):
			at = Vector3(p.x, main.high_at(p.x, p.y), p.y)
			break
	var look := func(from: Vector2, to: Vector3, pitch_: float, far: float) -> void:
		main.me.position = Vector3(from.x, main.high_at(from.x, from.y) + 0.1, from.y)
		main.me.velocity = Vector3.ZERO
		main.me.reset_physics_interpolation()
		main.yaw = atan2(to.x - from.x, to.z - from.y)
		main.face = main.yaw
		main.pitch = pitch_
		main.want = far
		main.dist = far
		main._lawn(true)
		await get_tree().create_timer(0.7).timeout
	var one := d.fall(at, d.contents(), 1.6)
	var s := Vector2(at.x - 16.0, at.z + 9.0)
	await look.call(s, at, 0.1, 5.0)
	await snap(out + "/drop_light.png")
	await get_tree().create_timer(1.2).timeout
	one.node.position.y = at.y + 10.0
	await get_tree().create_timer(1.3).timeout
	await snap(out + "/drop_falling.png")
	one.node.position.y = at.y + 0.3
	one.smoke.preprocess = 13.0
	one.smoke.restart()
	await get_tree().create_timer(3.0).timeout
	await look.call(s, at, 0.16, 5.0)
	await snap(out + "/drop_smoke.png")
	var h: Vector2 = Vector2(197, 52)
	await look.call(h, at, -0.16, 4.5)
	await get_tree().create_timer(0.5).timeout
	await snap(out + "/drop_far.png")
	main.want = 5.0
	for p: Array in [["beside the smoke", Vector2(at.x - 5.0, at.z + 4.0), 0.1], ["within it", Vector2(at.x + 2.0, at.z + 1.6), 0.5]]:
		await look.call(p[1], at, p[2], 5.0)
		var n := 0
		var t := Time.get_ticks_msec()
		while Time.get_ticks_msec() - t < 3000:
			await get_tree().process_frame
			n += 1
		print("BENCH %s: %d FPS" % [p[0], n / 3])
	await look.call(Vector2(at.x - 1.5, at.z + 1.4), at, -0.35, 3.6)
	l.look_about()
	l.use()
	await get_tree().create_timer(1.6).timeout
	await snap(out + "/drop_opening.png")
	await get_tree().create_timer(3.2).timeout
	await snap(out + "/drop_open.png")


## Before the anvil of a place, looking at it.
func at_anvil(i: int, far := 1.75, pitch_ := -0.35) -> void:
	var p: Dictionary = main.forge.places[i]
	var s: Vector3 = p.at + Basis(Vector3.UP, p.turn) * Vector3(0, 0, far)
	main.me.position = Vector3(s.x, main.high_at(s.x, s.z) + 0.1, s.z)
	main.me.velocity = Vector3.ZERO
	main.me.reset_physics_interpolation()
	main.yaw = p.turn + PI
	main.face = main.yaw
	main.pitch = pitch_
	for k in 20:
		await get_tree().physics_frame
	await get_tree().process_frame
	main.loot.look_about()


## The three anvils: iron goes in, the weapon comes out better; nothing is lost when it is broken off.
func forge() -> void:
	var f: WarForge = main.forge
	while not main.loot.done:
		await get_tree().physics_frame
	check("four anvils", f.places.size() == 4, "")
	for i in 3:
		await at_anvil(i, 5.0)
		var s := here()
		var to := Vector2(f.places[i].at.x, f.places[i].at.z)
		await go([s + (to - s) * 0.66], 4.0)
		for k in 5:
			await get_tree().process_frame
		check("he walks up to anvil %d" % (i + 1), f.here == i and f.first(), "%.1f m, %s" % [here().distance_to(to), f.says()])
	await at_anvil(0)
	check("without iron it says what is missing", f.says() == "You need 2 Star Iron, you have 0", f.says())
	main._do("talk")
	await get_tree().process_frame
	check("and does not begin", f.working < 0 and Net.own.forge == 0, "")
	Net.add("star_iron", 99)
	Net.add("star_iron", 21)
	Net.bag_changed()
	var was: int = Net.session.stats.attack
	main._do("talk")
	await get_tree().create_timer(1.5).timeout
	check("it takes its time", f.working == 0 and Net.own.forge == 0 and f.have() == 120, "%.1f s" % f.worked)
	main.hop = true
	main._act = ""
	await get_tree().create_timer(0.3).timeout
	check("a leap breaks it off and nothing is lost", f.working < 0 and f.have() == 120 and Net.own.forge == 0, "")
	main.hop = false
	await get_tree().create_timer(1.5).timeout
	await at_anvil(0)
	main._do("talk")
	await get_tree().create_timer(4.0).timeout
	check("then it is done: +1 for 2 iron", Net.own.forge == 1 and f.have() == 118 and f._struck == 3, "attack %d to %d" % [was, Net.session.stats.attack])
	check("and the blow is stronger", Net.session.stats.attack > was, "")
	var thing: int = main.loot.lay("potion_hp", 1, main.me.position + Basis(Vector3.UP, main.yaw) * Vector3(0.9, 0.0, 0.2))
	var d: Vector3 = main.loot.lying[thing].at - main.me.position
	var straight: float = main.yaw
	main.yaw = atan2(d.x, d.z)
	main.pitch = -0.9
	for k in 30:
		await get_tree().physics_frame
	await get_tree().process_frame
	main.loot.look_about()
	var low: bool = f.first()
	main.yaw = straight
	main.pitch = -0.2
	for k in 30:
		await get_tree().physics_frame
	await get_tree().process_frame
	main.loot.look_about()
	check("a thing beside the anvil: the key is for what he looks at", not low and f.first(), "")
	main.loot.gone(thing)
	var up := 1
	while f.temper():
		up += 1
	check("nine steps, all the iron counted", up == 9 and f.have() == 120 - 82 and f.cost() == 0, "+%d, %d left, attack %d; %s" % [up, f.have(), Net.session.stats.attack, f.says()])
	main._do("talk")
	check("no tenth", f.working < 0 and Net.own.forge == 9, "")


func forge_pictures(out: String) -> void:
	var f: WarForge = main.forge
	while not main.loot.done:
		await get_tree().process_frame
	Net.add("star_iron", 14)
	Net.bag_changed()
	for i in 3:
		await at_anvil(i, 7.0, 0.04)
		main.yaw += 0.35
		main.want = 5.0
		main.dist = 5.0
		main._lawn(true)
		await get_tree().create_timer(0.8).timeout
		await snap("%s/forge_%d.png" % [out, i + 1])
	await at_anvil(0, 1.75, -0.3)
	main.yaw -= 0.75
	main.want = 3.6
	main.dist = 3.6
	await get_tree().create_timer(0.7).timeout
	await snap(out + "/forge_card.png")
	main._do("talk")
	await get_tree().create_timer(0.15 + WarForge.LANDS + 0.1).timeout
	await snap(out + "/forge_blow.png")
	var n := 0
	var t := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t < 3200:
		await get_tree().process_frame
		n += 1
	print("BENCH at the anvil, working: %d FPS" % (n / 3.2))
	main.hud.windows.toggle("map")
	await get_tree().create_timer(0.5).timeout
	await snap(out + "/forge_map.png")
	main.hud.windows.toggle("map")


func bench() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	for p: Array in places():
		var d: Vector2 = p[2] - p[1]
		main.set_down(p[1].x, p[1].y, atan2(d.x, d.y))
		main.pitch = p[3]
		main._lawn(true)
		await get_tree().create_timer(0.6).timeout
		var t := Time.get_ticks_usec()
		for i in 120:
			await get_tree().process_frame
		print("BENCH %s: %.0f FPS, %.1f M triangles, %d draws" % [p[0], 120e6 / (Time.get_ticks_usec() - t), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])


## So many seconds of the game.
func secs(t: float) -> void:
	await get_tree().create_timer(t).timeout


func ring() -> void:
	var g: WarRing = main.ring
	while not main.loot.done:
		await get_tree().physics_frame
	check("it waits for a match", not g.on and g.outside() == 0.0, "")
	var wrong := []
	var quick := 0.0
	var wet := 0
	for i in 60:                                         # many matches, drawn to their ends
		g.begin()
		for k in 5:
			var s: Array = WarRing.STAGES[k]
			if g.at.distance_to(g.to) > g.r - g.small + 0.01 or g.at.x - g.r < 0.0 or g.at.y - g.r < 0.0 or g.at.x + g.r > main.wide or g.at.y + g.r > main.breadth:
				wrong.append([i, k, g.at, g.r, g.to, g.small])
			quick = maxf(quick, (g.r - g.small + g.at.distance_to(g.to)) / s[1])
			g.at = g.to
			g.r = g.small
			if k < 4:
				g._start(k + 1)
		wet += int(main.wet_at(g.at.x, g.at.y) > main.high_at(g.at.x, g.at.y) + 1.0 or main.houses.inside(g.at.x, g.at.y))
	check("60 matches: each circle lies in the one before", wrong.is_empty(), str(wrong.slice(0, 3)))
	check("a walking man is quicker than it", quick < 2.2, "at most %.2f m a second" % quick)
	check("each ends on dry, open ground", wet == 0, "%d in deep water or a house" % wet)
	g.begin()
	var full := float(Net.session.stats.max_hp)
	var far := g.at + (Vector2(main.wide, main.breadth) / 2.0 - g.at).normalized() * (g.r + 12.0)
	await put(far)
	await secs(3.0)
	check("in the first wait it does no harm", g.outside() > 5.0 and Net.hp == full, "%.1f m outside" % g.outside())
	g.left = WarRing.WARN + 0.5
	await secs(1.2)
	check("the bell begins to toll 15 seconds before", g.tolled == 1 and not g.closing, "%.1f s left" % g.left)
	await secs(6.5)
	check("three times in all", g.tolled == 3 and g._rings.is_empty(), "")
	g.left = 0.1
	await secs(0.3)
	check("then it closes", g.closing, "")
	await put(far)
	Net.hp = full
	await secs(10.4)
	check("outside he loses 1 in 100 a second, and nothing heals by itself", absf(full - Net.hp - full * 0.1) < full * 0.021, "%.0f of %.0f left" % [Net.hp, full])
	var was := Net.hp
	await put(g.to)
	check("he comes inside", g.outside() == 0.0, "")
	was = Net.hp
	await secs(3.0)
	check("for five seconds the wound stays", Net.hp <= was + 0.01, "")
	await secs(4.2)
	check("inside he heals again", Net.hp > was, "%.0f to %.0f" % [was, Net.hp])
	var r := g.r
	await secs(2.0)
	check("it grows smaller", g.r < r and g.r > g.small, "%.1f to %.1f" % [r, g.r])
	g.left = 0.05
	await secs(0.3)
	check("the next stage waits", g.stage == 1 and not g.closing and absf(g.r - WarRing.STAGES[0][2]) < 0.01, "%.1f m wide at %s" % [g.r * 2.0, g.at])
	var lost := []
	for i in 20:
		var p: Vector3 = main.drops.place()
		if g.to.distance_to(Vector2(p.x, p.z)) > g.small:
			lost.append(p)
	check("drops come down in the next circle", lost.is_empty(), str(lost))
	g.circle(4, g.at, 9.0, g.at, 0.0, 0.1)               # the last one closes on him
	await put(g.at + Vector2(12.0, 0.0))                 # and he stays outside
	Net.hp = full
	Net.refit()
	var boxes: int = main.loot.boxes.size()
	for i in 40:
		await secs(0.5)
		if g.down:
			break
	check("his life runs out and he falls", g.down and not g.won and int(main.world.me().info.hp) == 0 and main.stance == 2, "")
	await secs(1.6)
	check("his knees give and he lies on his face", main.gone and main.anim.assigned_animation == Collapse.CLIP and _low("head") < 0.42 and _low("pelvis") < 0.42, "head %.2f m, hips %.2f m over the ground" % [_low("head"), _low("pelvis")])
	check("what he had is in a box", main.loot.boxes.size() == boxes + 1, "")
	var lay: Vector3 = main.me.position
	main._do("talk")
	main.strike()
	await secs(2.5)
	check("the fallen stay down", main.me.position.distance_to(lay) < 0.3 and main._act == "" and Net.hp == 0.0, "")
	check("he may go back to the city", main.get("free") == true and not main.hud.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.text == "Return to the city" and b.is_visible_in_tree()).is_empty(), "")


func ring_pictures(out: String) -> void:
	var g: WarRing = main.ring
	while not main.loot.done:
		await get_tree().process_frame
	var look := func(from: Vector2, to: Vector2, pitch_: float, far: float) -> void:
		main.set_down(from.x, from.y, atan2(to.x - from.x, to.y - from.y))
		main.pitch = pitch_
		main.want = far
		main.dist = far
		main._lawn(true)
		await secs(0.8)
	g.begin()
	g.circle(0, Vector2(150, 96), 70.0, Vector2(160, 82), 47.5, 75.0)
	await look.call(Vector2(207, 52), Vector2(140, 100), -0.12, 5.0)
	await snap(out + "/ring_1.png")                      # from the height, the whole of it
	g.circle(1, Vector2(112, 75), 30.0, Vector2(118, 72), 17.5, 13.0)
	await look.call(main.spot(100, 69), main.spot(118, 70), 0.02, 5.0)
	await snap(out + "/ring_2.png")                      # the street, from within
	g.left = 0.01
	await secs(1.5)
	g.left = 33.0
	await look.call(main.spot(118, 70), main.spot(100, 69), 0.0, 5.0)
	Net.hp = Net.session.stats.max_hp * 0.6
	await secs(1.3)
	await snap(out + "/ring_3.png")                      # outside, running back
	g.circle(3, Vector2(108, 122), 24.0, Vector2(112, 130), 9.0, 30.0)
	await look.call(main.spot(18, 46), Vector2(108, 122), -0.08, 5.5)
	await snap(out + "/ring_4.png")                      # about the bell, over the water
	g.circle(0, Vector2(150, 96), 70.0, Vector2(160, 82), 47.5, 75.0)
	await look.call(Vector2(188, 131), Vector2(150, 96), -0.1, 5.0)
	main.hud.windows.toggle("map")
	await secs(0.6)
	await snap(out + "/ring_map.png")
	main.hud.windows.toggle("map")
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	for p: Array in [["no circle", 0.0, Vector2(207, 52), Vector2(140, 100)], ["the circle from the height", 70.0, Vector2(207, 52), Vector2(140, 100)], ["close before it", 30.0, main.spot(100, 69), main.spot(118, 70)], ["outside it", 30.0, main.spot(118, 70), main.spot(100, 69)]]:
		g.on = p[1] > 0.0
		g._wall.visible = g.on
		g.circle(2, Vector2(150, 96) if p[1] == 70.0 else Vector2(112, 75), maxf(p[1], 1.0), Vector2(142, 80), 1.0, 60.0)
		Net.hp = Net.session.stats.max_hp
		await look.call(p[2], p[3], -0.05, 5.0)
		var n := 0
		var t := Time.get_ticks_msec()
		while Time.get_ticks_msec() - t < 3000:
			await get_tree().process_frame
			n += 1
		print("BENCH %s: %d FPS" % [p[0], n / 3])
	g.on = true
	g.circle(2, Vector2(112, 75), 26.0, Vector2(112, 75), 10.0, 60.0)
	await look.call(main.spot(115, 70), main.spot(100, 69), -0.25, 5.0)
	g.hurt(9999.0)
	await secs(2.6)
	await snap(out + "/ring_fallen.png")


## How he swims: lying on the water under way, upright at rest, his hands in their turn, dry again on the shore.
func stroke() -> void:
	var s: Swim = main.swim
	var sk: Skeleton3D = main.hero.skel
	var bone := func(n: String) -> Vector3: return sk.global_transform * sk.get_bone_global_pose(sk.find_bone(n)).origin
	await put(main.spot(60.0, 44.0))
	check("on land he walks as ever", s.w == 0.0, "")
	main.me.position = Vector3(main.spot(60.0, 30.0).x, main.war.lake[1] + 3.0, main.spot(60.0, 30.0).y)
	main.me.velocity = Vector3.ZERO
	await secs(3.0)
	check("he falls in, and it splashes", main.swims and s.splashes >= 1, "%d" % s.splashes)
	var level: float = s.level
	check("at rest he treads water, upright", s.w == 1.0 and s.go == 0.0 and bone.call("head").y > level - 0.05 and bone.call("pelvis").y < level - 0.4, "head %.2f, hips %.2f from the surface" % [bone.call("head").y - level, bone.call("pelvis").y - level])
	main.strike()
	await secs(0.2)
	check("no blows in the water", main._act == "", "")
	var n := s.splashes
	var seen := {"low": 9.0, "high": -9.0, "hips": 0.0, "head": 9.0, "miss": 0.0, "jump": 0.0, "foot": -9.0}
	var old := [Vector3.ZERO]
	var watch := func() -> void:
		if s.go < 1.0:
			return
		var h: Vector3 = bone.call("hand_l")
		var mine: Vector3 = sk.global_transform.affine_inverse() * h
		seen.low = minf(seen.low, h.y - level)
		seen.high = maxf(seen.high, h.y - level)
		seen.hips = bone.call("pelvis").y - level
		seen.head = minf(seen.head, bone.call("head").y - level)
		seen.foot = maxf(seen.foot, bone.call("foot_l").y - level)
		seen.miss = maxf(seen.miss, maxf(s.short[0], s.short[1]))
		if old[0] != Vector3.ZERO:
			seen.jump = maxf(seen.jump, mine.distance_to(old[0]))
		old[0] = mine
	sk.skeleton_updated.connect(watch)
	main.fast = true
	for i in 1100:
		var to: Vector2 = main.spot(60.0 + i * 0.12, 30.0) - here()
		main.steer = Vector3(to.x, 0, to.y)
		await get_tree().physics_frame
	sk.skeleton_updated.disconnect(watch)
	check("under way he lies on the water", seen.hips > -0.35 and seen.hips < 0.0 and seen.head > -0.02, "hips %.2f, head %.2f" % [seen.hips, seen.head])
	check("his hand goes down before him and comes back over the water", seen.low < -0.35 and seen.high > 0.03, "%.2f to %.2f" % [seen.low, seen.high])
	check("no hand is asked further than it reaches, none jumps", seen.miss < 0.12 and seen.jump < 0.35, "%.2f m, %.2f m" % [seen.miss, seen.jump])
	check("each hand that enters splashes", s.splashes - n >= 4, "%d" % (s.splashes - n))
	main.steer = Vector3.ZERO
	await secs(1.5)
	check("he stops and treads again", s.go == 0.0, "")
	check("out on the shore", await go([main.spot(130.0, 43.0)], 40.0), "%s" % here())
	await secs(1.0)
	check("and stands as ever", s.w == 0.0 and not main.busy(), "")


func swim_pictures(out: String) -> void:
	while not main.loot.done:
		await get_tree().process_frame
	var s: Swim = main.swim
	var eye := func(turn: float, pitch_: float, far: float) -> void:
		main.yaw = main.face + turn
		main.pitch = pitch_
		main.want = far
		main.dist = far
	var at: Vector2 = main.spot(40.0, 30.0)
	main.set_down(at.x, at.y, 0.0)
	main._lawn(true)
	await secs(1.5)
	eye.call(2.5, -0.2, 3.4)
	await secs(0.3)
	await snap(out + "/swim_tread.png")
	main.fast = true
	for q: Array in [["side1", 1.57, -0.12, 3.4, 0.0], ["side2", 1.57, -0.12, 3.4, 0.25], ["side3", 1.57, -0.12, 3.4, 0.5], ["front", 2.7, -0.25, 3.6, 0.1], ["back", 0.0, -0.35, 4.5, 0.35], ["top", 0.5, -0.9, 4.0, 0.6]]:
		var gone := 0.0
		while gone < 1.6 or absf(fposmod(s.p - q[4], 1.0)) > 0.04:
			var d: Vector2 = here() - Vector2(108, 122)
			main.steer = Vector3(d.y, 0, -d.x).normalized() - Vector3(d.x, 0, d.y).normalized() * (d.length() - 30.0) * 0.2
			eye.call(q[1], q[2], q[3])
			await get_tree().process_frame
			gone += get_process_delta_time()
		await snap(out + "/swim_%s.png" % q[0])
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var mid: Vector2 = main.spot(40.0, 30.0)
	for q: String in ["swimming", "the same place without it", "swimming again", "without it again"]:
		main.set_down(mid.x, mid.y, 0.0)
		main.steer = Vector3(1, 0, 0.3) * (0.01 if q.contains("without") else 1.0)
		s.active = not q.contains("without")
		main.yaw = 2.2
		main.pitch = -0.2
		main._lawn(true)
		await secs(0.8)
		var n := 0
		var t := Time.get_ticks_msec()
		while Time.get_ticks_msec() - t < 2500:
			main.set_down(mid.x, mid.y, 2.2) if here().distance_to(mid) > 1.5 else null
			await get_tree().process_frame
			n += 1
		print("BENCH %s: %d FPS" % [q, n * 1000 / 2500])
	s.active = true
	main.steer = Vector3.ZERO


func bag_pictures(out: String) -> void:
	var l: WarLoot = main.loot
	while not l.done:
		await get_tree().process_frame
	var at := Vector2(190.0, 131.0)
	main.set_down(at.x, at.y, 0.0)
	main._lawn(true)
	for i: String in ["helmet_monkey_1", "helmet_monkey_2", "armor_monkey_1", "boots_hide", "helmet_iron", "pole_2", "potion_hp", "star_iron", "armor_monkey_2"]:
		await secs(0.3)
		if i == "armor_monkey_2":
			break
		var id := l.lay(i, 3 if i in ["potion_hp", "star_iron"] else 1, main.me.position + Vector3(0.4, 0.1, 0.9), "pole" if i == "pole_2" else "")
		l.look_about()
		print("BAG %s %s" % [i, l.take(id)])
	l.lay("armor_monkey_2", 1, main.me.position + Vector3(0.5, 0.0, 1.2))
	l.lay("helmet_iron", 1, main.me.position + Vector3(-0.3, 0.0, 1.3))
	l.lay("sword_3", 1, main.me.position + Vector3(0.1, 0.0, 1.6))
	main.pitch = -0.5
	main.hud.windows.toggle("inventory")
	await secs(1.0)
	await snap(out + "/bag.png")
	main.hud.windows.toggle("inventory")


## His whole life, given by the check and not by Net: while he is sore the ring would take a part of it back as if Net had healed him.
func well() -> void:
	Net.hp = float(Net.session.stats.max_hp)
	main.ring._last = Net.hp


## Falls: what each height costs, that a leap costs nothing, and that water catches him.
func fall() -> void:
	var f: WarFall = main.falls
	while not main.loot.done:
		await get_tree().physics_frame
	var full := float(Net.session.stats.max_hp)
	var at := Vector2(190.0, 131.0)
	for q: Array in [[2.0, 0.0, 0.001], [5.0, 0.08, 0.17], [6.8, 0.2, 0.31], [11.0, 0.6, 0.8]]:
		await put(at)
		well()
		main.me.position.y += 0.1
		f.rest()
		main.me.position.y += q[0]
		f.rest()
		await secs(2.0)
		check("a fall of %.1f m" % q[0], f.fell > q[0] - 0.7 and f.fell < q[0] + 0.5 and f.took >= q[1] and f.took <= q[2] and absf(full - Net.hp - full * f.took) < 1.0, "landed as from %.1f m, lost %d in 100, life %.1f for %.1f" % [f.fell, roundi(f.took * 100.0), Net.hp, full - full * f.took])
		check("then he can go on", main._act == "" and not main.ring.down, "")
	var healed := 0                                      # wounded at every moment between two of Net's beats
	for i in 12:
		well()
		main.ring.hurt(50.0)
		await secs(0.55 + 0.045 * i)
		healed += int(Net.hp > full - 49.5)
	check("a wound does not close at once", healed == 0, "%d of 12 did" % healed)
	well()
	f.fell = 0.0
	await put(at)
	await secs(0.3)
	main.hop = true
	await secs(1.5)
	check("a leap on level ground costs nothing", f.fell > 1.5 and f.took == 0.0 and Net.hp == full, "%.1f m" % f.fell)
	main.fast = true
	for w: Array in [[main.spot(135, 70), main.spot(65, 70)], [Vector2(207.5, 42.2), Vector2(188, 54.5)], [Vector2(150, 150), Vector2(174, 177)]]:
		await put(w[0])
		await go([w[1]], 25.0)
	check("running over the land, down the hill's stair, costs nothing", Net.hp == full, "")
	var lake: Vector2 = main.spot(60.0, 30.0)
	main.me.position = Vector3(lake.x, main.war.lake[1] + 13.0, lake.y)
	main.me.velocity = Vector3.ZERO
	f.rest()
	await secs(3.0)
	check("deep water catches him", main.swims and Net.hp == full, "")
	var most := 0.0                                      # out of the upper windows of some houses
	var least := 99.0
	var leapt := 0
	for i in range(0, main.war.homes.size(), 3):
		var q: Array = main.war.homes[i]
		var k: Dictionary = main.war.kinds[q[0]]
		if k.size[2] < 2 or leapt == 5:
			continue
		well()
		var xf := Transform3D(Basis(Vector3.UP, q[4]), Vector3(q[1], q[2], q[3]))
		f.highest = 0.0
		var upper: Array = k.windows.filter(func(v: Dictionary) -> bool: return v.at[1] > 3.0)
		if upper.is_empty():
			continue
		var c := Vector3(upper[0].at[0], upper[0].at[1], upper[0].at[2])
		main.me.position = xf * (c - (Vector3(0, 0, signf(c.z)) if upper[0].along == "x" else Vector3(signf(c.x), 0, 0)) * 1.1 - Vector3(0, 0.7, 0))      # upstairs, by the window
		main.me.velocity = Vector3.ZERO
		f.rest()
		await secs(0.6)
		f.highest = 0.0
		if await out_by(xf, k, func(v: Dictionary) -> bool: return v.at[1] > 3.0):
			await secs(1.2)
			leapt += 1
			most = maxf(most, f.highest)
			least = minf(least, f.highest)
	check("out of an upper window he loses a little, never much", leapt > 2 and WarFall.share(most) < 0.2, "%d houses, as from %.1f to %.1f m, at most %d in 100" % [leapt, least, most, roundi(WarFall.share(most) * 100.0)])
	await put(at)
	well()
	main.me.position.y += 16.0
	main.me.velocity = Vector3.ZERO
	f.rest()
	await secs(2.5)
	check("from sixteen metres he does not rise", main.ring.down and Net.hp == 0.0, "")


func fall_pictures(out: String) -> void:
	while not main.loot.done:
		await get_tree().process_frame
	main.ring.begin()
	main.ring.circle(0, Vector2(150, 110), 70.0, Vector2(150, 110), 47.5, 80.0)
	var at := Vector2(190.0, 131.0)
	main.set_down(at.x, at.y, 2.4)
	main._lawn(true)
	main.pitch = -0.1
	main.want = 4.5
	await secs(1.0)
	main.yaw = main.face + 2.4
	main.me.position.y += 6.8
	main.falls.rest()
	await secs(0.5)
	await snap(out + "/fall_air.png")
	while main._act != "land":
		await get_tree().process_frame
	await secs(0.13)
	await snap(out + "/fall_land.png")
	await secs(1.5)
	await snap(out + "/fall_after.png")



## The rocks of the waterfall: he cannot walk into them, nothing lies shut in them, and he can go from everywhere about them.
func cliff() -> void:
	var c: WarCliff = main.cliff
	while not main.loot.done:
		await get_tree().physics_frame
	check("three faces of rock stand", c.fronts.size() == 3 and c.stones.size() > 40, "%d stones" % c.stones.size())
	var ours := {}
	for b in c.stones:
		ours[b.get_rid()] = true
	var space: PhysicsDirectSpaceState3D = main.get_world_3d().direct_space_state
	var q := PhysicsShapeQueryParameters3D.new()
	var ball := SphereShape3D.new()
	ball.radius = 0.12
	q.shape = ball
	var shut := []
	for id: int in main.loot.lying:
		q.transform.origin = main.loot.lying[id].at + Vector3(0, 0.3, 0)
		for h: Dictionary in space.intersect_shape(q, 8):
			if ours.has(h.rid):
				shut.append(main.loot.lying[id].item)
	check("nothing to take lies shut in the rock", shut.is_empty(), str(shut))
	var through := 0
	var stuck := []
	var tried := 0
	for f: Dictionary in c.fronts:
		var from: float = -f.ends[0] + 2.5
		while from < f.ends[1] - 2.5:
			var p: Vector3 = f.mid + f.along * from + f.out * 5.5
			Net.hp = Net.session.stats.max_hp             # the falls before this one must not kill him
			await put(Vector2(p.x, p.z))
			main.fast = true
			main.steer = -f.out
			for hop in 2:                                   # he runs at it, and leaps at it
				await secs(0.5)
				main.hop = true
			await secs(0.5)
			main.steer = Vector3.ZERO
			await secs(0.3)
			var at: Vector3 = main.me.position
			if (at - f.mid).dot(f.out) < -0.3 and at.y < main.high_at(at.x, at.z) - 0.6:
				through += 1
			main.steer = f.out                                # and away again
			await secs(0.4)
			main.hop = true
			await secs(2.4)
			main.steer = Vector3.ZERO
			if Vector2(main.me.position.x - at.x, main.me.position.z - at.z).length() < 1.5:
				stuck.append("%.0f %.0f" % [at.x, at.z])
			tried += 1
			from += 3.0
	main.fast = false
	check("he cannot run into the rock", through == 0, "%d of %d" % [through, tried])
	var deep := []                                        # once he was shut in the stone just here, and nothing could move him
	for way: Vector3 in [c.fronts[0].out, c.fronts[0].out.rotated(Vector3.UP, 0.8), c.fronts[0].out.rotated(Vector3.UP, -0.8)]:
		Net.hp = Net.session.stats.max_hp
		await put(Vector2(184, 21))
		var jam := Vector3(187.6208, 20.67612, 24.9228)
		main.me.position = jam
		main.me.velocity = Vector3.ZERO
		main.me.reset_physics_interpolation()
		main.falls.rest()
		main.steer = way
		await secs(4.0)
		main.steer = Vector3.ZERO
		if main.me.position.distance_to(jam) < 1.5:
			deep.append(main.me.position)
	check("shut in the stone, he still comes out", deep.is_empty() and not main.ring.down, str(deep))
	var wall := StaticBody3D.new()                        # but a thin wall by the water he does not pass, however long he pushes
	var slab := CollisionShape3D.new()
	slab.shape = BoxShape3D.new()
	slab.shape.size = Vector3(8, 12, 0.3)
	wall.add_child(slab)
	main.add_child(wall)
	var out: Vector3 = c.fronts[0].out
	Net.hp = Net.session.stats.max_hp
	await put(Vector2(184, 21))
	var side := Basis.looking_at(out)
	wall.global_transform = Transform3D(side, main.me.position + out * 0.75)
	main.steer = out
	var lifts := 0
	var was := 0.0
	for n in 160:
		await secs(0.05)
		lifts += int(main._lift > was)
		was = main._lift
	main.steer = Vector3.ZERO
	check("he does not pass a thin wall", lifts > 1 and (main.me.position - wall.position).dot(out) < 0.0, "%d lifts, %.2f m before it" % [lifts, -(main.me.position - wall.position).dot(out)])
	wall.queue_free()
	check("he comes away from every place at its foot", stuck.is_empty(), "%d tried, stuck at %s" % [tried, stuck])

func cliff_pictures(out: String) -> void:
	while not main.loot.done:
		await get_tree().process_frame
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	main.ui.visible = false
	for q: Array in [["whole", main.spot(58, 104), main.spot(50, 118), 0.02, 6.0], ["foot", Vector2(164.5, 32.5), Vector2(172, 27), 0.06, 4.5], ["side", Vector2(153.5, 33), Vector2(166, 24), 0.05, 5.0], ["far", Vector2(150, 45), Vector2(178, 27), 0.1, 6.0], ["spray", Vector2(165.5, 28.5), Vector2(172, 27.5), 0.02, 3.2]]:
		main.set_down(q[1].x, q[1].y, atan2(q[2].x - q[1].x, q[2].y - q[1].y))
		main.pitch = q[3]
		main.want = q[4]
		main.dist = q[4]
		main._lawn(true)
		await secs(1.2)
		await snap(out + "/cliff_%s.png" % q[0])
		var had := []
		for on: bool in [false, true, false, true]:           # with the rocks and without, turn about
			for o: Node3D in main.cliff.parts:
				o.visible = on
			await secs(0.3)
			var n := 0
			var t := Time.get_ticks_msec()
			while Time.get_ticks_msec() - t < 1500:
				await get_tree().process_frame
				n += 1
			had.append(n * 1000 / 1500)
		print("BENCH cliff %s: without, with, without, with: %s FPS" % [q[0], had])


## How high a bone of his is over the ground he lies on.
func _low(bone: String) -> float:
	var s: Skeleton3D = main.hero.skel
	return (s.global_transform * s.get_bone_global_pose(s.find_bone(bone))).origin.y - main.me.position.y


## The last one standing: he wins once, nothing hurts him any more, and the gift goes to what he owns in the city.
func win() -> void:
	var g: WarRing = main.ring
	while not main.loot.done:
		await get_tree().physics_frame
	if Net.home.is_empty():                            # the check comes straight into the match
		Net.home = Net.own.duplicate(true)
	var home := Net.home.duplicate(true)
	var gold := int(Net.home.gold)
	var power: float = Net.session.stats.attack
	g.begin()
	g.others(3)
	check("with others alive he has not won", not g.won and g.on)
	g.circle(4, Vector2(main.me.position.x, main.me.position.z), 9.0, Vector2(main.me.position.x, main.me.position.z), 0.0, 0.1)
	await secs(0.3)
	g.left = minf(g.left, 1.2)                         # the last circle is nearly shut
	await secs(0.5)
	check("not before the circle has closed", not g.won)
	await secs(1.2)
	check("he who outlives the last circle has won", g.won and g.down and not g.on and g.victory != null)
	var life := Net.hp
	g.win()
	g.others(0)
	check("and wins once", int(Net.home.get("wins", 0)) == int(home.get("wins", 0)) + 1, "%d" % int(Net.home.get("wins", 0)))
	check("gold for the city", int(Net.home.gold) == gold + Prize.GOLD, "%d" % int(Net.home.gold))
	check("and the cape, on his back", Prize.worn() and main.hero.cape_cloth != null)
	var from: Vector3 = main.me.position
	for t in 30:
		await secs(0.2)
		if g.victory.ready_:
			break
	check("the words and the button come", g.victory.ready_)
	check("nothing hurts him and he stays", Net.hp >= life and main.me.position.distance_to(from) < 0.5 and not main.hud.visible and not main.gone)
	check("time runs as it did", Engine.time_scale == 3.0)
	Prize.wear(false)
	check("he can take it off", main.hero.cape_cloth == null and not Prize.worn())
	Prize.wear(true)
	await secs(3.0)
	check("and on, and his moves go on", main.hero.cape_cloth != null and main.anim.speed_scale == 1.0)
	var second := Prize.give()
	check("the cape is given once", not second.cape and Net.home.looks.count(Prize.ITEM) == 1)
	check("no strength in it", Net.home.gear == home.gear and Net.home.bag == home.bag and power > 0.0)
	Net.home = home


func win_pictures(out: String) -> void:
	var g: WarRing = main.ring
	while not main.loot.done:
		await get_tree().process_frame
	if "--fallen" in OS.get_cmdline_user_args():           # the other end of a match: how he goes down
		main.set_down(190.0, 131.0, 2.4)
		main._lawn(true)
		main.want = 4.5
		main.pitch = -0.25
		await secs(1.0)
		main.yaw = main.face + 1.9
		await secs(0.3)
		g.hurt(99999.0)
		for i in 8:
			await secs(0.2)
			await snap("%s/fallen%d.png" % [out, i])
		return
	main.set_down(190.0, 131.0, 2.4)
	main._lawn(true)
	for i in 2:
		main.loot.lay(["sword_2", "sword_3"][i], 1, main.me.position + Vector3(0.9 + 0.5 * i, 0.1, 0.3), "", 0.3)
	Net.own.gear.weapon = "sword_3"
	await secs(1.0)
	var eye := Camera3D.new()
	main.add_child(eye)
	eye.fov = 45.0
	eye.look_at_from_position(main.me.position + Vector3(1.15, 1.7, 1.7), main.me.position + Vector3(1.15, 0.0, 0.3))
	eye.make_current()
	await secs(0.5)
	await snap(out + "/win_ground.png")
	main.cam.make_current()
	g.begin()
	g.lasted = 522.0
	g.win()
	for i in 6:
		await secs([0.5, 1.5, 2.0, 2.0, 2.0, 2.5][i])
		await snap("%s/win%d.png" % [out, i])


## The new land in the east: the ways to the court, into its bowl and up on its gallery, and what rings there.
func court() -> void:
	var c: WarCourt = main.court
	var p := func(deg: float, r: float) -> Vector2:
		var q := WarCourt.at(deg, r)
		return Vector2(q.x, q.z)
	await put(Vector2(238, 124))
	check("from the Founders' Yard to the court", await go([Vector2(258, 124), Vector2(270, 126), p.call(180, 34)], 20.0), "ends %s at %.1f" % [here(), main.me.position.y])
	for deg: float in WarCourt.WAYS:
		await put(p.call(deg, 33.0))
		var down: bool = await go([p.call(deg, 11.0), p.call(deg + 20.0, 6.0)], 12.0, false)
		var low: float = main.me.position.y
		check("down the steps and up again at %d" % deg, down and low < 10.5 and await go([p.call(deg, 11.0), p.call(deg, 33.0)], 12.0, false), "bottom %.2f, top %.2f" % [low, main.me.position.y])
	await put(p.call(45, 11.0))
	check("up the seats themselves, leaping", await go([p.call(45, 33.0)], 25.0), "ends at %.1f" % main.me.position.y)
	for deg: float in WarCourt.STAIRS:
		await put(p.call(deg, 47.0))
		check("up to the gallery at %d" % deg, await go([p.call(deg, 44.6), p.call(deg, 30.2)], 12.0, false) and main.me.position.y > WarCourt.HIGH - 0.1, "height %.2f" % main.me.position.y)
		check("and along it", await go([p.call(deg + 12.0, 30.1), p.call(deg + 22.0, 30.1)], 8.0, false) and main.me.position.y > WarCourt.HIGH - 0.1, "height %.2f" % main.me.position.y)
	await put(p.call(4, 33.6))
	check("under the gallery he walks freely", await go([p.call(13, 33.6), p.call(22, 30.1), p.call(32, 28.0), p.call(40, 28.0)], 12.0, false), "ends %s" % here())
	var heard := 0
	var moved := 0
	for q: Dictionary in c.chimes:
		var out_: Vector3 = (q.at - Vector3(WarCourt.MID.x, q.at.y, WarCourt.MID.y)).normalized()
		main.set_down(q.at.x + out_.x * 1.5, q.at.z + out_.z * 1.5, atan2(-out_.x, -out_.z))
		for i in 20:
			await get_tree().physics_frame
		main.face = atan2(-out_.x, -out_.z)
		var was := c.rung
		main.strike()
		await get_tree().create_timer(0.7).timeout
		heard += int(c.rung == was + 1)
		moved += int(absf(q.swing) > 0.02)
		await get_tree().create_timer(1.2).timeout
	check("every stone rings and swings when he strikes it", heard == c.chimes.size() and moved == heard and heard >= 9, "%d rang, %d swung, of %d" % [heard, moved, c.chimes.size()])
	main.set_down(WarCourt.MID.x + 2.3, WarCourt.MID.y, -PI / 2.0)
	for i in 20:
		await get_tree().physics_frame
	main.face = -PI / 2.0
	var was := c.rung
	main.strike()
	await get_tree().create_timer(0.8).timeout
	check("the great fork hums", c.rung == was + 1, "")
	await get_tree().create_timer(1.0).timeout
	await put(Vector2(312, 168))
	check("from the court to Tuners' Row", await go([Vector2(310, 188), Vector2(310, 206), Vector2(340, 206)], 25.0), "ends %s" % here())
	await put(Vector2(312, 84))
	check("from the court to the Goldwood", await go([Vector2(307, 66), Vector2(304, 46)], 20.0), "ends %s" % here())
	var bad_ := []                                        # no tree, stone or cart in the houses, on the stone or in each other's way
	for t: Array in main.war.trees + main.war.rocks:
		if t[1] > 250.0 and (main.houses.inside(t[1], t[3]) or Vector2(t[1], t[3]).distance_to(WarCourt.MID) < 45.0):
			bad_.append(t)
	check("nothing grows through stone or walls", bad_.is_empty(), str(bad_.slice(0, 3)))


func court_pictures(out: String) -> void:
	main.ui.visible = false
	main.me.visible = true
	var look := func(name_: String, from: Vector3, to: Vector3, fov := 60.0) -> void:
		var ahead := from.lerp(to, 0.35) if from.distance_to(to) < 40.0 else from
		main.set_down(ahead.x, ahead.z, 0.6)
		main._lawn(true)
		main.set_process(false)
		main.cam.fov = fov
		main.cam.look_at_from_position(from, to)
		await get_tree().create_timer(0.5).timeout
		await snap("%s/court_%s.png" % [out, name_])
		main.set_process(true)
	var m := Vector3(WarCourt.MID.x, 12, WarCourt.MID.y)
	await look.call("air", m + Vector3(-52, 42, 50), m + Vector3(0, 2, 0))
	await look.call("rim", WarCourt.at(200, 34, 18.2), m + Vector3(0, 3, 0), 70.0)
	await look.call("pit", WarCourt.at(300, 10.5, 12.0), WarCourt.at(120, 20, 19.0), 75.0)
	await look.call("under", WarCourt.at(262, 30.2, 18.0), WarCourt.at(300, 29.5, 18.6), 70.0)
	await look.call("gallery", WarCourt.at(68, 30.1, 24.7), WarCourt.at(20, 27, 19.0), 75.0)
	await look.call("stairs", WarCourt.at(80, 48, 18.2), WarCourt.at(62, 32, 20.0), 70.0)
	await look.call("rope", WarCourt.at(150, 40, 18.2), WarCourt.at(142.5, 31, 20.0), 65.0)
	await look.call("way", Vector3(262, 18.0, 123), m + Vector3(0, 6, 0), 65.0)
	await look.call("row", Vector3(300, 17.8, 205), Vector3(338, 16.5, 207), 65.0)
	await look.call("row_air", Vector3(270, 42, 240), Vector3(315, 15, 205), 60.0)
	await look.call("wood", Vector3(300, 17.6, 62), Vector3(308, 18.0, 30), 70.0)
	await look.call("wood_air", Vector3(262, 52, 88), Vector3(310, 15, 44), 60.0)
	await look.call("seam", Vector3(236, 30, 150), Vector3(300, 14, 110), 70.0)
	await look.call("whole", Vector3(185, 240, 400), Vector3(185, 0, 130), 50.0)
	main.ui.visible = true
