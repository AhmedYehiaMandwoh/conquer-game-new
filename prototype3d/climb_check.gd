extends Node
## Climbs every rope of Bellfall with the keys a player uses: --climb [--ropes=0,1,2] [--pictures]
var main: Node3D
var bad := 0
var out := "."
var slip := 0.0
var far := 0.0
var _held := [Vector3.INF, Vector3.INF]


func check(what: String, ok: bool, more := "") -> void:
	print("CHECK %s: %s %s" % ["ok" if ok else "FAIL", what, more])
	if not ok:
		bad += 1


func secs(t: float) -> void:
	await get_tree().create_timer(t).timeout


func key(code: Key, down: bool) -> void:
	var e := InputEventKey.new()
	e.keycode = code
	e.physical_keycode = code
	e.pressed = down
	Input.parse_input_event(e)


func press(code: Key) -> void:
	key(code, true)
	await secs(0.06)
	key(code, false)
	await secs(0.06)


func snap(file: String) -> void:
	for i in 2:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/climb_%s.png" % [out, file])


## Waits for it, so long at the most.
func until(what: Callable, most: float) -> float:
	var t := 0.0
	while t < most and not what.call():
		await get_tree().physics_frame
		t += 1.0 / Engine.physics_ticks_per_second
		_watch()
	return t


## A hand that holds may not slide on the rope, and must really be there.
func _watch() -> void:
	var c: Climb = main.climb
	if c.on.is_empty() or c.over >= 0.0 or c.grip.w < 1.0 or c._in < 1.0:
		_held = [Vector3.INF, Vector3.INF]
		return
	for i in 2:
		var y: float = main.me.position.y
		var k: Dictionary = Climb.KINDS[c.on.kind]
		var p := fposmod((y - c._first(c.on, k.hands)) / k.stroke + 0.5 * i, 1.0)
		if p > 0.03 and p < Climb.HOLD - 0.03:
			far = maxf(far, c.grip.short[i])


func stand(at: Vector3, turn: float) -> void:
	main.me.position = at
	main.me.velocity = Vector3.ZERO
	main.me.reset_physics_interpolation()
	main.yaw = turn
	main.face = turn
	await secs(0.35)


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var which := range(12)
	for q in a:
		if q.begins_with("--out="):
			out = q.trim_prefix("--out=")
		if q.begins_with("--ropes="):
			which = Array(q.trim_prefix("--ropes=").split(",")).map(func(s: String) -> int: return int(s))
	await secs(1.0)
	if "--pictures" in a:
		await pictures()
	else:
		for i: int in which:
			await one(i)
	print("TOUR done, %d failed" % bad)
	get_tree().quit(1 if bad else 0)


func one(i: int) -> void:
	var c: Climb = main.climb
	var l: Dictionary = c.lines[i]
	var me: CharacterBody3D = main.me
	var n := "%d %s" % [i, l.kind]
	var turn := atan2(l.into.x, l.into.z)
	far = 0.0
	var foot := c._hang(l, 0.0) - Vector3(l.into) * 0.5
	foot.y = main.high_at(foot.x, foot.z) + 0.1
	await stand(foot, turn)
	check(n + ": it says so", main._prompt.text == "E   Climb the " + l.kind, main._prompt.text)
	if c.war.loot.picked:                              # looking down at it, the key is for the thing that lies there
		main.pitch = -1.0
		var t_ := Vector2(c.war.loot._find(c.war.loot.picked).at.x - me.position.x, c.war.loot._find(c.war.loot.picked).at.z - me.position.z)
		main.yaw = atan2(t_.x, t_.y)
		await secs(0.3)
		check(n + ": the thing beside it can still be taken", main._prompt.text.begins_with("E   Take"), main._prompt.text)
		main.pitch = -0.12
		main.yaw = turn
		await secs(0.3)
	await press(KEY_E)
	check(n + ": he takes hold", not c.on.is_empty())
	if c.on.is_empty():
		return
	await until(func() -> bool: return c._in >= 1.0, 1.0)
	var act: String = main._act
	main.strike()
	check(n + ": no blow on the rope", main._act == act and main.busy())
	main.dodge.press(Vector2(1, 0), false)
	check(n + ": no roll on the rope", main.dodge.on == "" and main._act == act, main.dodge.on)
	key(KEY_W, true)
	var t := await until(func() -> bool: return c.on.is_empty(), 9.0)
	key(KEY_W, false)
	await secs(0.4)
	var top := c.landing(l)
	check(n + ": he stands on the roof", c.on.is_empty() and me.is_on_floor() and me.position.distance_to(top) < 1.3, "%.1f s, %s from %s" % [t, me.position.snappedf(0.1), top.snappedf(0.1)])
	check(n + ": his hands reach it all the way", far < 0.03, "%.3f" % far)
	await stand(top + Vector3(0, 0.05, 0), turn)
	check(n + ": and it offers the way down", main._prompt.text == "E   Climb down", main._prompt.text)
	await press(KEY_E)
	await until(func() -> bool: return not c.on.is_empty() and c.over < 0.0, 2.0)
	key(KEY_S, true)
	t = await until(func() -> bool: return c.on.is_empty(), 7.0)
	key(KEY_S, false)
	await secs(0.4)
	check(n + ": he is down again", c.on.is_empty() and me.is_on_floor() and absf(me.position.y - foot.y) < 0.9, "%.1f s, %s" % [t, me.position.snappedf(0.1)])
	# half way up he stops, hangs still, then jumps off
	await stand(foot, turn)
	await press(KEY_E)
	key(KEY_W, true)
	await until(func() -> bool: return c.high > 2.5, 3.0)
	key(KEY_W, false)
	await secs(0.7)
	var y := me.position.y
	await secs(0.4)
	check(n + ": he hangs where he stops", absf(me.position.y - y) < 0.01 and not c.on.is_empty(), "%.2f" % c.high)
	await press(KEY_SPACE)
	var away := me.position
	await until(func() -> bool: return me.is_on_floor(), 3.0)
	check(n + ": a jump takes him off it", c.on.is_empty() and Vector2(me.position.x - l.t.origin.x, me.position.z - l.t.origin.z).length() > 1.5 and me.position.y < away.y, str(me.position.snappedf(0.1)))
	await secs(0.3)
	check(n + ": and his hands are his own again", c.grip.w == 0.0)


func view(l: Dictionary, h: float, over: float, around: float, file: String, d := 3.2, tip := -0.05) -> void:
	var c: Climb = main.climb
	c.on = l
	c._in = 1.0
	c.high = h
	c.over = over
	c._way = 0.0
	c._land = c.landing(l)
	main.yaw = atan2(l.into.x, l.into.z) + around
	main.pitch = tip
	main.want = d
	main.dist = d
	await secs(0.5)
	await snap(file)


## From close by, with an eye of its own.
func close(l: Dictionary, h: float, from: Vector3, at: float, file: String, fov := 32.0) -> void:
	await view(l, h, -1.0, 0.0, "tmp")
	var e := Camera3D.new()
	e.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	e.fov = fov
	add_child(e)
	var p: Vector3 = main.climb.centre(l, l.base + h + at)
	e.look_at_from_position(p + l.left * from.x + Vector3.UP * from.y + l.into * from.z, p)
	e.make_current()
	await snap(file)
	main.cam.make_current()
	e.queue_free()


func pictures() -> void:
	main.hud.visible = false
	main._help.visible = false
	main._prompt.visible = false
	main.ui.visible = false
	await close(main.climb.lines[9], 2.6, Vector3(1.6, 0.2, 0.9), 1.65, "hand1", 40.0)
	await close(main.climb.lines[9], 2.6, Vector3(-1.5, 0.2, 1.1), 1.65, "hand2", 40.0)
	await close(main.climb.lines[9], 2.6, Vector3(1.7, 0.1, 0.5), 0.35, "feet", 40.0)
	await close(main.climb.lines[11], 7.46, Vector3(2.0, 0.3, 0.9), 1.5, "ladder_hand", 42.0)
	await close(main.climb.lines[11], 7.46, Vector3(2.6, 0.6, -2.4), 0.9, "ladder_all", 50.0)
	var c: Climb = main.climb
	var l: Dictionary = c.lines[9]
	await view(l, 2.6, -1.0, 0.0, "back")
	await view(l, 2.6, -1.0, 1.4, "side")
	await view(l, 2.6, -1.0, 2.5, "front", 2.4)
	await view(l, 3.05, -1.0, 1.0, "reach", 2.6)
	var i := 0
	for k: float in [0.25, 0.5, 0.75, 0.95]:
		i += 1
		await view(l, l.most, k, 1.2, "over%d" % i, 3.6)
	l = c.lines[11]
	await view(l, l.most, 0.6, 0.9, "ladder_top", 4.5)
	main.ui.visible = true
	l = c.lines[9]                                     # and how fast it is drawn while he climbs
	c.on = l
	c.over = -1.0
	c.high = 0.1
	c.up = 1.0
	var n := Engine.get_frames_drawn()
	var t := Time.get_ticks_msec()
	while c.high < l.most - 0.1:
		await get_tree().process_frame
	print("CHECK note climbing, %.0f fps" % ((Engine.get_frames_drawn() - n) * 1000.0 / (Time.get_ticks_msec() - t)))
